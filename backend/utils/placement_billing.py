"""One-time Checkout purchases. Serialize publishing and reversals per payment."""
import hashlib
import json
import time
from urllib.parse import urlsplit
from uuid import uuid4

import requests
import stripe
from flask import abort, after_this_request, current_app, request
from itsdangerous import TimestampSigner
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import EmployerBillingCustomer, Job, JobDeadline, Placement, PlacementPayment
from utils.listing_version import mark_listings_changed
from utils.countries import COUNTRIES
from utils.application_policy import checkout_hold

# Two full Swedish publications took about 29 seconds. Give only the initial
# reservation on the hosted checkout pool enough time to outlast that work.
DRAFT_RESERVATION_MS = 35_000
CHECKOUT_HINT = "ijoboard.checkout"
HINT_SECONDS = 300

PLANS = {
    "standard": ("Standard", 30, "A job listing with applications and résumé downloads."),
    "featured": ("Featured", 30, "A job listing above standard results in its location."),
    "spotlight": ("Spotlight", 30, "Featured placement plus a rotating banner linking to the job."),
    "sponsor": ("Sponsor banner", 7, "A rotating banner linking to your website."),
}


def stripe_mode():
    key = current_app.config["STRIPE_SECRET_KEY"] or ""
    for mode in ("test", "live"):
        if key.startswith((f"sk_{mode}_", f"rk_{mode}_")):
            return mode
    return None


def stripe_client(*, read_only=False):
    # A 307/308 can replay a POST below Stripe's retry loop. Do not follow
    # redirects from the provider API. Only opt into retries for retrievals.
    session = requests.Session()
    session.max_redirects = 0
    return stripe.StripeClient(current_app.config["STRIPE_SECRET_KEY"],
                               http_client=stripe.RequestsClient(session=session),
                               max_network_retries=1 if read_only else 0)


def checkout_ready():
    config = current_app.config
    url = urlsplit(config["PUBLIC_APP_URL"])
    return bool(stripe_mode() and config["STRIPE_WEBHOOK_SECRET"]
                and url.scheme == "https" and url.hostname and not url.query and not url.fragment)


def public_plan(key):
    name, days, description = PLANS[key]
    amount = current_app.config["PLACEMENT_PRICES"][key]
    if not 50 <= amount <= 99999999:
        raise ValueError(f"Invalid price for {key}")
    return dict(id=key, name=name, days=days, description=description, amount=amount, currency="USD")


def remaining_status(order):
    return "expired" if order.status == "active" and order.ends_at <= int(time.time()) else order.status


def customer_for_checkout(owner_id, client):
    # Commit a random per-employer reference before calling Stripe. Concurrent attempts and
    # retries after a crash use the same idempotency key, even across independent databases.
    identity = (owner_id, stripe_mode() == "live")
    customer = db.session.get(EmployerBillingCustomer, identity)
    if not customer:
        try:
            with db.session.begin_nested():
                customer = EmployerBillingCustomer(owner_id=owner_id, livemode=identity[1], reference=str(uuid4()))
                db.session.add(customer)
                db.session.flush()
        except IntegrityError:
            customer = db.session.get(EmployerBillingCustomer, identity)
            if not customer:
                raise
    reference, existing = customer.reference, customer.customer_id
    db.session.commit()
    if existing:
        return existing
    remote = client.v1.customers.create({"metadata": {"jobboard_billing_id": reference}},
                                        options={"idempotency_key": f"jobboard-customer-{reference}"})
    db.session.execute(db.update(EmployerBillingCustomer).where(EmployerBillingCustomer.reference == reference,
        EmployerBillingCustomer.customer_id.is_(None)).values(customer_id=remote.id))
    db.session.commit()
    return db.session.get(EmployerBillingCustomer, identity).customer_id


def stripe_url(value, hosts):
    try:
        url = urlsplit(value or "")
        if (url.scheme == "https" and url.hostname in hosts and url.port in (None, 443)
                and url.username is None and url.password is None):
            return value
    except (TypeError, ValueError):
        pass
    return None


def create_session(sessions, client, order, base):
    attempt = order.attempt
    meta = {"placement": order.id, "attempt": str(attempt)}
    line = {"currency": "usd", "unit_amount": order.amount,
            "product_data": {"name": "CodeDiggs Job Board · " + PLANS[order.plan][0]}}
    common = {"mode": "payment", "client_reference_id": order.id, "metadata": meta,
              "success_url": base + "&checkout=return", "cancel_url": base + "&checkout=cancel"}
    options = {"idempotency_key": f"placement-{order.id}-{attempt}"}
    # An old Checkout may already exist under this key. Only a new, authenticated
    # click after a parameter conflict can use its original card-only payload.
    signer = TimestampSigner(current_app.config["JWT_SECRET_KEY"],
        salt=f"ijoboard.checkout.v1:{order.owner_id}:{order.id}:{attempt}:{stripe_mode()}")
    hint = request.cookies.get(CHECKOUT_HINT)
    if hint and signer.validate(hint, max_age=HINT_SECONDS):
        @after_this_request
        def clear_hint(response):
            response.delete_cookie(CHECKOUT_HINT, path=request.path, secure=True, httponly=True, samesite="Strict")
            return response

        return sessions.create({**common, "payment_method_types": ["card"],
            "line_items": [{"quantity": 1, "price_data": line}]}, options=options)

    item = {**line, "product_data": {**line["product_data"], "description": f"{order.days}-day placement"}}
    params = {**common, "customer": customer_for_checkout(order.owner_id, client),
              "line_items": [{"quantity": 1, "price_data": item}],
              "integration_identifier": "codediggs_jobboard_ksjuzqnf",
              "adaptive_pricing": {"enabled": False},
              "payment_intent_data": {"metadata": meta},
              "invoice_creation": {"enabled": True, "invoice_data": {"metadata": meta}}}
    try:
        return sessions.create(params, options=options)
    except stripe.IdempotencyError:
        @after_this_request
        def remember_conflict(response):
            response.set_cookie(CHECKOUT_HINT, signer.sign(b"legacy").decode(), max_age=HINT_SECONDS,
                                path=request.path, secure=True, httponly=True, samesite="Strict")
            return response

        abort(409, "Checkout is temporarily unavailable. Retry this placement.")


def draft_fields(order):
    # The saved creative and terms can be reviewed independently of the payment attempt.
    fields = ("id", "plan", "amount", "days", "title", "company", "description", "country", "region", "salary_text", "url")
    return {name: getattr(order, name) for name in fields}


def draft_version(order):
    snapshot = json.dumps(draft_fields(order), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(snapshot.encode()).hexdigest()


def check_draft_version(order):
    # Older clients did not send a precondition. Ownership is checked by the route.
    if "If-Match" in request.headers and not request.if_match.contains(draft_version(order)):
        abort(412, "This placement has changed. Refresh your placements.")


def draft_update(order):
    # Also catch an edit committed after our read, while this writer waited for the database.
    return db.update(Placement).filter_by(status="draft", attempt=order.attempt, **draft_fields(order))


def reserve_draft(order):
    claim = draft_update(order).values(status="pending")
    if db.engine.dialect.name != "sqlite" or current_app.config["JOBBOARD_ENV"] != "production":
        return db.session.execute(claim).rowcount

    connection = db.session.connection()
    previous = connection.exec_driver_sql("PRAGMA busy_timeout").scalar_one()
    try:
        connection.exec_driver_sql(f"PRAGMA busy_timeout={DRAFT_RESERVATION_MS}").close()
        return db.session.execute(claim).rowcount
    finally:
        # Restore before commit or rollback returns this connection to the pool.
        connection.exec_driver_sql(f"PRAGMA busy_timeout={previous}").close()


def checkout_session(order, *, expected_mode):
    hold = checkout_hold(order)
    if hold:
        abort(409, hold)
    if not checkout_ready():
        abort(503, "Checkout is awaiting merchant setup. Your draft is saved.")
    if order.status not in ("draft", "pending"):
        abort(409, "This placement is no longer awaiting payment.")
    if expected_mode != stripe_mode():
        return {"code": "checkout_mode_changed",
                "message": "Checkout mode changed. Refresh the page before opening checkout again."}, 409
    check_draft_version(order)
    key = order.id
    if order.status == "pending" and order.session_id:
        if stripe_mode() == "test" and order.session_id.startswith("cs_live_"):
            abort(409, "This checkout belongs to the live payment environment.")
        if stripe_mode() == "live" and order.session_id.startswith("cs_test_"):
            db.session.execute(db.update(Placement).where(Placement.id == key, Placement.status == "pending",
                Placement.session_id == order.session_id).values(status="draft", session_id=None, attempt=Placement.attempt + 1))
            db.session.commit()
            db.session.refresh(order)
            check_draft_version(order)
    attempt = order.attempt
    if order.status == "draft" and not reserve_draft(order):
        db.session.rollback()
        abort(409, "This placement has changed. Refresh your placements.")
    db.session.commit()
    db.session.refresh(order)
    if order.status != "pending" or order.attempt != attempt:
        abort(409, "This placement has changed. Refresh your placements.")
    saved_session_id = order.session_id
    client = stripe_client(read_only=bool(saved_session_id))
    sessions = client.v1.checkout.sessions
    base = current_app.config["PUBLIC_APP_URL"].rstrip("/") + "/?view=employer"
    try:
        if saved_session_id:
            session = sessions.retrieve(saved_session_id).to_dict()
        else:
            session = create_session(sessions, client, order, base).to_dict()
    except stripe.IdempotencyError:
        # A conflicting customer or legacy request must not trigger another write.
        abort(409, "A hosted checkout could not be opened.")
    except stripe.StripeError:
        abort(503, "Checkout is temporarily unavailable. Retry this placement.")
    if session.get("livemode") is not (stripe_mode() == "live"):
        abort(503, "The checkout environment does not match this board.")
    session_id = session.get("id")
    if not isinstance(session_id, str) or not session_id or (saved_session_id and saved_session_id != session_id):
        abort(409, "This placement has changed. Refresh your placements.")
    if session.get("client_reference_id") != key:
        abort(409, "This placement has changed. Refresh your placements.")
    if session.get("status") == "expired":
        reopen_draft(session)
        db.session.commit()
        abort(409, "The previous checkout expired. Open checkout again.")
    processing = session.get("status") == "complete" and session.get("payment_status") == "unpaid"
    if processing:
        if not priced_pending_order(session, status="complete"):
            abort(409, "This placement has changed. Refresh your placements.")
    elif session.get("status") == "complete":
        if not fulfill(session):
            abort(409, "This placement has changed. Refresh your placements.")
        db.session.commit()
        return {"message": "Checkout completed. Refresh your placements for its status.", "checkout_attempt": attempt}
    elif session.get("status") != "open" or not stripe_url(session.get("url"), {"checkout.stripe.com"}):
        abort(503, "A hosted checkout could not be opened.")
    # A restored ID can point to a real open session for different terms. Check
    # the same reservation and price as fulfillment before saving or sharing it.
    elif session.get("payment_status") != "unpaid" or not priced_pending_order(session, status="open"):
        abort(409, "A hosted checkout could not be opened.")
    if saved_session_id:
        # The provider read may have overlapped an expiry or payment. Recheck in a fresh transaction.
        db.session.commit()
        current_id = db.session.scalar(db.select(Placement.session_id).where(
            Placement.id == key, Placement.attempt == attempt, Placement.status == "pending"))
        still_pending = current_id == session_id
    else:
        still_pending = save_pending_session(key, attempt, session_id)
        db.session.commit()
    if not still_pending:
        abort(409, "This placement has changed. Refresh your placements.")
    if processing:
        return {"message": "Stripe is processing your payment. Your placement will update when it settles.",
                "checkout_attempt": attempt}
    return {"url": session["url"]}


def pending_update(key, attempt, session_id):
    # A webhook and a returning provider request can race to fill a missing ID.
    # Never replace a different session that has already claimed this attempt.
    return db.update(Placement).where(Placement.id == key, Placement.status == "pending",
        Placement.attempt == attempt, db.or_(Placement.session_id.is_(None), Placement.session_id == session_id))


def save_pending_session(key, attempt, session_id):
    return db.session.execute(pending_update(key, attempt, session_id).values(session_id=session_id)).rowcount == 1


def session_order(session):
    meta = session.get("metadata")
    key = session.get("client_reference_id")
    if not isinstance(key, str) or not isinstance(meta, dict) or meta.get("placement") != key:
        return None
    order = db.session.get(Placement, key)
    if (not order or session.get("mode") != "payment"
            or session.get("livemode") is not (stripe_mode() == "live")
            or not isinstance(session.get("id"), str) or not session["id"] or str(order.attempt) != meta.get("attempt")
            or (order.session_id and order.session_id != session["id"])):
        return None
    return order


def priced_pending_order(session, *, status):
    order = session_order(session)
    if (order and order.status == "pending" and session.get("status") == status
            and session.get("currency") == "usd" and type(session.get("amount_total")) is int
            and session["amount_total"] == order.amount):
        return order
    return None


def remember_processing_session(session):
    # A recovered reservation may predate the original checkout response. A signed
    # completion can recover the link before settlement without granting a placement.
    order = priced_pending_order(session, status="complete")
    if order and not order.session_id and session.get("payment_status") == "unpaid":
        save_pending_session(order.id, order.attempt, session["id"])


def reopen_draft(session):
    order = session_order(session)
    if order:
        db.session.execute(pending_update(order.id, order.attempt, session["id"]).values(
            status="draft", attempt=Placement.attempt + 1, session_id=None))


def lock_payment(intent):
    # The write locks the row until commit, including on SQLite where FOR UPDATE is ignored.
    lock = db.update(PlacementPayment).where(PlacementPayment.payment_intent == intent).values(
        reversed=PlacementPayment.reversed)
    if not db.session.execute(lock).rowcount:
        try:
            with db.session.begin_nested():
                db.session.add(PlacementPayment(payment_intent=intent, reversed=False))
                db.session.flush()
        except IntegrityError:
            db.session.execute(lock)
    return db.session.get(PlacementPayment, intent, populate_existing=True)


def unmatched_reason(session):
    """Why a paid confirmation matches no pending order, or None for a repeat of one already applied."""
    key = session.get("client_reference_id")
    order = db.session.get(Placement, key) if isinstance(key, str) and key else None
    if order is None:
        return "no order for the reference"
    if order.session_id == session.get("id") and order.status != "pending":
        return None  # A retried notification for a confirmation already applied.
    if session_order(session) is None:
        return "attempt, mode or session does not match"
    if order.status != "pending":
        return "order is " + order.status
    if session.get("currency") != "usd" or session.get("amount_total") != order.amount:
        return "amount or currency differs"
    return "session status or payment reference missing"


def warn_unmatched(session, reason):
    # Identifiers only: no names, emails or card details reach the log.
    if reason:
        current_app.logger.warning("Paid checkout %s matched no order (%s). Reference %s, %s mode. Reconcile it in Stripe.",
                                   session.get("id"), reason, session.get("client_reference_id"),
                                   "live" if session.get("livemode") else "test")


def fulfill(session):
    order = priced_pending_order(session, status="complete")
    intent = session.get("payment_intent")
    if not order or not isinstance(intent, str) or not intent or session.get("payment_status") != "paid":
        if session.get("payment_status") == "paid":
            warn_unmatched(session, unmatched_reason(session))
        return False
    payment = lock_payment(intent)
    now = int(time.time())
    ends = now + order.days * 86400
    status = "active"
    if payment.reversed:
        status = "reversed"
    elif current_app.config["JOBBOARD_ENV"] == "production" and not session["livemode"]:
        status = "test_paid"
    updated = db.session.execute(pending_update(order.id, order.attempt, session["id"]).values(status=status,
        session_id=session["id"], payment_intent=intent, starts_at=now, ends_at=now if payment.reversed else ends))
    if not updated.rowcount:
        # Another transaction changed the attempt while we awaited the payment lock.
        # Do not commit an unlinked payment marker from this confirmation.
        db.session.rollback()
        warn_unmatched(session, "attempt changed during confirmation")
        return False
    if status == "active":
        mark_listings_changed()
    if status == "active" and order.plan != "sponsor":
        job = Job(title=order.title, country=COUNTRIES[order.country].name, region=order.region or "",
                  description=order.description, deadline=JobDeadline(expires_at=ends))
        order.job = job
    return True


def end_placement(order, status):
    now = int(time.time())
    if order.status == "active":
        mark_listings_changed()
    order.status = status
    order.ends_at = min(order.ends_at or now, now)
    if order.job_id:
        db.session.execute(db.update(JobDeadline).where(JobDeadline.job_id == order.job_id).values(expires_at=order.ends_at))


def reverse(intent):
    if isinstance(intent, str) and intent:
        payment = lock_payment(intent)
        payment.reversed = True
        order = db.session.scalar(db.select(Placement).where(Placement.payment_intent == intent))
        if order:
            end_placement(order, "reversed")
