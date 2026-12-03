"""A selection of remote jobs for residents of each market. Keep records off public feeds."""
import fcntl
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests
from babel import Locale
from flask import current_app

from extensions import db
from models import HimalayasCheck, HimalayasOffer
from utils.countries import COUNTRIES, country_code
from utils.feed_common import AGENT, PublisherRateLimit, public_url
from utils.listing_version import mark_listings_changed
from utils.source_policy import CATALOG

SEARCH = "https://himalayas.app/jobs/api/search"
HOUR = 3600
# These territories need a verified physical posting, such as a research-station assignment.
FIELD_STATIONS = {"AQ", "BV", "GS", "HM", "TF", "UM"}
MARKETS = tuple(dict.fromkeys(("BW", "GE", "LT", "OM", "AL", "IL", "ME", "PY", "QA", "SI",
                              *sorted(COUNTRIES.keys() - FIELD_STATIONS))))
NAMES = Locale.parse("en").territories
ORIGINAL_PATH = re.compile(r"/companies/[\w%-]+/jobs/[\w%-]+/?")


def enabled():
    policy = CATALOG["himalayas"]
    return policy["access"] == "website" and not policy.get("publisher_check_paused") and not current_app.config.get("PUBLIC_PREVIEW")


def selected_offers(data, market, now):
    jobs = data["jobs"]
    if not isinstance(jobs, list):
        raise ValueError("Invalid Himalayas search page")
    offers = {}
    for job in jobs:
        places = job["locationRestrictions"]
        if places is None or places == []:
            continue
        if not isinstance(places, list) or not all(isinstance(p, str) for p in places):
            raise ValueError("Invalid Himalayas location restrictions")
        # Some country searches also return distant jobs tagged with nearly every country.
        # Select only notices whose entire published location restriction resolves to this market.
        if {country_code(p) for p in places} != {market}:
            continue
        expires, published = int(job["expiryDate"]), int(job["pubDate"])
        if not published <= now < expires:
            continue
        guid, apply_url = job["guid"], job["applicationLink"]
        if not public_url(guid, {"himalayas.app"}) or not ORIGINAL_PATH.fullmatch(urlsplit(guid).path):
            continue
        if not public_url(apply_url) or apply_url != apply_url.strip():
            continue
        title, company = job["title"].strip(), job["companyName"].strip()
        if title and company:
            offers[guid] = dict(title=title, company=company, apply_url=apply_url, expires=expires)
    return offers


def search_market(market):
    # Search the country's own results for its name so globally tagged jobs cannot crowd out local roles.
    params = {"country": market, "q": NAMES.get(market, COUNTRIES[market].name), "exclude_worldwide": "true", "page": 1}
    with requests.get(SEARCH, params=params, headers={"User-Agent": AGENT}, timeout=(6, 20), allow_redirects=False) as response:
        if response.status_code == 429:
            raise PublisherRateLimit("himalayas.app", response.headers.get("Retry-After"))
        if response.status_code != 200:
            raise requests.HTTPError(f"Himalayas search HTTP {response.status_code}", response=response)
        return selected_offers(response.json(), market, int(time.time()))


def replace_market(market, offers, now):
    existing = {o.guid: o for o in db.session.scalars(db.select(HimalayasOffer).filter_by(market=market))}
    changed = False
    for guid, fields in offers.items():
        row = existing.pop(guid, None)
        visible_until = min(fields["expires"], now + 24 * HOUR)
        if row is None:
            db.session.add(HimalayasOffer(market=market, guid=guid, visible_until=visible_until, **fields))
            changed = True
        else:
            changed |= row.visible_until <= now or any(getattr(row, k) != v for k, v in fields.items())
            for key, value in fields.items():
                setattr(row, key, value)
            row.visible_until = visible_until
    for row in existing.values():
        db.session.delete(row)
    if changed or existing:
        mark_listings_changed()
    db.session.merge(HimalayasCheck(market=market, next_check=now + 12 * HOUR, last_success=now))
    db.session.commit()


def refresh_next():
    if not enabled():
        return
    now = int(time.time())
    due = dict(db.session.execute(db.select(HimalayasCheck.market, HimalayasCheck.next_check)).all())
    if due.get("*", 0) > now:
        return
    market = min(MARKETS, key=lambda code: due.get(code, 0))
    if due.get(market, 0) > now:
        return
    db.session.remove()  # Do not hold SQLite open while waiting on another site.
    try:
        offers = search_market(market)
    except PublisherRateLimit as error:
        db.session.merge(HimalayasCheck(market="*", next_check=error.retry_at))
        current_app.logger.warning("Himalayas requested a pause until %s", error.retry_at)
    except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError) as error:
        status = getattr(getattr(error, "response", None), "status_code", None)
        # A publisher-wide denial waits for operator review. Other server/network failures back off globally.
        if status in (401, 403):
            db.session.merge(HimalayasCheck(market="*", next_check=253402300799))
        elif isinstance(error, requests.RequestException) and (status is None or status >= 500):
            db.session.merge(HimalayasCheck(market="*", next_check=now + HOUR))
        db.session.merge(HimalayasCheck(market=market, next_check=now + HOUR))
        current_app.logger.warning("Himalayas search for %s deferred (%s, HTTP %s)", market, type(error).__name__, status)
    else:
        replace_market(market, offers, int(time.time()))
        return
    db.session.commit()


def run_loop(app):
    with app.app_context():
        if not enabled():
            return
        lock_path = Path(db.engine.url.database).with_suffix(".himalayas.lock")
    with lock_path.open("a") as lock:
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with app.app_context():
                    refresh_next()
            except BlockingIOError:
                pass
            except Exception:
                app.logger.exception("Could not refresh the Himalayas website collection")
            finally:
                fcntl.flock(lock, fcntl.LOCK_UN)
            time.sleep(15)


def visible_offers(market=None):
    query = db.select(HimalayasOffer).where(HimalayasOffer.visible_until > int(time.time()))
    if not enabled():
        return query.where(db.false())
    return query.filter_by(market=market) if market else query


def country_counts():
    query = visible_offers().with_only_columns(HimalayasOffer.market, db.func.count()).group_by(HimalayasOffer.market)
    return dict(db.session.execute(query).all())
