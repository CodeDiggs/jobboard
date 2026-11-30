"""Refresh reviewed feeds on the same instance that owns the SQLite disk."""
import fcntl
import time
from pathlib import Path

import click

from extensions import db
from models import SourceRefresh
from utils.import_jobs import refresh_source
from utils.source_policy import CATALOG

HOUR_NS = 60 * 60 * 1_000_000_000
RETRY_SECONDS = 60 * 60


def refresh_due(app):
    with app.app_context():
        database_file = Path(db.engine.url.database)
    # Overlapping web worker generations must not both fetch the national inventories.
    with database_file.with_suffix(".refresh.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        with app.app_context():
            published = dict(db.session.execute(db.select(SourceRefresh.source, SourceRefresh.started_ns)).all())
        now = time.time_ns()
        sources = [s for s, entry in CATALOG.items() if entry["access"] == "open"]
        for source in sorted(sources, key=lambda s: (s not in {"jinji", "usajobs"}, s)):
            period = CATALOG[source].get("refresh_hours", 24) * HOUR_NS
            if published.get(source, 0) > now - period:
                continue
            try:
                with app.app_context():
                    refresh_source(source)
            except click.ClickException as error:
                app.logger.warning("Could not refresh %s: %s", source, error.format_message())
            except Exception:
                app.logger.exception("Unexpected error refreshing %s", source)


def run_refresh_loop(app):
    while True:
        try:
            refresh_due(app)
        except Exception:
            app.logger.exception("Could not start the approved feed refresh")
        time.sleep(RETRY_SECONDS)
