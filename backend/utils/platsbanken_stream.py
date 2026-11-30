"""Incremental Platsbanken additions, edits, moves and withdrawals between full imports."""
import fcntl
import json
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from itertools import chain
from pathlib import Path
from zoneinfo import ZoneInfo

import ijson
import requests

from extensions import db
from models import JobOrigin, SourceRefresh, StreamCursor
from utils.feed_common import AGENT
from utils.import_jobs import _batches, write_batch
from utils.listing_version import mark_listings_changed
from utils.platsbanken import normalize_ad
from utils.source_policy import require_permission

SOURCE = "platsbanken"
STREAM_URL = "https://jobstream.api.jobtechdev.se/v2/stream"
INTERVAL = 60
WINDOW = 15 * 60


def window_start(baseline, cursor):
    return cursor.through if cursor and cursor.snapshot_ns == baseline else baseline // 1_000_000_000


def fetch_events(start, end):
    def stamp(epoch):
        return datetime.fromtimestamp(epoch, timezone.utc).isoformat()
    with requests.get(STREAM_URL, params={"updated-after": stamp(start), "updated-before": stamp(end)},
                      headers={"User-Agent": AGENT, "Accept": "application/json"},
                      timeout=(10, 60), stream=True, allow_redirects=False) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError("Expected a complete JobStream response")
        response.raw.decode_content = True
        events = ijson.parse(response.raw, use_float=True)
        first = next(events, None)
        if first != ("", "start_array", None):
            raise ValueError("Unrecognized JobStream response")
        yield from ijson.items(chain([first], events), "item")


def stage_events(staging, events):
    staging.execute("CREATE TABLE changes (id TEXT PRIMARY KEY, stamp INTEGER NOT NULL, payload TEXT)")
    for ad in events:
        ref = str(ad["id"])
        if not (ref.isascii() and ref.isdecimal() and isinstance(ad.get("removed"), bool)):
            raise ValueError("Invalid Swedish change event")
        stamp = ad.get("timestamp")
        if not isinstance(stamp, int):
            if not ad["removed"]:
                raise ValueError("Missing Swedish change timestamp")
            removed = datetime.fromisoformat(ad["removed_date"])
            if removed.tzinfo is None:
                removed = removed.replace(tzinfo=ZoneInfo("Europe/Stockholm"))
            stamp = int(removed.timestamp() * 1000)
        row = normalize_ad(ad)
        staging.execute("""INSERT INTO changes VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE
            SET stamp=excluded.stamp, payload=excluded.payload WHERE excluded.stamp > changes.stamp
            OR (excluded.stamp = changes.stamp AND excluded.payload IS NULL)""",
            (ref, stamp, json.dumps(row, ensure_ascii=False) if row else None))


def refresh_changes():
    require_permission(SOURCE)
    with db.session.begin():
        baseline = db.session.scalar(db.select(SourceRefresh.started_ns).where(SourceRefresh.source == SOURCE))
        if baseline is None:
            return
        start = window_start(baseline, db.session.get(StreamCursor, SOURCE))
    end = min(int(time.time()) - 5, start + WINDOW)
    if end <= start:
        return
    # Disk-backed staging also handles publishers withdrawing a whole batch together.
    with closing(sqlite3.connect("")) as staging:
        stage_events(staging, fetch_events(start - 60, end))
        with db.session.begin():
            # A long full import may finish while changes are in flight. Resume
            # from that snapshot's start and never apply a stale window over it.
            guard = db.update(SourceRefresh).where(SourceRefresh.source == SOURCE,
                SourceRefresh.started_ns == baseline).values(started_ns=baseline)
            if not db.session.execute(guard).rowcount:
                return
            cursor = db.session.get(StreamCursor, SOURCE)
            if window_start(baseline, cursor) != start:
                return
            changed = False
            for batch in _batches(staging.execute("SELECT id, payload FROM changes")):
                rows = {key: json.loads(payload) for key, payload in batch if payload is not None}
                withdrawn = [key for key, payload in batch if payload is None]
                if rows and write_batch(SOURCE, rows):
                    changed = True
                if withdrawn:
                    removed = db.session.execute(db.update(JobOrigin).where(JobOrigin.source == SOURCE,
                        JobOrigin.external_id.in_(withdrawn), JobOrigin.active.is_(True)).values(active=False))
                    changed |= bool(removed.rowcount)
            if changed:
                mark_listings_changed()
            db.session.merge(StreamCursor(source=SOURCE, snapshot_ns=baseline, through=end))
    return end, changed


def retry_delay(error, backoff):
    delay = min(backoff * 2, 900)
    if isinstance(error, requests.HTTPError) and error.response is not None:
        retry = error.response.headers.get("Retry-After", "")
        if retry.isdigit():
            return max(delay, int(retry))
        if retry:
            try:
                return max(delay, parsedate_to_datetime(retry).timestamp() - time.time())
            except (TypeError, ValueError, OverflowError):
                pass
    return delay


def run_stream_loop(app):
    with app.app_context():
        lockfile = Path(db.engine.url.database).with_suffix(".jobstream.lock")
    delay = INTERVAL
    while True:
        try:
            with lockfile.open("a+") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                lock.seek(0)
                due = float(lock.read() or 0)
                if time.time() >= due:
                    def next_check(seconds):
                        lock.seek(0)
                        lock.truncate()
                        lock.write(str(time.time() + seconds))
                        lock.flush()
                    next_check(INTERVAL)
                    try:
                        with app.app_context():
                            result = refresh_changes()
                        delay = INTERVAL
                        if result and result[1]:
                            app.logger.info("Published Swedish vacancy changes through %s", result[0])
                    except Exception as error:
                        delay = retry_delay(error, delay)
                        next_check(delay)
                        app.logger.warning("Swedish changes delayed: %s", error)
        except BlockingIOError:
            pass
        except Exception:
            app.logger.exception("Could not check Swedish vacancy changes")
        time.sleep(INTERVAL)
