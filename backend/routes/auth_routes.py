from datetime import timedelta

from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from sqlalchemy.exc import IntegrityError

from extensions import bcrypt, db
from models import User

auth_bp = Blueprint("auth", __name__)


def identity(user):
    return {"id": user.id, "email": user.email, "role": user.role}


def session_response(user):
    token = create_access_token(identity=str(user.id), expires_delta=timedelta(hours=2))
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
    if role not in ("seeker", "employer"):
        return jsonify(message="Choose job seeker or employer."), 400
    if len(password.encode("utf-8")) > 72:
        return jsonify(message="This password exceeds the 72-byte limit."), 400
    if db.session.scalar(db.select(User.id).where(db.func.lower(User.email) == email.lower())):
        return jsonify(message="User already exists"), 400
    user = User(email=email.lower(), password=bcrypt.generate_password_hash(password).decode(), role=role)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(message="User already exists"), 400
    return jsonify(message="User registered successfully", **session_response(user)), 201


@auth_bp.post("/login")
def login():
    email, password, _ = credentials()
    user = db.session.scalar(db.select(User).where(db.func.lower(User.email) == email.lower()))
    if not user or not password or len(password.encode("utf-8")) > 72 or not bcrypt.check_password_hash(user.password, password):
        return jsonify(message="Invalid credentials"), 401
    return jsonify(session_response(user))


@auth_bp.get("/profile")
@jwt_required()
def profile():
    user = db.session.get(User, get_jwt_identity())
    if user is None:
        return jsonify(message="Account unavailable"), 401
    return jsonify(message="Authenticated request successful.", user=identity(user))
