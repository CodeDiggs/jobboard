import hashlib
import re
import secrets
import time
from datetime import timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt, get_jwt_identity, jwt_required
from sqlalchemy.exc import IntegrityError

from extensions import bcrypt, db, jwt
from models import AccountAccess, AccountActivity, AccountResidence, AccountTerms, RevokedSession, User
from routes.visitor_terms import EDITION, RECEIPT, cookie_options, needs_transfer_consent, record_acceptance
from utils.application_policy import applicant_signup_closed, residence_closed
from utils.countries import COUNTRIES
from utils.site_language import LANGUAGES, reading_language

auth_bp = Blueprint("auth", __name__)
MINIMUM_AGE = 16


@auth_bp.after_request
def private_response(response):
    response.headers["Cache-Control"] = "private, no-store"
    return response


def identity(user):
    return {"id": user.id, "email": user.email, "role": user.role}


def session_response(user, generation=0):
    token = create_access_token(identity=str(user.id), expires_delta=timedelta(hours=2),
                                additional_claims={"generation": generation})
    return {"user": identity(user), "access_token": token}


def credentials():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return "", "", None
    email, password = data.get("email"), data.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return "", "", None
    return email.strip(), password, data.get("role", "seeker")


@auth_bp.post("/register")
def register():
    email, password, role = credentials()
    if not email or not password:
        return jsonify(message="Email and password required"), 400
    if len(email) > 120 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify(message="Enter a valid email address."), 400
    if len(password) < 12:
        return jsonify(message="Use a password with at least 12 characters."), 400
    if role not in ("seeker", "employer"):
        return jsonify(message="Choose job seeker or employer."), 400
    if len(password.encode("utf-8")) > 72:
        return jsonify(message="This password exceeds the 72-byte limit."), 400
    data = request.get_json(silent=True)
    if request.headers.get("Sec-Fetch-Site") == "cross-site":
        return jsonify(message="Open the signup form on iJobBoard to create an account."), 403
    if data.get("terms_edition") != EDITION:
        return jsonify(code="terms_changed", message="The Terms of Use changed. Review them and try again.",
                       terms="/terms"), 409
    if data.get("agree_terms") is not True:
        return jsonify(message="Accept the Terms of Use to create an account."), 400
    if data.get("minimum_age") is not True:
        return jsonify(message="You must be 16 or older to create an account."), 400
    residence = data.get("residence_country") if role == "seeker" else None
    if role == "seeker" and (not isinstance(residence, str) or residence.upper() not in COUNTRIES):
        return jsonify(message="Choose the country where you live."), 400
    residence = residence.upper() if residence else None
    # The edge's country and the applicant's own answer are both checked, so the exclusion
    # holds when the edge sends no country.
    if role == "seeker" and (applicant_signup_closed() or residence_closed(residence)):
        return jsonify(code="region_unavailable",
                       message="Job seeker accounts are not available in your country yet. You can still apply on each publisher’s site."), 403
    language = data.get("lang") if data.get("lang") in LANGUAGES else reading_language().effective
    transfer = needs_transfer_consent(language)
    if transfer and data.get("transfer_consent") is not True:
        return jsonify(message="Agree to storing your account and résumé outside Vietnam to create an account."), 400
    if db.session.scalar(db.select(User.id).where(db.func.lower(User.email) == email.lower())):
        return jsonify(message="User already exists"), 400
    receipt_id, receipt = record_acceptance(language, secrets.token_urlsafe(24))
    now = int(time.time())
    user = User(email=email.lower(), password=bcrypt.generate_password_hash(password).decode(), role=role)
    db.session.add(user)
    try:
        db.session.flush()
        db.session.add(AccountTerms(user_id=user.id, receipt_id=receipt_id, edition=EDITION, language=language,
                                    accepted_at=now, minimum_age=MINIMUM_AGE, transfer_consent_at=now if transfer else None))
        if residence:
            db.session.add(AccountResidence(user_id=user.id, country=residence, stated_at=now))
        db.session.add(AccountActivity(user_id=user.id, last_sign_in=now))
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(message="User already exists"), 400
    response = jsonify(message="User registered successfully", **session_response(user))
    response.set_cookie(RECEIPT, receipt, **cookie_options())
    return response, 201


def record_sign_in(user_id):
    now = int(time.time())
    activity = db.session.get(AccountActivity, user_id)
    if activity is None:
        db.session.add(AccountActivity(user_id=user_id, last_sign_in=now))
    elif activity.last_sign_in < now - 3600:
        activity.last_sign_in = now
    else:
        return
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()


@auth_bp.post("/login")
def login():
    email, password, _ = credentials()
    row = db.session.execute(db.select(User, AccountAccess.generation).outerjoin(
        AccountAccess, AccountAccess.user_id == User.id).where(db.func.lower(User.email) == email.lower())).first()
    user, generation = row if row else (None, 0)
    if not user or not password or len(password.encode("utf-8")) > 72 or not bcrypt.check_password_hash(user.password, password):
        return jsonify(message="Invalid credentials"), 401
    record_sign_in(user.id)
    return jsonify(session_response(user, generation or 0))


@auth_bp.get("/profile")
@jwt_required()
def profile():
    user = db.session.get(User, get_jwt_identity())
    if user is None:
        return jsonify(message="Account unavailable"), 401
    return jsonify(message="Authenticated request successful.", user=identity(user))


@jwt.token_in_blocklist_loader
def revoked(_header, claims):
    if db.session.get(RevokedSession, claims["jti"]) is not None:
        return True
    access = db.session.get(AccountAccess, int(claims["sub"]))
    return claims.get("generation", 0) != (access.generation if access else 0)


@auth_bp.post("/logout")
@jwt_required()
def logout():
    token = get_jwt()
    db.session.execute(db.delete(RevokedSession).where(RevokedSession.expires_at < int(time.time()) - 60))
    db.session.add(RevokedSession(jti=token["jti"], expires_at=token["exp"]))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
    return jsonify(message="Logged out.")


@auth_bp.post("/account/recovery-code")
@jwt_required()
def recovery_code():
    data = request.get_json(silent=True)
    password = data.get("password") if isinstance(data, dict) else None
    uid = int(get_jwt_identity())
    # Serialize credential changes and recheck the current password after obtaining the lock.
    db.session.execute(db.update(User).where(User.id == uid).values(password=User.password))
    user = db.session.get(User, uid, populate_existing=True)
    if (not user or not isinstance(password, str) or len(password.encode()) > 72
            or not bcrypt.check_password_hash(user.password, password)):
        return jsonify(message="Enter your current password."), 400
    code = secrets.token_urlsafe(24)
    access = db.session.get(AccountAccess, uid)
    if access is None:
        access = AccountAccess(user_id=uid)
        db.session.add(access)
    access.recovery_hash = hashlib.sha256(code.encode()).hexdigest()
    db.session.commit()
    return jsonify(code=code)


@auth_bp.post("/account/reset-password")
def reset_password():
    email, password, _ = credentials()
    data = request.get_json(silent=True)
    code = data.get("code") if isinstance(data, dict) else None
    if not isinstance(code, str) or not 20 <= len(code.strip()) <= 128 or not email:
        return jsonify(message="The email or recovery code is incorrect."), 400
    if len(password) < 12 or len(password.encode()) > 72:
        return jsonify(message="Use at least 12 characters and at most 72 bytes for your new password."), 400
    uid = db.session.scalar(db.select(User.id).where(db.func.lower(User.email) == email.lower()))
    if uid is not None:
        db.session.execute(db.update(User).where(User.id == uid).values(password=User.password))
        used = db.session.execute(db.update(AccountAccess).where(AccountAccess.user_id == uid,
            AccountAccess.recovery_hash == hashlib.sha256(code.strip().encode()).hexdigest())
            .values(recovery_hash=None, generation=AccountAccess.generation + 1))
        if used.rowcount:
            db.session.execute(db.update(User).where(User.id == uid)
                               .values(password=bcrypt.generate_password_hash(password).decode()))
            db.session.commit()
            return jsonify(message="Password reset. Log in with your new password.")
    return jsonify(message="The email or recovery code is incorrect."), 400
