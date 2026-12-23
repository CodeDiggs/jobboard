"""Vietnam jobs from Headcount Labs' API under ODbL 1.0, within the free monthly allowance.

Only Headcount's own values are kept: title, city, dates and links. Employer names,
logos and descriptions belong to their owners and are not licensed, so they are
never requested or stored. A weekly full pull plus hourly ``updated_since`` pulls
keeps usage far below the 100,000 free records a month, and a local budget stops
all requests before the allowance is reached.
"""
import fcntl
import os
import re
import time
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path

import requests
from flask import current_app
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import HeadcountOffer, HeadcountState
from utils.feed_common import AGENT, PublisherRateLimit, public_url
from utils.listing_version import mark_listings_changed
from utils.memory_turns import TURNS
from utils.source_policy import CATALOG

API = "https://api.headcountlabs.com/v1/jobs"
MARKET = "VN"
CLASSES = ("employer-site", "ats")  # Employer-controlled sources only.
FIELDS = "job_id,currentness,stale,title,locations,postings,job_updated_at"
CREDIT = ("Job data: Headcount Labs (https://headcountlabs.com), ODbL 1.0. Job descriptions belong to their employers. "
          "Job locations: GeoNames (CC BY 4.0). Company details © OpenStreetMap contributors and Overture Maps.")
HOUR = 3600
POLL_INTERVAL = HOUR
FULL_INTERVAL = 14 * 24 * HOUR  # Hourly incremental pulls carry closures in between.
FULL_RETRY = 24 * HOUR  # A full pull the budget can't cover waits a day; incrementals continue.
WRITE_BATCH = 500  # Commit large pulls in batches so checkout and webhooks can write in between.
WRITE_PAUSE = 0.1
AUTH_RETRY = HOUR // 4
CONFIRM_WINDOW = 36 * HOUR  # Hide anything not confirmed by a recent successful pull.
MONTHLY_BUDGET = 60_000  # Free allowance is 100,000; overage stays off at the publisher.
PAGE_SIZE = 250


class HeadcountError(ValueError):
    """Operator diagnostic with fixed labels and HTTP status codes only."""


class HeadcountAuthorizationError(HeadcountError):
    pass


def enabled():
    return (not current_app.config.get("PUBLIC_PREVIEW") and CATALOG["headcountvn"]["access"] == "website"
            and bool(os.environ.get("HEADCOUNT_API_KEY")))


def known(field):
    if isinstance(field, dict) and field.get("state") == "known":
        return field.get("value")
    return None


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return int((parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)).timestamp())


def selected(job):
    """Return the stored fields for a current Vietnam job, or None to remove it."""
    if job.get("merged_into_job_id") or job.get("currentness") != "current" or job.get("stale"):
        return None
    title = (known(job.get("title")) or "").strip()
    for posting in job.get("postings") or ():
        if posting.get("posting_status") != "listed":
            continue
        check = posting.get("latest_application_check") or {}
        if check.get("result") in ("closed", "broken"):
            continue
        place = known(posting.get("location")) or {}
        city = (place.get("city") or "").strip() if isinstance(place, dict) else ""
        if not isinstance(place, dict) or (place.get("country") or "").upper() != MARKET or place.get("remote"):
            continue
        page = public_url(known(posting.get("posting_url")))
        apply = public_url(known(posting.get("application_url"))) or page
        if not (title and city and page and apply):
            continue
        credit = posting.get("attribution") or {}
        text = link = None
        if credit.get("required"):
            text = (credit.get("text") or "").strip() or None
            link = public_url(credit.get("link"))
            if not text:
                continue  # A required credit we cannot show disqualifies the posting.
        return dict(title=title[:300], city=city[:120], posting_url=page, apply_url=apply,
                    posted=timestamp(posting.get("source_posted_at")), credit_text=text, credit_link=link)
    return None


def month_of(now):
    return datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m")


def charge(state, records, now):
    if state.month != month_of(now):
        state.month, state.records = month_of(now), 0
    state.records += records


def covers_full_pull(state, now):
    """Whether this month's remaining allowance covers a full pull with a margin."""
    used = state.records if state.month == month_of(now) else 0
    stored = db.session.scalar(db.select(db.func.count(HeadcountOffer.job_id))) or 0
    return used + stored * 5 // 4 + 2 * PAGE_SIZE <= MONTHLY_BUDGET


def within_budget(state, now):
    return state.month != month_of(now) or state.records + PAGE_SIZE <= MONTHLY_BUDGET


def get_page(session, params):
    response = session.get(API, params=params, timeout=(6, 30), allow_redirects=False)
    if response.status_code in (401, 403):
        raise HeadcountAuthorizationError(f"Headcount returned HTTP {response.status_code}")
    if response.status_code == 429:
        raise PublisherRateLimit("api.headcountlabs.com", response.headers.get("Retry-After"))
    if response.status_code == 402:
        raise HeadcountError("Headcount free allowance exhausted (HTTP 402)")
    if response.status_code != 200:
        # The structured error names the rejected parameter; it never echoes the key.
        detail = ""
        try:
            error = response.json().get("error") or {}
            detail = " ".join(str(error.get(k, "")) for k in ("code", "message", "request_id") if error.get(k))[:300]
        except (ValueError, AttributeError):
            pass
        raise HeadcountError(f"Headcount returned HTTP {response.status_code}" + (f": {detail}" if detail else ""))
    page = response.json()
    if not isinstance(page.get("data"), list) or "next_cursor" not in page:
        raise HeadcountError("Unexpected Headcount response")
    return page


def pull(session, state, now, since=None):
    """Yield every job for both source classes. Raises before a partial result is applied."""
    watermark = None
    for source_class in CLASSES:
        query = {"country": MARKET, "source_class": source_class, "fields": FIELDS, "limit": PAGE_SIZE}
        query["currentness"] = "current,uncertain,not_current" if since else "current"
        if since:
            query["updated_since"] = since
        params = query
        seen = set()
        while True:
            if not within_budget(state, now):
                raise HeadcountError("Local monthly Headcount budget reached")
            page = get_page(session, params)
            charge(state, len(page["data"]), now)
            watermark = min(filter(None, (watermark, page.get("snapshot_watermark")))) if watermark else page.get("snapshot_watermark")
            for job in page["data"]:
                yield job
            cursor = page["next_cursor"]
            if not cursor:
                break
            if cursor in seen:
                raise HeadcountError("Headcount repeated a cursor")
            seen.add(cursor)
            # Headcount ties a cursor to the same filters, fields and page size, so every page repeats them.
            params = {**query, "cursor": cursor}
    state.watermark = watermark


def refresh(session, now):
    state = db.session.get(HeadcountState, 1)
    if state is None:
        state = HeadcountState(id=1, next_poll=0, next_full=0, month="", records=0)
        db.session.add(state)
        db.session.commit()
    if state.next_poll > now:
        return
    full = state.next_full <= now or not state.watermark
    if full and state.watermark and not covers_full_pull(state, now):
        # Keep the month's allowance for incremental updates; try the full pull again tomorrow.
        state.next_full = now + FULL_RETRY
        db.session.commit()
        full = False
    with TURNS.large_import("headcount", current_app.logger) if full else nullcontext():
        _apply(session, state, now, full)


def _apply(session, state, now, full):
    try:
        jobs = list(pull(session, state, now, since=None if full else state.watermark))
    except HeadcountAuthorizationError as error:
        records, month = state.records, state.month
        db.session.rollback()
        state.records, state.month = records, month
        state.next_poll = now + AUTH_RETRY
        db.session.commit()
        current_app.logger.warning("Headcount refresh deferred (%s). Next request at or after %s", error,
                                   datetime.fromtimestamp(state.next_poll, timezone.utc).isoformat())
        return
    except HeadcountError:
        # Keep the usage count even when the pull is discarded.
        records, month = state.records, state.month
        db.session.rollback()
        state.records, state.month = records, month
        state.next_poll = now + POLL_INTERVAL
        db.session.commit()
        raise
    changed = False
    if full:
        fresh = {}
        for job in jobs:
            values = selected(job)
            if values and isinstance(job.get("job_id"), str):
                fresh[job["job_id"]] = values
        stored = set(db.session.scalars(db.select(HeadcountOffer.job_id)))
        gone = stored - set(fresh)
        # Write in batches. If the process stops partway, earlier offers keep their last confirmation
        # and stay visible until CONFIRM_WINDOW, and closed ones are removed only after every write.
        for number, (job_id, values) in enumerate(fresh.items(), 1):
            db.session.merge(HeadcountOffer(job_id=job_id, confirmed=now, **values))
            if number % WRITE_BATCH == 0:
                db.session.commit()
                time.sleep(WRITE_PAUSE)
        if gone:
            db.session.execute(db.delete(HeadcountOffer).where(HeadcountOffer.job_id.in_(gone)))
        changed |= bool(fresh) or bool(gone)
        state.next_full = now + FULL_INTERVAL
    else:
        for job in jobs:
            job_id = job.get("job_id")
            if not isinstance(job_id, str):
                continue
            values = selected(job)
            if values is None:
                changed |= bool(db.session.execute(
                    db.delete(HeadcountOffer).where(HeadcountOffer.job_id == job_id)).rowcount)
            else:
                db.session.merge(HeadcountOffer(job_id=job_id, confirmed=now, **values))
                changed = True
        # A successful incremental pull confirms every unchanged offer as still current.
        db.session.execute(db.update(HeadcountOffer).values(confirmed=now))
    state.last_success = now
    state.next_poll = now + POLL_INTERVAL
    db.session.commit()
    if full:
        offers = db.session.scalars(db.select(HeadcountOffer)).all()
        current_app.logger.info("Headcount full pull: %d offers, %d distinct postings shown", len(offers),
                                len(distinct_offers(offers)))
    if changed:
        mark_listings_changed()


def visible():
    if not enabled():
        return db.select(HeadcountOffer).where(db.false())
    return db.select(HeadcountOffer).where(HeadcountOffer.confirmed > int(time.time()) - CONFIRM_WINDOW)


def distinct_offers(offers):
    """Show each posting once. Headcount can list one posting under several job IDs, sometimes with another
    job's title (an iOS card linking to an Android posting), so a link shared by different titles is withheld."""
    titles = {}
    for offer in offers:
        titles.setdefault(offer.posting_url, set()).add(offer.title.casefold())
    shown, seen = [], set()
    for offer in offers:
        if len(titles[offer.posting_url]) > 1 or offer.posting_url in seen:
            continue
        seen.add(offer.posting_url)
        shown.append(offer)
    return shown


def count():
    return db.session.scalar(visible().with_only_columns(db.func.count(HeadcountOffer.job_id))) if enabled() else 0


def has_current_jobs(app):
    with app.app_context():
        return bool(count())


def run_loop(app):
    with app.app_context():
        if not enabled():
            return
        lock_file = Path(db.engine.url.database).with_suffix(".headcount-refresh.lock")
    key = os.environ["HEADCOUNT_API_KEY"].strip()
    if not re.fullmatch(r"[A-Za-z0-9._~+/\-]+=*", key):
        app.logger.warning("Headcount refresh disabled until configuration changes (malformed key)")
        return
    with lock_file.open("a") as lock, requests.Session() as session:
        session.headers.update({"Authorization": "Bearer " + key, "Accept": "application/json", "User-Agent": AGENT})
        while True:
            delay = 60
            with app.app_context():
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    refresh(session, int(time.time()))
                except BlockingIOError:
                    pass
                except PublisherRateLimit as error:
                    delay = max(60, error.retry_at - int(time.time()))
                except HeadcountError as error:
                    app.logger.warning("Headcount refresh deferred (%s)", error)
                except (requests.RequestException, SQLAlchemyError, ValueError, KeyError, TypeError) as error:
                    app.logger.warning("Headcount refresh deferred (%s)", type(error).__name__)
                finally:
                    fcntl.flock(lock, fcntl.LOCK_UN)
            time.sleep(delay)
