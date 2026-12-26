from pathlib import Path

from flask import Blueprint, Flask
from sqlalchemy.engine import make_url

from extensions import db, init_extensions
from utils.local_database import copy_legacy_agreements, private_database


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    theme_files = Path(__file__).resolve().parents[2] / "jobboard-frontend/public/theme"
    app.register_blueprint(Blueprint("theme", __name__, static_folder=str(theme_files), static_url_path="/theme"))
    app.config.from_object("config.Config")
    if config:
        app.config.update(config)
    app.config.setdefault("LOCAL_TRANSLATION_ENABLED", not app.testing)
    # Model-translated job titles were wrong in 44 of 99 live Vietnamese cards
    # (IJB-TR-0197). The site shows reviewed wording or the published title
    # unless JOBBOARD_MACHINE_TRANSLATED_TITLES=true. Tests keep the model path.
    app.config.setdefault("MACHINE_TRANSLATED_TITLES", app.testing)
    # Free-text descriptions translated by the model changed a fact in 4 of 5
    # live Swedish samples (IJB-TR-0198). Reviewed lines and phrases still show;
    # the rest keeps the published text unless
    # JOBBOARD_MACHINE_TRANSLATED_DESCRIPTIONS=true. Tests keep the model path.
    app.config.setdefault("MACHINE_TRANSLATED_DESCRIPTIONS", app.testing)
    # Pay and visa text is shown in the reader's language only from reviewed
    # rules (IJB-TR-0199); anything else keeps the published wording unless
    # JOBBOARD_MACHINE_TRANSLATED_PAY_AND_VISA=true. Tests keep the model path.
    app.config.setdefault("MACHINE_TRANSLATED_PAY_AND_VISA", app.testing)
    if not app.config["SQLALCHEMY_DATABASE_URI"]:
        app.config["SQLALCHEMY_DATABASE_URI"] = private_database(app.instance_path)
    catalog = make_url(app.config["SQLALCHEMY_DATABASE_URI"])
    receipts = catalog
    if (app.config["JOBBOARD_ENV"] == "production" and not app.config.get("PUBLIC_PREVIEW")
            and catalog.get_backend_name() == "sqlite" and Path(catalog.database or "").is_absolute()):
        receipts = catalog.set(database=catalog.database + ".agreements.sqlite3")
    app.config["SQLALCHEMY_BINDS"] = {
        **(app.config.get("SQLALCHEMY_BINDS") or {}),
        "agreements": {**(app.config.get("SQLALCHEMY_ENGINE_OPTIONS") or {}), "url": receipts},
    }
    init_extensions(app)

    from routes.aggregate_routes import aggregate_bp
    from routes.visitor_terms import agreement
    from routes.visa_directory import visa
    from routes.faq import faq
    from routes.privacy import privacy
    from routes.auth_routes import auth_bp
    from routes.external.gaijinpot_routes import gaijinpot_bp
    from routes.external.indeed_routes import indeed_bp
    from routes.external.japanjobs_routes import japanjobs_bp
    from routes.health_routes import health_bp
    from routes.forem_routes import forem
    from routes.solid_website import solid_website
    from routes.getonboard_website import getonboard_website
    from routes.himalayas_website import himalayas_website
    from routes.nav_website import nav_website
    from routes.workinbelize_website import workinbelize
    from routes.acer_website import acer
    from routes.headcount_website import headcount_website
    from routes.job_routes import job_bp
    from routes.marketplace import market
    from utils.import_jobs import refresh_jobs, upgrade_usajobs_places
    from utils.coverage import source_coverage
    from utils.employer_billing import setup_billing_portal
    from utils.resume_retention import resume_retention
    from utils.email_reminders import send_reminders
    from utils.mailer import mail_opt_out
    from utils.account_deletion import delete_account

    app.register_blueprint(agreement)
    app.register_blueprint(visa)
    app.register_blueprint(faq)
    app.register_blueprint(privacy)
    app.register_blueprint(auth_bp, url_prefix="/api")
    app.register_blueprint(market, url_prefix="/api")
    app.register_blueprint(job_bp, url_prefix="/api")
    app.register_blueprint(indeed_bp, url_prefix="/api/indeed")
    app.register_blueprint(japanjobs_bp, url_prefix="/api/japanjobs")
    app.register_blueprint(gaijinpot_bp, url_prefix="/api/gaijinpot")
    app.register_blueprint(aggregate_bp, url_prefix="/api/aggregate")
    app.register_blueprint(health_bp)
    app.register_blueprint(forem, url_prefix="/api/collections/leforem")
    app.register_blueprint(solid_website)
    app.register_blueprint(getonboard_website)
    app.register_blueprint(himalayas_website)
    app.register_blueprint(nav_website)
    app.register_blueprint(workinbelize)
    app.register_blueprint(acer)
    app.register_blueprint(headcount_website)
    app.cli.add_command(refresh_jobs)
    app.cli.add_command(source_coverage)
    app.cli.add_command(setup_billing_portal)
    app.cli.add_command(resume_retention)
    app.cli.add_command(send_reminders)
    app.cli.add_command(mail_opt_out)
    app.cli.add_command(delete_account)
    with app.app_context():
        from models import deadline_index, job_location_index
        db.create_all()
        if receipts != catalog:
            copy_legacy_agreements(Path(catalog.database), Path(receipts.database))
        # create_all skips indexes on tables created by older releases.
        deadline_index.create(db.engine, checkfirst=True)
        job_location_index.create(db.engine, checkfirst=True)
        from utils import job_search
        job_search.install()
        upgrade_usajobs_places()
    return app
