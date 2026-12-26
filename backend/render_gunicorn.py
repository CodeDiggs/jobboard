"""One web worker shares its attached disk with the approved-feed refresher."""
import os
from threading import Thread

bind = "0.0.0.0:" + os.environ.get("PORT", "10000")
workers = 1
worker_class = "asgi"
asgi_lifespan = "on"
timeout = 90
graceful_timeout = 25
control_socket_disable = True

# Before any thread starts, so the forked worker inherits the cap (IJB-SRE-0219).
ARENAS_LIMITED = False
if os.environ.get("JOBBOARD_ENV") == "production":
    from utils.memory_release import limit_arenas
    ARENAS_LIMITED = limit_arenas()


def post_worker_init(worker):
    from utils.live_board import LiveBoard
    app = worker.asgi
    worker.asgi = LiveBoard(app, worker_running=lambda: worker.alive)
    if os.environ.get("JOBBOARD_ENV") == "production":
        # Warning level: production has no logging setup and drops INFO.
        from utils.listing_translation import memory_report
        app.logger.warning("Translation memory check: %s", memory_report())
        app.logger.warning("Malloc arenas limited to 2: %s", "yes" if ARENAS_LIMITED else "no")
    if os.environ.get("JOBBOARD_ENV") == "production" and not app.config.get("PUBLIC_PREVIEW"):
        from utils.visa_monitor import run_loop as run_visa_monitor
        Thread(target=run_visa_monitor, args=(app,), daemon=True, name="visa-monitor").start()
        from utils.database_backup import run_loop as run_backups
        Thread(target=run_backups, args=(app,), daemon=True, name="database-backup").start()
    if os.environ.get("JOBBOARD_REFRESH_OPEN", "").lower() == "true":
        from extensions import db
        from routes.workinbelize_website import run_loop as run_belize
        from utils.partner_availability import run_loop as run_widgets
        from routes.acer_website import run_loop as run_acer
        from utils.hosted_refresh import run_refresh_loop
        from utils.platsbanken_stream import run_stream_loop
        from utils.forem import run_forem_loop
        from utils.solid_jobs import run_solid_loop
        from utils.himalayas import run_loop as run_himalayas
        from utils.nav_feed import run_loop as run_nav
        from utils.headcount import run_loop as run_headcount
        with app.app_context():
            if db.engine.dialect.name == "sqlite":
                app.extensions["refresh_worker_running"] = worker.asgi.worker_running
        if not app.config.get("PUBLIC_PREVIEW"):
            Thread(target=run_widgets, args=(app,), daemon=True, name="publisher-widget-availability").start()
            Thread(target=run_belize, args=(app,), daemon=True, name="belize-vacancies").start()
            Thread(target=run_acer, args=(app,), daemon=True, name="slovenian-acer-vacancies").start()
        Thread(target=run_nav, args=(app,), daemon=True, name="nav-vacancies").start()
        Thread(target=run_headcount, args=(app,), daemon=True, name="headcount-vietnam-jobs").start()
        Thread(target=run_himalayas, args=(app,), daemon=True, name="himalayas-remote-jobs").start()
        Thread(target=run_solid_loop, args=(app,), daemon=True, name="polish-website-jobs").start()
        Thread(target=run_forem_loop, args=(app,), daemon=True, name="belgian-job-editions").start()
        Thread(target=run_stream_loop, args=(app,), daemon=True, name="swedish-job-changes").start()
        for group in ("frequent", "bulk"):
            Thread(target=run_refresh_loop, args=(app, group), daemon=True, name=f"{group}-job-feeds").start()
        from utils.job_search import run_loop as run_job_search
        Thread(target=run_job_search, args=(app,), daemon=True, name="job-search-index").start()
