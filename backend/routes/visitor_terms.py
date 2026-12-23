"""Require an affirmative choice before serving the board or its listings."""
import hashlib
import json
import re
import secrets
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit

from flask import Blueprint, current_app, jsonify, make_response, redirect, request, url_for
from itsdangerous import BadData, URLSafeTimedSerializer
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import VisitorAgreement
from utils.application_policy import SIGNUP_CLOSED, applicant_signup_closed
from utils.reader_pages import reader_content_policy
from utils.site_language import COOKIE as LANGUAGE_COOKIE, LANGUAGES, reading_language, ui_text

agreement = Blueprint("agreement", __name__)
VERSION = "2026-12-08"
ROOT = Path(__file__).resolve().parents[1] / "data" / "visitor_terms" / VERSION
TEXT = {code: json.loads((ROOT / f"{code}.json").read_text(encoding="utf-8")) for code in LANGUAGES}
EDITION = VERSION + "." + hashlib.sha256(json.dumps(TEXT, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
RECEIPT = "ijoboard.agreement"
CHALLENGE = "ijoboard.agreement-form"
MAX_AGE = 180 * 86400


def needs_transfer_consent(language=None):
    """Vietnam's Personal Data Protection Law expects separate consent before data leaves the country.

    Asked of visitors the hosting edge places in Vietnam and of anyone reading in Vietnamese.
    """
    return request.headers.get("CF-IPCountry", "").upper() == "VN" or language == "vi"


def signer(app):
    return URLSafeTimedSerializer(app.config["JWT_SECRET_KEY"], salt="ijoboard.visitor-agreement.v1")


def has_agreement(app, cookie):
    if not cookie or len(cookie) > 1024:
        return False
    try:
        payload = signer(app).loads(cookie, max_age=MAX_AGE)
        return isinstance(payload, list) and len(payload) == 3 and payload[0] == EDITION
    except (BadData, TypeError, IndexError, KeyError):
        return False


def destination(value):
    if not isinstance(value, str) or len(value) > 8192 or not value.startswith("/"):
        return "/"
    try:
        parts = urlsplit(value)
    except ValueError:
        return "/"
    path = unquote(parts.path)
    if (parts.netloc or parts.scheme or parts.fragment or "//" in path or "\\" in path
            or "%" in path or any(ord(c) < 32 for c in unquote(value))):
        return "/"
    if path != "/" and not path.startswith(("/boards/", "/api/")):
        return "/"
    return value


def cookie_options():
    return {"httponly": True, "samesite": "Lax", "secure": request.is_secure or
            urlsplit(current_app.config.get("PUBLIC_APP_URL") or "").scheme == "https", "path": "/"}


def signed_in_browser():
    return has_agreement(current_app, request.cookies.get(RECEIPT))


# Signup carries its own acceptance. Account holders accepted at signup or at the former entry gate.
OWN_ACCEPTANCE = {"market.webhook", "auth.register", "auth.login", "auth.reset_password",
                  # Signed-out campaign counts follow guest browsing, which no longer needs a separate agreement.
                  "job.hanoi_campaign_event"}


def protected():
    return (request.endpoint is not None and request.method != "OPTIONS" and
            request.endpoint != "market.webhook" and
            (request.path == "/" or request.path.startswith(("/boards/", "/api/"))))


def requires_agreement():
    """Guests browse freely. Anonymous writes still need the Terms of Use accepted first."""
    return (protected() and request.method not in ("GET", "HEAD") and request.path.startswith("/api/")
            and request.endpoint not in OWN_ACCEPTANCE
            and not request.headers.get("Authorization", "").startswith("Bearer "))


@agreement.before_app_request
def require_agreement():
    if not requires_agreement() or signed_in_browser():
        return None
    return jsonify(message="Review and accept the current iJobBoard Terms of Use to continue.",
                   terms="/terms", version=VERSION), 428


def record_acceptance(language, seed):
    """Store an anonymous acceptance receipt and return its ID and signed cookie value."""
    receipt_id = hashlib.sha256(f"{seed}/{EDITION}/{language}".encode()).hexdigest()[:32]
    if not current_app.config.get("PUBLIC_PREVIEW") and db.session.get(VisitorAgreement, receipt_id) is None:
        db.session.add(VisitorAgreement(id=receipt_id, edition=EDITION, language=language, accepted_at=int(time.time())))
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if db.session.get(VisitorAgreement, receipt_id) is None:
                raise
    return receipt_id, signer(current_app).dumps([EDITION, receipt_id, language])


@agreement.after_app_request
def privacy_headers(response):
    if protected() or request.blueprint == "agreement":
        response.cache_control.private = True
        response.cache_control.no_store = True
        response.vary.add("Cookie")
    if request.endpoint == "auth.logout" and response.status_code == 200:
        response.delete_cookie(RECEIPT, **cookie_options())
        response.delete_cookie(CHALLENGE, **cookie_options())
    if response.status_code == 428:
        response.headers.add("Link", '</terms>; rel="terms-of-service"')
    return response


def page(mode, *, target="/", lang=None, error=False, code=200, as_json=False):
    reader = reading_language()
    language = lang if lang in LANGUAGES else reader.effective
    terms = TEXT[language]
    challenge = request.cookies.get(CHALLENGE, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{32}", challenge):
        challenge = secrets.token_urlsafe(24)
    accepted = not as_json and signed_in_browser()
    can_read_profile = accepted and mode != "declined"
    if as_json:
        response = make_response(jsonify(version=VERSION, edition=EDITION, language=language,
                                         agreement=terms, challenge=challenge, submit="/agreement",
                                         transfer_consent=needs_transfer_consent(language),
                                         applicant_signup=not applicant_signup_closed(),
                                         signup_closed_countries=sorted(SIGNUP_CLOSED),
                                         message=terms["retry"] if error else None), code)
    else:
        template = current_app.jinja_env.get_template("visitor_terms.html")
        response = make_response(template.render(terms=terms, languages=LANGUAGES, request=request,
            lang=language, chosen=lang if lang in LANGUAGES else None, mode=mode, target=target,
            version=VERSION, edition=EDITION, challenge=challenge, error=error,
            accepted=accepted, can_read_profile=can_read_profile, t=lambda key: ui_text(language, key)), code)
    response.headers["Content-Language"] = language
    response.vary.update(("Accept-Language", "CF-IPCountry"))
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Content-Security-Policy"] = reader_content_policy(verify_account=can_read_profile)
    if mode != "declined" and request.cookies.get(CHALLENGE) != challenge:
        response.set_cookie(CHALLENGE, challenge, max_age=3600, **cookie_options())
    return response


@agreement.get("/agreement")
def show():
    return page("gate", target=destination(request.args.get("next")), lang=request.args.get("lang"))


@agreement.get("/terms")
def full_terms():
    return page("full",
                target=destination(request.args.get("next")), lang=request.args.get("lang"),
                as_json=request.args.get("format") == "json")


@agreement.get("/agreement/status")
def status():
    return jsonify(accepted=signed_in_browser(), version=VERSION)


@agreement.get("/agreement/declined")
def declined():
    return page("declined", target=destination(request.args.get("next")), lang=request.args.get("lang"))


@agreement.post("/agreement")
def decide():
    data = request.get_json(silent=True) if request.is_json else request.form
    if data is None or not hasattr(data, "get"):
        data = {}
    lang = data.get("lang")
    if not isinstance(lang, str) or lang not in LANGUAGES:
        lang = None
    target = destination(data.get("next"))
    submitted = data.get("challenge")
    challenge = request.cookies.get(CHALLENGE, "")

    def retry(code):
        return page("full", target=target, lang=lang, error=True, code=code, as_json=request.is_json)

    if (request.headers.get("Sec-Fetch-Site") == "cross-site" or not isinstance(submitted, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{32}", challenge)
            or not re.fullmatch(r"[A-Za-z0-9_-]{32}", submitted) or not secrets.compare_digest(submitted, challenge)):
        return retry(403)
    if data.get("decision") == "decline":
        response = redirect(url_for("agreement.declined", next=target, lang=lang), 303)
        response.delete_cookie(RECEIPT, **cookie_options())
        response.delete_cookie(CHALLENGE, **cookie_options())
        return response
    if data.get("edition") != EDITION:
        return retry(409)
    agreed = data.get("agree") is True if request.is_json else data.get("agree") == "yes"
    if data.get("decision") != "accept" or not agreed:
        return retry(400)

    language = lang or reading_language().effective
    # Replaying the same displayed form, including a double click, records one choice.
    _, receipt = record_acceptance(language, challenge)
    response = jsonify(accepted=True, version=VERSION) if request.is_json else redirect(target, 303)
    response.set_cookie(RECEIPT, receipt, **cookie_options())
    if data.get("manual") in ("yes", True) and lang:
        response.set_cookie(LANGUAGE_COOKIE, lang, max_age=31536000, samesite="Lax", secure=cookie_options()["secure"])
    return response
