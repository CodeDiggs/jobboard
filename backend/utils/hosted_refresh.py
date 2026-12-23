"""Refresh reviewed feeds on the same instance that owns the SQLite disk."""
import fcntl
import time
from pathlib import Path

import click

from extensions import db
from models import SourcePublication, SourceRefresh
from utils import getonboard
from utils.feed_common import PublisherRateLimit
from utils.import_jobs import RefreshStopped, refresh_source, refresh_worker_running
from utils.mission_editions import EDITION_SOURCES
from utils.source_policy import CATALOG

MINUTE_NS = 60 * 1_000_000_000
FREQUENT = {"drhfpnc", "jerseyjobs", "jinji", "helsinkicity", "irishhea", "eucareers", "carieremd", "eeascv", "eeasgn", "eeascivilposts", "enestam", "werkencw", "werkensx", "werkenstages", "rcnbq", "frdiplomatie", getonboard.SOURCE}


def refresh_interval_ns(source):
    entry = CATALOG[source]
    return entry.get("refresh_minutes", 60 * entry.get("refresh_hours", 24)) * MINUTE_NS


def scheduled_sources(app, *, include_website=True):
    """The feeds the hosted refresh loops publish on a schedule."""
    sources = [s for s, entry in CATALOG.items()
               if entry["access"] == "open" and not entry.get("publisher_check_paused")]
    website = CATALOG.get(getonboard.SOURCE, {})
    if (include_website and not app.config.get("PUBLIC_PREVIEW")
            and website.get("access") == "website" and not website.get("publisher_check_paused")):
        sources.append(getonboard.SOURCE)
    return sources


def refresh_due(app, *, group=None, retry_after=None):
    with app.app_context():
        database_file = Path(db.engine.url.database)
    # Overlapping web worker generations must not both fetch the national inventories.
    lock_suffix = ".frequent-refresh.lock" if group == "frequent" else ".refresh.lock"
    with database_file.with_suffix(lock_suffix).open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        with app.app_context():
            editions = db.select(SourceRefresh.source, SourceRefresh.started_ns, SourcePublication.digest).outerjoin(
                SourcePublication, SourcePublication.source == SourceRefresh.source)
            published = {}
            upgrades = set()
            for source, started, digest in db.session.execute(editions):
                policy = CATALOG.get(source, {})
                expected = policy.get("publication_version") or policy.get("import_version")
                if expected is None or expected == digest:
                    published[source] = started
                elif policy.get("import_version"):
                    upgrades.add(source)
        sources = scheduled_sources(app, include_website=group == "frequent")
        for source in sorted(sources, key=lambda s: (s not in upgrades, s not in {"jinji", "usajobs"}, s)):
            if not refresh_worker_running(app):
                return
            if group and (group == "frequent") != (source in FREQUENT):
                continue
            minutes = refresh_interval_ns(source) // MINUTE_NS
            if published.get(source, 0) > time.time_ns() - minutes * MINUTE_NS:
                continue
            if retry_after is not None and retry_after.get(source, 0) > time.monotonic():
                continue
            cooldown = database_file.with_suffix(f".{source}-retry-at")
            try:
                if cooldown.is_file() and int(cooldown.read_text()) > time.time():
                    continue
                with app.app_context():
                    if source == getonboard.SOURCE:
                        getonboard.refresh()
                    else:
                        refresh_source(source)
                if retry_after is not None and source in EDITION_SOURCES:
                    # The hour's edition may still be collecting at the publisher.
                    retry_after[source] = time.monotonic() + 15 * 60
                continue
            except RefreshStopped:
                app.logger.warning("Stopped %s publication at worker shutdown. Last complete snapshot retained.", source)
                return
            except (PublisherRateLimit, click.ClickException) as error:
                # Indexed imports wrap collection errors for the Flask CLI.
                delay = error.__cause__ if isinstance(error, click.ClickException) else error
                if isinstance(delay, PublisherRateLimit):
                    pending = cooldown.with_name(cooldown.name + ".tmp")
                    pending.write_text(str(delay.retry_at))
                    pending.replace(cooldown)
                    app.logger.warning("Publisher delayed %s until %s", source, delay.retry_at)
                else:
                    app.logger.warning("Could not refresh %s: %s", source, error.format_message())
            except Exception:
                app.logger.exception("Unexpected error refreshing %s", source)
            if retry_after is not None:
                retry_after[source] = time.monotonic() + min(3600, minutes * 60)


def run_refresh_loop(app, group):
    retry_after = {}
    while refresh_worker_running(app):
        try:
            refresh_due(app, group=group, retry_after=retry_after)
        except Exception:
            app.logger.exception("Could not start the approved feed refresh")
        time.sleep(60)
