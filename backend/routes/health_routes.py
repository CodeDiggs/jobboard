import time
from pathlib import Path

from flask import Blueprint, current_app, jsonify
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import Job, SourceRefresh
from utils.hosted_refresh import MINUTE_NS, refresh_interval_ns, scheduled_sources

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


def stale_after_ns(source):
    # Two missed refreshes plus an hour of slack for slow publishers and restarts.
    return 2 * refresh_interval_ns(source) + 60 * MINUTE_NS


def delayed_until(source):
    """A publisher's own retry instruction, saved beside the SQLite database."""
    url = db.engine.url
    if url.get_backend_name() != "sqlite" or not url.database:
        return None
    try:
        retry_at = int(Path(url.database).with_suffix(f".{source}-retry-at").read_text())
    except (OSError, ValueError):
        return None
    return retry_at if retry_at > time.time() else None


@health_bp.get("/health/sources")
def source_freshness():
    """When each scheduled feed last published, so a broken feed is noticed within hours.

    A failed or empty refresh rolls back, so its last publication time stops moving.
    """
    try:
        published = dict(db.session.execute(db.select(SourceRefresh.source, SourceRefresh.started_ns)).all())
    except SQLAlchemyError:
        db.session.rollback()
        return jsonify(status="unavailable"), 503
    now = time.time_ns()
    sources, stale = {}, []
    for source in sorted(scheduled_sources(current_app)):
        started = published.get(source)
        entry = {"interval_minutes": refresh_interval_ns(source) // MINUTE_NS,
                 "age_minutes": None if started is None else max(0, (now - started) // MINUTE_NS)}
        if started is not None and now - started <= stale_after_ns(source):
            entry["status"] = "ok"
        elif retry_at := delayed_until(source):
            entry.update(status="delayed", retry_at=retry_at)
        else:
            entry["status"] = "never" if started is None else "stale"
            stale.append(source)
        sources[source] = entry
    response = jsonify(status="stale" if stale else "ok", checked=len(sources), stale=stale, sources=sources)
    response.cache_control.no_store = True
    return response
