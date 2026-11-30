import time

from flask import Blueprint, current_app, jsonify
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import Job

health_bp = Blueprint("health", __name__)
started = time.monotonic()


@health_bp.get("/health")
def health_check():
    try:
        db.session.execute(db.select(Job.id).limit(1)).first()
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(status="unavailable"), 503
    return jsonify(status="ok", uptime_seconds=round(time.monotonic() - started, 2),
                   public_preview=current_app.config.get("PUBLIC_PREVIEW", False))
