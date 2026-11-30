"""Serve the Vite build and the Flask API together on Render."""
import os
from pathlib import Path

from cryptography.fernet import Fernet
from flask import jsonify, send_from_directory
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app import create_app
from extensions import db

FRONTEND = Path(__file__).resolve().parents[1] / "jobboard-frontend" / "dist"


def create_web_app():
    if not (FRONTEND / "index.html").is_file():
        raise RuntimeError("Build the frontend before starting the web service.")
    database = os.environ.get("DATABASE_URL")
    jwt_key = os.environ.get("JWT_SECRET_KEY")
    document_key = os.environ.get("RESUME_ENCRYPTION_KEY", "")
    if not database or not jwt_key:
        raise RuntimeError("Configure DATABASE_URL and a persistent JWT_SECRET_KEY.")
    if os.environ.get("JOBBOARD_ENV") != "production":
        raise RuntimeError("Set JOBBOARD_ENV=production for the hosted web entry point.")
    try:
        Fernet(document_key)
    except (ValueError, TypeError) as error:
        raise RuntimeError("Configure a persistent 256-bit base64 RESUME_ENCRYPTION_KEY.") from error

    config = {
        "JOBBOARD_ENV": "production", "SQLALCHEMY_DATABASE_URI": database, "JWT_SECRET_KEY": jwt_key,
        "RESUME_ENCRYPTION_KEY": document_key,
        "SQLALCHEMY_ENGINE_OPTIONS": {"hide_parameters": True},
        "PUBLIC_APP_URL": os.environ.get("PUBLIC_APP_URL") or os.environ.get("RENDER_EXTERNAL_URL", ""),
    }
    url = make_url(database)
    if url.get_backend_name() == "sqlite":
        filename = Path(url.database or "")
        if not filename.is_absolute() or not filename.parent.is_dir():
            raise RuntimeError("Use an absolute SQLite path under the attached persistent disk.")
        config["SQLALCHEMY_ENGINE_OPTIONS"]["connect_args"] = {"timeout": 10}
    app = create_app(config)

    @app.errorhandler(OperationalError)
    def storage_unavailable(error):
        db.session.rollback()
        app.logger.warning("Database operation unavailable (%s)", type(error.orig).__name__)
        return jsonify(message="Storage is temporarily busy or unavailable. Please retry."), 503, {"Retry-After": "10"}

    @app.get("/")
    def home():
        response = send_from_directory(FRONTEND, "index.html")
        response.cache_control.no_cache = True
        return response

    @app.get("/assets/<path:filename>")
    def assets(filename):
        response = send_from_directory(FRONTEND / "assets", filename, max_age=31536000)
        response.cache_control.immutable = True
        return response

    @app.get("/codediggs.png")
    def logo():
        return send_from_directory(FRONTEND, "codediggs.png")

    return app
