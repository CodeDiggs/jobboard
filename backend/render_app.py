"""Serve the Vite build and the Flask API together on Render."""
import os
from pathlib import Path

from cryptography.fernet import Fernet
from flask import Response, jsonify, request, send_from_directory
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app import create_app
from extensions import db
from utils.preview_catalog import CATALOG_FILE
from utils.site_language import LANGUAGE_VARY, reading_language

FRONTEND = Path(__file__).resolve().parents[1] / "jobboard-frontend" / "dist"


def create_web_app():
    if not (FRONTEND / "index.html").is_file():
        raise RuntimeError("Build the frontend before starting the web service.")
    database = os.environ.get("DATABASE_URL")
    jwt_key = os.environ.get("JWT_SECRET_KEY")
    document_key = os.environ.get("RESUME_ENCRYPTION_KEY", "")
    if os.environ.get("JOBBOARD_ENV") != "production":
        raise RuntimeError("Set JOBBOARD_ENV=production for the hosted web entry point.")
    config = {
        "JOBBOARD_ENV": "production",
        "SQLALCHEMY_ENGINE_OPTIONS": {"hide_parameters": True},
        "PUBLIC_APP_URL": os.environ.get("PUBLIC_APP_URL") or os.environ.get("RENDER_EXTERNAL_URL", ""),
    }
    preview = os.environ.get("JOBBOARD_PUBLIC_PREVIEW", "").lower() == "true"
    if preview:
        if not CATALOG_FILE.is_file():
            raise RuntimeError("Build the public preview catalog before starting the service.")
        database = "sqlite:///" + str(CATALOG_FILE)
        config.update(PUBLIC_PREVIEW=True, STRIPE_SECRET_KEY=None, STRIPE_WEBHOOK_SECRET=None)
    else:
        if not database or not jwt_key:
            raise RuntimeError("Configure DATABASE_URL and a persistent JWT_SECRET_KEY.")
        try:
            Fernet(document_key)
        except (ValueError, TypeError) as error:
            raise RuntimeError("Configure a persistent 256-bit base64 RESUME_ENCRYPTION_KEY.") from error
        config.update(JWT_SECRET_KEY=jwt_key, RESUME_ENCRYPTION_KEY=document_key)
    config["SQLALCHEMY_DATABASE_URI"] = database
    url = make_url(database)
    if url.get_backend_name() == "sqlite":
        filename = Path(url.database or "")
        if not filename.is_absolute() or not filename.parent.is_dir():
            raise RuntimeError("Use an absolute SQLite path under the attached persistent disk.")
        config["SQLALCHEMY_ENGINE_OPTIONS"]["connect_args"] = {"timeout": 10}
        # The translation cache is optional and separate from the catalogue DB.
        # Only use the attached persistent disk, never a preview snapshot.
        if not preview and filename.is_relative_to(Path("/var/data")):
            config["PUBLIC_TRANSLATION_CACHE_PATH"] = str(filename.parent / "public-translation-cache-v1.sqlite3")
    app = create_app(config)

    if preview:
        @app.before_request
        def public_access_only():
            if request.path.startswith("/api/") and (
                request.method not in {"GET", "HEAD", "OPTIONS"}
                or request.blueprint == "auth"
                or (request.blueprint == "market" and request.endpoint not in {"market.plans", "market.banners"})
            ):
                return jsonify(message="Account features are closed during the public preview."), 503

    @app.errorhandler(OperationalError)
    def storage_unavailable(error):
        db.session.rollback()
        app.logger.warning("Database operation unavailable (%s)", type(error.orig).__name__)
        return jsonify(message="Storage is temporarily busy or unavailable. Please retry."), 503, {"Retry-After": "10"}

    index_html = (FRONTEND / "index.html").read_text(encoding="utf-8")

    @app.get("/")
    def home():
        reader = reading_language()
        # Both interpolated values come exclusively from the supported language catalog.
        html = index_html.replace('lang="en" data-auto-language=""',
                                  f'lang="{reader.effective}" data-auto-language="{reader.automatic}"', 1)
        response = Response(html, mimetype="text/html")
        response.cache_control.no_cache = True
        response.cache_control.private = True
        response.cache_control.no_store = True
        response.headers["Vary"] = LANGUAGE_VARY
        response.headers["Content-Language"] = reader.effective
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
