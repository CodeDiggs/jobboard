import time
from functools import wraps
from urllib.parse import urlsplit
from uuid import uuid4

import stripe
from flask import Blueprint, abort, current_app, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import undefer
from werkzeug.exceptions import HTTPException

from extensions import db
from models import AccountResidence, ApplicantResume, ApplicationHandoff, Job, JobApplication, Placement, User
from utils import placement_billing as billing
from utils import employer_billing
from utils import mailer
from utils import resumes
from utils.countries import find_country
from utils.listing_version import mark_listings_changed
from utils.application_policy import applying_refusal, apply_gated, checkout_hold, checkout_held_countries, publisher_only, residence_closed
from utils.countries import COUNTRIES

market = Blueprint("market", __name__)


@market.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "private, no-store"
    return response


@market.errorhandler(HTTPException)
def api_error(error):
    return jsonify(message=error.description), error.code


def account(role):
    def decorate(view):
        @wraps(view)
        @jwt_required()
        def protected(**kwargs):
            user = db.session.get(User, int(get_jwt_identity()))
            if not user:
                abort(401, "Log in again.")
            if user.role != role:
                abort(403, "This feature requires a job seeker account." if role == "seeker"
                      else "This feature requires an employer or advertiser account.")
            return view(user, **kwargs)
        return protected
    return decorate


def payload():
    value = request.get_json(silent=True)
    if not isinstance(value, dict):
        abort(400, "Send the completed form.")
    return value


def field(data, key, maximum, required=True):
    value = data.get(key, "")
    if not isinstance(value, str) or len(value.strip()) > maximum or (required and not value.strip()):
        abort(400, f"Enter a valid {key.replace('_', ' ')} of up to {maximum} characters.")
    return value.strip()


def owner_order(user, order_id):
    order = db.session.scalar(db.select(Placement).where(Placement.id == order_id, Placement.owner_id == user.id))
    if not order:
        abort(404, "Placement unavailable.")
    return order


@market.get("/plans")
def plans():
    ready = billing.checkout_ready()
    return {"plans": [billing.public_plan(k) for k in billing.PLANS], "checkout_ready": ready,
            "public_preview": current_app.config.get("PUBLIC_PREVIEW", False),
            "checkout_mode": billing.stripe_mode() if ready else None,
            "billing_portal_ready": bool(ready and current_app.config["STRIPE_BILLING_PORTAL_CONFIGURATION"]),
            "checkout_held_countries": checkout_held_countries()}


@market.get("/banners")
def banners():
    country = find_country(request.args.get("country"))
    now = int(time.time())
    q = db.select(Placement).where(Placement.status == "active", Placement.starts_at <= now, Placement.ends_at > now,
                                   Placement.plan.in_(("spotlight", "sponsor")))
    if request.args.get("country"):
        q = q.where(db.or_(Placement.country.is_(None), Placement.country == (country.code if country else "")))
    rows = db.session.scalars(q.order_by(Placement.id))
    return jsonify([dict(id=o.id, title=o.title, company=o.company, text=o.description if o.plan == "sponsor" else o.region,
                         job_id=o.job_id, url=o.url, ends_at=o.ends_at) for o in rows])


def placement_fields(data, key):
    banner = key == "sponsor"
    target = field(data, "country", 120, required=not banner)
    country = find_country(target)
    if target and not country:
        abort(400, "Choose a country from the directory.")
    url = field(data, "url", 2048) if banner else None
    if url:
        try:
            parsed = urlsplit(url)
            port = parsed.port
            valid = (parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password
                     and (port is None or port > 0))
        except ValueError:
            valid = False
        if not valid or any(c.isspace() or ord(c) < 32 or c == "\\" for c in url):
            abort(400, "Enter an HTTPS website address.")
    return dict(title=field(data, "title", 120), company=field(data, "company", 120),
        description=field(data, "description", 180 if banner else 12000),
        country=country.code if country else None, url=url, region=field(data, "region", 120, required=not banner),
        salary_text=field(data, "salary_text", 120, False))


@market.post("/placements")
@account("employer")
def create_order(user):
    data = payload()
    key = field(data, "plan", 16)
    if key not in billing.PLANS:
        abort(400, "Choose a placement plan.")
    plan = billing.public_plan(key)
    order = Placement(id=str(uuid4()), owner_id=user.id, plan=key, amount=plan["amount"], days=plan["days"],
                      created_at=int(time.time()), **placement_fields(data, key))
    db.session.add(order)
    db.session.commit()
    return order_data(order), 201


@market.put("/placements/<order_id>")
@account("employer")
def edit_draft(user, order_id):
    order = owner_order(user, order_id)
    billing.check_draft_version(order)
    fields = placement_fields(payload(), order.plan)
    updated = db.session.execute(billing.draft_update(order).values(**fields))
    if not updated.rowcount:
        if order.status == "draft":
            abort(409, "This placement has changed. Refresh your placements.")
        abort(409, "Only a draft can be edited. Refresh your placements.")
    db.session.commit()
    return order_data(order)


def application_count(order):
    if not order.job_id:
        return None
    return db.session.scalar(db.select(db.func.count()).select_from(JobApplication)
                             .where(JobApplication.placement_id == order.id))


def order_data(order):
    return dict(applications=application_count(order), id=order.id, title=order.title, company=order.company, plan=order.plan, amount=order.amount,
                days=order.days, country=order.country, status=billing.remaining_status(order), job_id=order.job_id,
                starts_at=order.starts_at, ends_at=order.ends_at, description=order.description, region=order.region,
                salary_text=order.salary_text, url=order.url, checkout_hold=checkout_hold(order),
                draft_version=billing.draft_version(order) if order.status in ("draft", "pending") else None,
                checkout_attempt=order.attempt if order.status == "pending" else None,
                has_payment_document=employer_billing.has_payment_document(order))


@market.get("/placements")
@account("employer")
def my_orders(user):
    rows = db.session.scalars(db.select(Placement).where(Placement.owner_id == user.id)
                              .order_by(Placement.created_at.desc(), Placement.id))
    return jsonify([order_data(o) for o in rows])


@market.post("/placements/<order_id>/checkout")
@account("employer")
def checkout(user, order_id):
    order = owner_order(user, order_id)
    data = payload() if request.is_json else {}
    # Older dashboards opened sandbox checkout without specifying a mode.
    return billing.checkout_session(order, expected_mode=data.get("checkout_mode", "test"))


@market.post("/billing/portal")
@account("employer")
def billing_portal(user):
    return employer_billing.portal_session(user.id)


@market.get("/placements/<order_id>/payment-document")
@account("employer")
def payment_document(user, order_id):
    return employer_billing.payment_document(owner_order(user, order_id))


@market.put("/placements/<order_id>/listing")
@account("employer")
def edit_live_listing(user, order_id):
    """Fix the description, place or pay of a live job listing. Title, company and country stay as bought."""
    order = owner_order(user, order_id)
    if billing.remaining_status(order) != "active" or not order.job_id:
        abort(409, "Only a live job listing can be updated. Refresh your placements.")
    data = payload()
    fields = dict(description=field(data, "description", 12000), region=field(data, "region", 120),
                  salary_text=field(data, "salary_text", 120, False))
    changed = db.session.execute(db.update(Placement).where(Placement.id == order.id, Placement.status == "active")
                                 .values(**fields))
    if not changed.rowcount:
        abort(409, "This placement has changed. Refresh your placements.")
    db.session.execute(db.update(Job).where(Job.id == order.job_id)
                       .values(description=fields["description"], region=fields["region"]))
    mark_listings_changed()
    db.session.commit()
    db.session.refresh(order)
    return order_data(order)


@market.post("/placements/<order_id>/close")
@account("employer")
def close_order(user, order_id):
    order = owner_order(user, order_id)
    if billing.remaining_status(order) != "active":
        abort(409, "Only an active placement can be closed.")
    # Acquire the same placement write lock used by fulfillment before closing.
    changed = db.session.execute(db.update(Placement).where(Placement.id == order.id, Placement.status == "active")
                                 .values(status=Placement.status))
    if not changed.rowcount:
        abort(409, "This placement has changed.")
    billing.end_placement(order, "closed")
    db.session.commit()
    return order_data(order)


@market.post("/billing/webhook")
def webhook():
    secret = current_app.config["STRIPE_WEBHOOK_SECRET"]
    if not secret or not billing.stripe_mode():
        abort(503, "Billing is awaiting configuration.")
    request.max_content_length = 1024 * 1024
    try:
        event = stripe.Webhook.construct_event(request.get_data(), request.headers.get("Stripe-Signature", ""), secret).to_dict()
    except (ValueError, stripe.SignatureVerificationError):
        abort(400, "Invalid payment notification.")
    if event.get("livemode") is not (billing.stripe_mode() == "live"):
        abort(400, "Payment notification environment mismatch.")
    kind = event["type"]
    obj = event["data"]["object"]
    if kind == "checkout.session.completed" and obj.get("payment_status") == "unpaid":
        billing.remember_processing_session(obj)
    elif kind in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        billing.fulfill(obj)
    elif kind == "checkout.session.expired" and obj.get("status") == "expired":
        billing.reopen_draft(obj)
    elif (kind == "checkout.session.async_payment_failed" and obj.get("status") == "complete"
            and obj.get("payment_status") == "unpaid"):
        billing.reopen_draft(obj)
    elif (kind == "charge.refunded" and obj.get("refunded") is True) or kind == "charge.dispute.created":
        billing.reverse(obj.get("payment_intent"))
    db.session.commit()
    return {"received": True}


def resume_info(record):
    return dict(filename=record.filename, updated_at=record.updated_at, version=record.version) if record else None


def profile_document(owner_id):
    # Read the filename, version and PDF in one database snapshot, including on PostgreSQL.
    return db.session.get(ApplicantResume, owner_id, options=[undefer(ApplicantResume.document)])


def resume_changed(message, status):
    return jsonify(code="resume_changed", message=message), status


@market.route("/me/resume", methods=["GET", "PUT", "DELETE"])
@account("seeker")
def my_resume(user):
    record = db.session.get(ApplicantResume, user.id)
    if request.method == "PUT":
        request.max_content_length = resumes.MAX_BYTES + 64 * 1024
        filename, contents = resumes.read_upload(request.files.get("resume"))
        if not record:
            record = ApplicantResume(owner_id=user.id)
            db.session.add(record)
        record.filename, record.document, record.updated_at = filename, contents, int(time.time())
        record.version = str(uuid4())
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return resume_changed("Your résumé changed. Review the current file.", 409)
    elif request.method == "DELETE" and record:
        db.session.delete(record)
        db.session.commit()
        record = None
    return {"resume": resume_info(record)}


@market.get("/me/resume/download")
@account("seeker")
def my_resume_file(user):
    record = profile_document(user.id)
    if "If-Match" in request.headers:
        if not record:
            return resume_changed("Upload a résumé first.", 412)
        if not request.if_match.contains(record.version):
            return resume_changed("Your résumé changed. Review the current file.", 412)
    if not record:
        abort(404, "Upload a résumé first.")
    return resumes.download(record, etag=record.version)


@market.post("/jobs/<int:job_id>/applications")
@account("seeker")
def apply_job(user, job_id):
    data = payload()
    if data.get("consent") is not True:
        abort(400, "Confirm that this employer may receive your email and résumé.")
    name = field(data, "name", 120)
    now = int(time.time())
    # Serialize with closures and reversals while taking the résumé snapshot.
    eligible = (Placement.job_id == job_id, Placement.status == "active", Placement.ends_at > now)
    if not db.session.execute(db.update(Placement).where(*eligible).values(status=Placement.status)).rowcount:
        abort(404, "This job is no longer accepting direct applications.")
    order = db.session.scalar(db.select(Placement).where(*eligible))
    if publisher_only(order.country):
        abort(409, "Direct applications for this job are paused during the Japan launch review.")
    refusal = applying_refusal(user.id)
    if refusal:
        return jsonify(code=refusal[1], message=refusal[2]), refusal[0]
    resume = profile_document(user.id)
    if not resume:
        return resume_changed("Upload a résumé before applying.", 409)
    if data.get("resume_version") != resume.version:
        return resume_changed("Your résumé changed. Review the current file.", 409)
    submission = JobApplication(id=str(uuid4()), placement_id=order.id, applicant_id=user.id,
        name=name, email=user.email, filename=resume.filename, document=resume.document, created_at=now)
    db.session.add(submission)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        abort(409, "You already applied to this listing.")
    notify_employer(order, now)
    return {"id": submission.id}, 201


def notify_employer(order, applied_at):
    """Email the listing's owner once per application, after the application is safely stored."""
    if not mailer.configured():
        return
    owner = db.session.get(User, order.owner_id)
    count = db.session.scalar(db.select(db.func.count()).select_from(JobApplication)
                              .where(JobApplication.placement_id == order.id))
    if owner and owner.email:
        mailer.application_alert(owner.email, order.title, applied_at, count, order.ends_at)


@market.route("/me/residence", methods=["GET", "PUT"])
@account("seeker")
def my_residence(user):
    """Accounts made before signup asked for it state their country of residence once, before applying."""
    residence = db.session.get(AccountResidence, user.id)
    if request.method == "PUT":
        if residence:
            abort(409, "Your country of residence is already recorded. Email support@ijoboard.com to change it.")
        code = payload().get("residence_country")
        if not isinstance(code, str) or code.upper() not in COUNTRIES:
            abort(400, "Choose the country where you live.")
        residence = AccountResidence(user_id=user.id, country=code.upper(), stated_at=int(time.time()))
        db.session.add(residence)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            abort(409, "Your country of residence is already recorded. Email support@ijoboard.com to change it.")
    country = residence.country if residence else None
    return dict(residence_country=country, applying_available=country is not None and not residence_closed(country))


@market.get("/me/applications")
@account("seeker")
def my_applications(user):
    rows = db.session.scalars(db.select(JobApplication).where(JobApplication.applicant_id == user.id)
        .options(db.joinedload(JobApplication.placement)).order_by(JobApplication.created_at.desc()))
    return jsonify([dict(id=a.id, job_id=a.placement.job_id, title=a.placement.title, company=a.placement.company,
                         filename=a.filename, created_at=a.created_at) for a in rows])


@market.delete("/me/applications/<application_id>")
@account("seeker")
def withdraw(user, application_id):
    deleted = db.session.execute(db.delete(JobApplication).where(JobApplication.id == application_id,
                                                                  JobApplication.applicant_id == user.id))
    if not deleted.rowcount:
        abort(404, "Application unavailable.")
    db.session.commit()
    return {"message": "Application withdrawn."}


@market.post("/jobs/<int:job_id>/apply")
@account("seeker")
def open_employer_application(user, job_id):
    """Hand a ready applicant to an imported job's own application and keep it in My applications.

    Nothing is sent to the employer or publisher. The applicant applies on their site.
    """
    from routes.job_routes import visible_jobs
    job = db.session.scalar(visible_jobs().where(Job.id == job_id))
    if job is None or job.placement is not None:
        abort(404, "This listing is no longer available.")
    places = [job.country, *(p.country for p in job.places)]
    if not apply_gated(job.origin and job.origin.source, places) or not job.apply_url:
        abort(409, "Apply on the publisher’s site for this listing.")
    refusal = applying_refusal(user.id)
    if refusal:
        return jsonify(code=refusal[1], message=refusal[2]), refusal[0]
    if db.session.get(ApplicantResume, user.id) is None:
        return jsonify(code="resume_required", message="Upload your résumé to apply."), 412
    now = int(time.time())
    record = db.session.get(ApplicationHandoff, (user.id, job.id))
    if record is None:
        record = ApplicationHandoff(applicant_id=user.id, job_id=job.id)
        db.session.add(record)
    record.title, record.company, record.source = job.title[:255], (job.origin.company or "")[:255] or None, job.origin.source
    record.expires_at = job.deadline.expires_at if job.deadline else None
    record.opened_at = now
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
    return {"apply_url": job.apply_url}


def handoff_info(h):
    return dict(job_id=h.job_id, title=h.title, company=h.company, source=h.source,
                expires_at=h.expires_at, opened_at=h.opened_at)


@market.get("/me/handoffs")
@account("seeker")
def my_handoffs(user):
    rows = db.session.scalars(db.select(ApplicationHandoff).where(ApplicationHandoff.applicant_id == user.id)
                              .order_by(ApplicationHandoff.opened_at.desc()))
    return jsonify([handoff_info(h) for h in rows])


@market.delete("/me/handoffs/<int:job_id>")
@account("seeker")
def forget_handoff(user, job_id):
    deleted = db.session.execute(db.delete(ApplicationHandoff).where(ApplicationHandoff.applicant_id == user.id,
                                                                      ApplicationHandoff.job_id == job_id))
    if not deleted.rowcount:
        abort(404, "Application unavailable.")
    db.session.commit()
    return {"message": "Removed from My applications."}


@market.get("/placements/<order_id>/applications")
@account("employer")
def applications(user, order_id):
    order = owner_order(user, order_id)
    rows = db.session.scalars(db.select(JobApplication).where(JobApplication.placement_id == order.id)
                              .order_by(JobApplication.created_at.desc()))
    return jsonify([dict(id=a.id, name=a.name, email=a.email, filename=a.filename, created_at=a.created_at) for a in rows])


@market.get("/placements/<order_id>/applications/<application_id>/resume")
@account("employer")
def submitted_resume(user, order_id, application_id):
    order = owner_order(user, order_id)
    record = db.session.scalar(db.select(JobApplication).where(JobApplication.id == application_id,
                                                               JobApplication.placement_id == order.id))
    if not record:
        abort(404, "Application unavailable.")
    return resumes.download(record)
