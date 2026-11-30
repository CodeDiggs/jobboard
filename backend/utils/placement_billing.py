"""One-time Checkout purchases. Serialize publishing and reversals per payment."""
import time
from urllib.parse import urlsplit

import stripe
from flask import abort, current_app
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Job, JobDeadline, Placement, PlacementPayment
from utils.countries import COUNTRIES
from utils.application_policy import checkout_hold

PLANS = {
    "standard": ("Standard", 30, "A job listing with applications and résumé downloads."),
    "featured": ("Featured", 30, "A job listing above standard results in its location."),
    "spotlight": ("Spotlight", 30, "Featured placement plus a rotating banner linking to the job."),
    "sponsor": ("Sponsor banner", 7, "A rotating banner linking to your website."),
}


def checkout_ready():
    config = current_app.config
    url = urlsplit(config["PUBLIC_APP_URL"])
    return bool(config["STRIPE_SECRET_KEY"] and config["STRIPE_WEBHOOK_SECRET"]
                and url.scheme == "https" and url.hostname and not url.query and not url.fragment)


def public_plan(key):
    name, days, description = PLANS[key]
    amount = current_app.config["PLACEMENT_PRICES"][key]
    if not 50 <= amount <= 99999999:
        raise ValueError(f"Invalid price for {key}")
    return dict(id=key, name=name, days=days, description=description, amount=amount, currency="USD")


def remaining_status(order):
    return "expired" if order.status == "active" and order.ends_at <= int(time.time()) else order.status


def checkout_session(order):
    hold = checkout_hold(order)
    if hold:
        abort(409, hold)
    if not checkout_ready():
        abort(503, "Checkout is awaiting merchant setup. Your draft is saved.")
    if order.status not in ("draft", "pending"):
        abort(409, "This placement is no longer awaiting payment.")
    key, attempt = order.id, order.attempt
    db.session.execute(db.update(Placement).where(Placement.id == key, Placement.status == "draft",
                       Placement.attempt == attempt).values(status="pending"))
    db.session.commit()
    db.session.refresh(order)
    if order.status != "pending" or order.attempt != attempt:
        abort(409, "This placement has changed. Refresh your placements.")
    client = stripe.StripeClient(current_app.config["STRIPE_SECRET_KEY"], max_network_retries=1)
    sessions = client.v1.checkout.sessions
    base = current_app.config["PUBLIC_APP_URL"].rstrip("/") + "/?view=employer"
    try:
        if order.session_id:
            session = sessions.retrieve(order.session_id).to_dict()
        else:
            session = sessions.create({
                "mode": "payment", "payment_method_types": ["card"], "client_reference_id": key,
                "metadata": {"placement": key, "attempt": str(attempt)},
                "success_url": base + "&checkout=return", "cancel_url": base + "&checkout=cancel",
                "line_items": [{"quantity": 1, "price_data": {"currency": "usd", "unit_amount": order.amount,
                    "product_data": {"name": "CodeDiggs Job Board · " + PLANS[order.plan][0]}}}],
            }, options={"idempotency_key": f"placement-{key}-{attempt}"}).to_dict()
    except stripe.StripeError:
        abort(503, "Checkout is temporarily unavailable. Retry this placement.")
    if session.get("status") == "expired":
        expire(session)
        db.session.commit()
        abort(409, "The previous checkout expired. Open checkout again.")
    if session.get("status") == "complete":
        fulfill(session)
        db.session.commit()
        return {"message": "Checkout completed. Refresh your placements for its status."}
    url = urlsplit(session.get("url") or "")
    if session.get("status") != "open" or url.scheme != "https" or url.hostname != "checkout.stripe.com":
        abort(503, "A hosted checkout could not be opened.")
    updated = db.session.execute(db.update(Placement).where(Placement.id == key, Placement.attempt == attempt,
                                 Placement.status == "pending").values(session_id=session["id"]))
    db.session.commit()
    if not updated.rowcount:
        abort(409, "This placement has changed. Refresh your placements.")
    return {"url": session["url"]}


def session_order(session):
    meta = session.get("metadata") or {}
    order = db.session.get(Placement, meta.get("placement")) if meta.get("placement") else None
    if (not order or session.get("client_reference_id") != order.id or session.get("mode") != "payment"
            or not session.get("id") or str(order.attempt) != meta.get("attempt")
            or (order.session_id and order.session_id != session["id"])):
        return None
    return order


def expire(session):
    order = session_order(session)
    if order:
        db.session.execute(db.update(Placement).where(Placement.id == order.id, Placement.status == "pending",
            Placement.attempt == order.attempt).values(status="draft", attempt=Placement.attempt + 1, session_id=None))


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


def fulfill(session):
    order = session_order(session)
    intent = session.get("payment_intent")
    if (not order or order.status != "pending" or not isinstance(intent, str) or not intent
            or session.get("payment_status") != "paid" or session.get("status") != "complete"
            or session.get("currency") != "usd" or session.get("amount_total") != order.amount):
        return
    payment = lock_payment(intent)
    now = int(time.time())
    ends = now + order.days * 86400
    updated = db.session.execute(db.update(Placement).where(Placement.id == order.id, Placement.status == "pending",
        Placement.attempt == order.attempt).values(status="reversed" if payment.reversed else "active",
        session_id=session["id"], payment_intent=intent, starts_at=now, ends_at=now if payment.reversed else ends))
    if updated.rowcount and not payment.reversed and order.plan != "sponsor":
        job = Job(title=order.title, country=COUNTRIES[order.country].name, region=order.region or "",
                  description=order.description, deadline=JobDeadline(expires_at=ends))
        order.job = job


def end_placement(order, status):
    now = int(time.time())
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
