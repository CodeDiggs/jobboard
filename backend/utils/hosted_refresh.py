"""Refresh reviewed feeds on the same instance that owns the SQLite disk."""
import fcntl
import time
from pathlib import Path

import click

from extensions import db
from models import JobOrigin, SourcePublication, SourceRefresh
from utils import getonboard
from utils.feed_common import PublisherRateLimit
from utils.import_jobs import RefreshStopped, refresh_source, refresh_worker_running
from utils.listing_translation import memory_split, memory_split_line
from utils.memory_turns import TURNS
from utils.mission_editions import EDITION_SOURCES
from utils.source_policy import CATALOG

MINUTE_NS = 60 * 1_000_000_000
LARGE_IMPORT_ROWS = 1000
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


def large_import(source, *, first=False):
    """Whether a refresh may hold a whole inventory in memory (IJB-SRE-0213).

    A source's current listing count predicts its next download. Small mission and
    embassy feeds run often and finish in seconds, so they don't take the import turn
    and can't keep local translation off. A source's first import is treated as large.
    """
    if first:
        return True
    count = db.session.scalar(db.select(db.func.count()).select_from(JobOrigin).where(JobOrigin.source == source))
    db.session.remove()  # Hold no read snapshot open into the refresh.
    return count >= LARGE_IMPORT_ROWS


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
                    elif large_import(source, first=source not in published):
                        # National inventories can grow the web process by more than a
                        # translation child leaves free, so they never run beside one.
                        with TURNS.large_import(source, app.logger):
                            refresh_source(source)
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


MEMORY_LOG_SECONDS = 3600


def log_memory_split(app):
    """One WARNING line on what the instance's memory holds (production drops INFO)."""
    split = memory_split()
    if split:
        app.logger.warning("Memory split: %s", memory_split_line(split))


def run_refresh_loop(app, group):
    retry_after = {}
    next_memory_line = time.monotonic()
    while refresh_worker_running(app):
        try:
            refresh_due(app, group=group, retry_after=retry_after)
        except Exception:
            app.logger.exception("Could not start the approved feed refresh")
        if group == "bulk" and time.monotonic() >= next_memory_line:
            next_memory_line = time.monotonic() + MEMORY_LOG_SECONDS
            try:
                log_memory_split(app)
            except Exception:
                app.logger.exception("Could not read the memory split")
        time.sleep(60)
