"""Consume NAV's change feed for vacancies explicitly located in Svalbard or Jan Mayen."""
import fcntl
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import requests
from flask import current_app
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import NavFeedState, NavOffer
from utils.feed_common import AGENT, PublisherRateLimit, end_of_day, public_url
from utils.listing_version import mark_listings_changed
from utils.source_policy import CATALOG

BASE = "https://pam-stilling-feed.nav.no"
INDEX = "/api/v1/feed"
UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
PAGE = re.compile(INDEX + "/" + UUID)
PLACES = {"SVALBARD", "JAN MAYEN"}
OSLO = ZoneInfo("Europe/Oslo")
HOUR = 3600
POLL_INTERVAL = HOUR // 4
# A refused credential stays refused until someone replaces it, which restarts the service.
# So after a 401 or 403 the feed is asked again only once a day, and once when the process starts.
AUTH_RETRY = 24 * HOUR


class NavFeedError(ValueError):
    """An operator diagnostic containing only fixed labels and HTTP status codes."""


class NavAuthorizationError(NavFeedError):
    """The feed or a vacancy detail rejected the configured credential."""


def authorization(value):
    value = value.strip()
    if value[:7].lower() == "bearer ":
        value = value[7:].strip()
    if value.lower().startswith(("https://", "http://")):
        raise NavFeedError("NAV_FEED_TOKEN contains a URL; use the issued bearer credential")
    if not re.fullmatch(r"[A-Za-z0-9._~+/\-]+=*", value):
        raise NavFeedError("NAV_FEED_TOKEN must contain one bearer credential")
    return "Bearer " + value


def enabled():
    return (not current_app.config.get("PUBLIC_PREVIEW") and CATALOG["nav"]["access"] == "website"
            and not CATALOG["nav"].get("publisher_check_paused") and bool(os.environ.get("NAV_FEED_TOKEN")))


def timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return int((parsed if parsed.tzinfo else parsed.replace(tzinfo=OSLO)).timestamp())


def application_deadline(value):
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return end_of_day(date.fromisoformat(value), "Europe/Oslo")
        except ValueError:
            return None
    return timestamp(value)


def original_application(value):
    url = public_url(value)
    if not url:
        return None
    parts = urlsplit(url)
    # On these two services the path identifies an individual application.
    if parts.hostname.endswith(".easycruit.com") and re.fullmatch(r"/vacancy/application/\d+/\d+/?", parts.path):
        return url
    if parts.hostname == "jobseeker.jobbnorge.no" and re.fullmatch(r"/apply/\d+/?", parts.path):
        return url
    return None


def selected_offer(entry, uid, now):
    if entry.get("uuid") != uid:
        raise NavFeedError("NAV detail identity mismatch")
    if entry["status"] != "ACTIVE":
        return None
    ad = entry["ad_content"]
    if ad.get("uuid") != uid:
        raise NavFeedError("NAV advertisement identity mismatch")
    cities = set()
    for place in ad.get("workLocations") or ():
        country = (place.get("country") or "").strip().upper()
        county = (place.get("county") or "").strip().upper()
        city = (place.get("city") or "").strip()
        if country not in {"NORGE", "NORWAY", "NO", "SJ", "SVALBARD OG JAN MAYEN"} or county not in PLACES or not city:
            return None
        cities.add(city)
    published = timestamp(ad.get("published"))
    expires = timestamp(ad.get("expires"))
    due = application_deadline(ad.get("applicationDue"))
    title = (ad.get("title") or "").strip()
    company = ((ad.get("employer") or {}).get("name") or "").strip()
    apply = original_application(ad.get("applicationUrl"))
    if not all((cities, title, company, apply, published, expires, due)) or not published <= now < min(expires, due):
        return None
    return dict(title=title, company=company, city=", ".join(sorted(cities)),
                apply_url=apply, visible_until=min(expires, due, now + HOUR))


def get(session, path, headers=None):
    response = session.get(BASE + path, headers=headers, timeout=(4, 10), allow_redirects=False)
    if response.status_code in (401, 403):
        resource = "detail" if path.startswith("/api/v1/feedentry/") else "feed"
        raise NavAuthorizationError(f"NAV {resource} returned HTTP {response.status_code}")
    if response.status_code == 429:
        raise PublisherRateLimit("pam-stilling-feed.nav.no", response.headers.get("Retry-After"))
    return response


def update_offer(session, uid, now):
    response = get(session, "/api/v1/feedentry/" + uid)
    if response.status_code in (404, 410):
        values = None
    elif response.status_code == 200:
        values = selected_offer(response.json(), uid, now)
    else:
        raise NavFeedError(f"NAV detail returned HTTP {response.status_code}")
    if values is None:
        return bool(db.session.execute(db.delete(NavOffer).where(NavOffer.uuid == uid)).rowcount)
    db.session.merge(NavOffer(uuid=uid, **values))
    return True


def refresh(session, now, ignore_schedule=False):
    state = db.session.get(NavFeedState, 1)
    if state is None:
        state = NavFeedState(id=1, page=INDEX, next_poll=0, next_review=0)
        db.session.add(state)
        db.session.commit()
    if state.next_poll > now and not ignore_schedule:
        return
    try:
        consume(session, state, now)
    except NavAuthorizationError as error:
        # Discard the incomplete page or review before recording the shared retry time.
        db.session.rollback()
        retry_at = int(time.time()) + AUTH_RETRY
        state.next_poll = retry_at
        db.session.commit()
        current_app.logger.warning("NAV refresh deferred (%s). Next request at or after %s",
                                   error, datetime.fromtimestamp(retry_at, timezone.utc).isoformat())


def consume(session, state, now):
    if state.next_review <= now:
        reviewed = False
        for uid in list(db.session.scalars(db.select(NavOffer.uuid))):
            reviewed |= update_offer(session, uid, now)
        state.next_review = now + HOUR // 2
        if reviewed:
            mark_listings_changed()
        db.session.commit()

    for _ in range(12):
        if state.page == INDEX:
            start = datetime.fromtimestamp(now, timezone.utc) - timedelta(days=45)
            headers = {"If-Modified-Since": format_datetime(start, usegmt=True)}
        elif PAGE.fullmatch(state.page):
            headers = {"If-None-Match": state.etag} if state.etag else {}
        else:
            raise NavFeedError("Unexpected NAV feed cursor")
        response = get(session, state.page, headers)
        if response.status_code == 304:
            state.next_poll = now + POLL_INTERVAL
            db.session.commit()
            return
        if response.status_code in (404, 410) and state.page != INDEX:
            state.page, state.etag = INDEX, None
            state.next_poll = now + 60
            db.session.commit()
            return
        if response.status_code != 200:
            raise NavFeedError(f"NAV feed returned HTTP {response.status_code}")
        page = response.json()
        here, following = page["feed_url"], page["next_url"]
        if not PAGE.fullmatch(here) or (following is not None and (not PAGE.fullmatch(following) or following == here)):
            raise NavFeedError("Unexpected NAV continuation")
        changed = False
        known = set(db.session.scalars(db.select(NavOffer.uuid)))
        for item in page["items"]:
            uid, header = item["id"], item["_feed_entry"]
            if (not isinstance(uid, str) or not re.fullmatch(UUID, uid) or header["uuid"] != uid
                    or item["url"] != "/api/v1/feedentry/" + uid):
                raise NavFeedError("Invalid NAV feed entry")
            if header["status"] != "ACTIVE":
                if uid in known:
                    db.session.execute(db.delete(NavOffer).where(NavOffer.uuid == uid))
                    known.discard(uid)
                    changed = True
            elif (header.get("municipal") or "").strip().upper() in PLACES or uid in known:
                # The authoritative detail also catches a move to the mainland.
                changed |= update_offer(session, uid, now)
                known.add(uid)
        if changed:
            mark_listings_changed()
        state.page = following or here
        state.etag = None if following else response.headers.get("ETag")
        state.next_poll = 0 if following else now + POLL_INTERVAL
        db.session.commit()
        if not following:
            return


def visible():
    return db.select(NavOffer).where(NavOffer.visible_until > int(time.time()) if enabled() else db.false())


def count():
    return db.session.scalar(visible().with_only_columns(db.func.count(NavOffer.uuid))) if enabled() else 0


def run_loop(app):
    with app.app_context():
        if not enabled():
            return
        lock_file = Path(db.engine.url.database).with_suffix(".nav-refresh.lock")
    with lock_file.open("a") as lock, requests.Session() as session:
        try:
            bearer = authorization(os.environ["NAV_FEED_TOKEN"])
        except NavFeedError as error:
            app.logger.warning("NAV refresh disabled until configuration changes (%s)", error)
            return
        session.headers.update({"Authorization": bearer,
                                "Accept": "application/json", "User-Agent": AGENT})
        # The first pass after start-up ignores a stored retry time, so a replaced credential is tried at once.
        starting = True
        while True:
            delay = 30
            with app.app_context():
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    first, starting = starting, False
                    refresh(session, int(time.time()), ignore_schedule=first)
                except BlockingIOError:
                    pass
                except PublisherRateLimit as error:
                    delay = max(30, error.retry_at - int(time.time()))
                except NavFeedError as error:
                    app.logger.warning("NAV refresh deferred (%s)", error)
                    delay = 60
                except (requests.RequestException, SQLAlchemyError, ValueError, KeyError, TypeError) as error:
                    # A request exception can carry request details. Log only its class.
                    app.logger.warning("NAV refresh deferred (%s)", type(error).__name__)
                    delay = 60
                finally:
                    fcntl.flock(lock, fcntl.LOCK_UN)
            time.sleep(delay)
