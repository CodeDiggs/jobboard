"""Polish workplaces for SOLID.Jobs' website-display permission."""
import fcntl
import hashlib
import json
import re
import time
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from uuid import UUID

import requests
from bs4 import BeautifulSoup, SoupStrainer
from flask import current_app

from extensions import db
from models import SolidOffer, SolidPlace, SourceRefresh
from utils.feed_common import AGENT
from utils.listing_version import mark_listings_changed
from utils.polish_workplaces import confirms_local_assignment, employer_text, foreign_assignment, registered_workplace

SITE = "https://solid.jobs"
DIVISIONS = ("IT", "Engineering", "Marketing", "Sales", "HR", "Logistics", "Finances", "Other")
SOURCE = "solidjobs"
WORKPLACE_REVIEW = "solidjobs-pl-workplaces-v2"
CAMPAIGN = "ijoboard"
PAGE_SIZE = 200
HOUR = 3600


def offer_link(value, *, tracked=True):
    if not isinstance(value, str):
        return False
    url = urlsplit(value)
    return (url.scheme == "https" and url.netloc == "solid.jobs" and not url.query and not url.fragment
            and (bool(re.fullmatch(r"/offer/\d+/[\w%-]+", url.path))
                 or (tracked and bool(re.fullmatch(r"/o/[\w-]+/" + CAMPAIGN, url.path)))))


def timestamp(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError("Missing time zone on SOLID.Jobs offer")
    return int(stamp.timestamp())


def inventory(session):
    current = {}
    # Both firms have advertised overseas assignments using Polish recruiting offices.
    require_employer_location = {"contrain", "h2b group"}
    uncorroborated = set()
    excluded = set()
    now = time.time()
    for division in DIVISIONS:
        page, received = 0, 0
        seen_pages = set()
        while True:
            query = {"campaign": CAMPAIGN, "pageIndex": page, "pageSize": PAGE_SIZE}
            with session.get(f"{SITE}/public-api/offers/{division}", params=query, timeout=(10, 45),
                             allow_redirects=False) as response:
                response.raise_for_status()
                data = response.json()
            if page == 0:
                expected = int(data["totalCount"])
                pages = int(data["totalPages"])
            if (data["pageIndex"] != page or data["totalCount"] != expected or data["totalPages"] != pages
                    or expected < 0 or pages < 0 or (expected and not pages)
                    or not isinstance(data["jobs"], list) or (expected and not data["jobs"])):
                raise ValueError("Incomplete SOLID.Jobs division")
            keys = tuple(job["jobOfferKey"] for job in data["jobs"])
            if keys and keys in seen_pages:
                raise ValueError("Repeated SOLID.Jobs page")
            seen_pages.add(keys)
            received += len(data["jobs"])
            for job in data["jobs"]:
                key = str(UUID(job["jobOfferKey"]))
                if job["isRemote"] is not False or not any(map(registered_workplace, job["locations"] or [])):
                    continue
                starts, ends = timestamp(job["validFrom"]), timestamp(job["validTo"])
                if not starts <= now < ends:
                    continue
                if not offer_link(job["url"]) or not job["title"] or not job["company"]:
                    raise ValueError("Invalid original SOLID.Jobs offer")
                text = employer_text(job.get("description"))
                employer = job["company"].strip().casefold()
                if foreign_assignment(job["title"], text):
                    require_employer_location.add(employer)
                    excluded.add(key)
                    continue
                if not confirms_local_assignment(text, job["locations"]):
                    uncorroborated.add(key)
                stamp = json.dumps([job["updatedAt"], job["locations"], job["url"]], ensure_ascii=False)
                row = dict(key=key, title=job["title"], company=job["company"], link=job["url"],
                           starts=starts, ends=ends, signature=hashlib.sha256(stamp.encode()).hexdigest())
                if key in current and current[key] != row:
                    raise ValueError("Conflicting editions of the same SOLID.Jobs offer")
                current[key] = row
            page += 1
            if page >= pages:
                break
        if received != expected:
            raise ValueError("SOLID.Jobs division count changed during pagination")
    return {key: row for key, row in current.items() if key not in excluded and
            (key not in uncorroborated or row["company"].strip().casefold() not in require_employer_location)}


def reconcile(rows):
    existing = {job.key: job for job in db.session.scalars(db.select(SolidOffer))}
    first_review = db.session.get(SourceRefresh, WORKPLACE_REVIEW) is None
    changed = False
    for key, row in rows.items():
        job = existing.pop(key, None)
        if job is None:
            db.session.add(SolidOffer(**row, checked=0, retry_after=0))
            changed = True
            continue
        if job.signature != row["signature"]:
            changed |= bool(job.checked or job.places)
            job.places.clear()
            job.checked = 0
            job.retry_after = 0
        elif first_review:
            for place in list(job.places):
                if not registered_workplace(place.city):
                    job.places.remove(place)
                    changed = True
        for field, value in row.items():
            if getattr(job, field) != value:
                changed |= bool(job.places)
                setattr(job, field, value)
    for job in existing.values():
        changed |= not job.checked or bool(job.places)
        db.session.delete(job)
    if changed:
        mark_listings_changed()
    db.session.merge(SourceRefresh(source=WORKPLACE_REVIEW, started_ns=time.time_ns()))
    db.session.commit()


def polish_places(html, notice_url):
    scripts = BeautifulSoup(html, "html.parser", parse_only=SoupStrainer("script", type="application/ld+json"))
    notice_id = urlsplit(notice_url).path.split("/")[2]
    for script in scripts.find_all("script"):
        data = json.loads(script.get_text())
        nodes = data if isinstance(data, list) else data.get("@graph", [data])
        for job in nodes:
            if job.get("@type") != "JobPosting":
                continue
            identifier = job.get("identifier") or {}
            if str(identifier.get("value")) != notice_id or job.get("jobLocationType") == "TELECOMMUTE":
                continue
            places = job.get("jobLocation") or []
            cities = set()
            for place in places if isinstance(places, list) else [places]:
                address = place.get("address") or {}
                country = address.get("addressCountry")
                if isinstance(country, dict):
                    country = country.get("name")
                city = (address.get("addressLocality") or "").strip()
                if country == "PL" and registered_workplace(city):
                    cities.add(city)
            return sorted(cities)
    return []


def verify_offer(session, link):
    if not offer_link(link):
        raise ValueError("Unexpected SOLID.Jobs link")
    if link.endswith("/" + CAMPAIGN):
        # Reserve the visitor campaign for actual visitors.
        link += "-verification"
    # Prefer the publisher's original notice. Resolve only same-site offer links.
    for _ in range(4):
        with session.get(link, timeout=(10, 25), allow_redirects=False) as response:
            if response.is_redirect:
                link = urljoin(link, response.headers["Location"])
                if not offer_link(link, tracked=False):
                    return []
                continue
            if response.status_code in (404, 410):
                return []
            response.raise_for_status()
            if not offer_link(link, tracked=False):
                return []
            return polish_places(response.content, link)
    raise ValueError("SOLID.Jobs original notice did not resolve")


def visible_offers(region=""):
    now = int(time.time())
    where = SolidOffer.places.any(SolidPlace.city == region) if region else SolidOffer.places.any()
    reviewed = db.select(SourceRefresh.source).where(SourceRefresh.source == WORKPLACE_REVIEW).exists()
    return db.select(SolidOffer).where(reviewed, SolidOffer.starts <= now, SolidOffer.ends > now, where)


def country_count(region=""):
    return db.session.scalar(visible_offers(region).with_only_columns(db.func.count(SolidOffer.key))) or 0


def verify_batch(session, limit=20):
    now = int(time.time())
    # Recheck unchanged records weekly. Edited records lose their old locations immediately.
    statement = db.select(SolidOffer.key, SolidOffer.signature, SolidOffer.link).where(
        SolidOffer.checked < now - 7 * 24 * HOUR, SolidOffer.ends > now, SolidOffer.retry_after <= now
    ).order_by(SolidOffer.checked, SolidOffer.starts.desc(), SolidOffer.key).limit(limit)
    pending = db.session.execute(statement).all()
    db.session.remove()
    if not pending:
        return False
    checked = []
    deferred = []
    publisher_error = None
    for key, signature, link in pending:
        started = time.monotonic()
        try:
            checked.append((key, signature, verify_offer(session, link)))
        except requests.HTTPError as error:
            if error.response is not None and error.response.status_code in (401, 403, 429):
                publisher_error = error
                break
            deferred.append(key)
        except (ValueError, requests.RequestException):
            deferred.append(key)
        time.sleep(max(0, .8 - (time.monotonic() - started)))
    changed = False
    for key, signature, cities in checked:
        job = db.session.get(SolidOffer, key)
        if job and job.signature == signature:
            old = {p.city for p in job.places}
            for p in list(job.places):
                if p.city not in cities:
                    job.places.remove(p)
            job.places.extend(SolidPlace(city=city) for city in cities if city not in old)
            changed |= not job.checked or old != set(cities)
            job.checked = now
    if changed:
        mark_listings_changed()
    if deferred:
        db.session.execute(db.update(SolidOffer).where(SolidOffer.key.in_(deferred)).values(retry_after=now + HOUR))
        current_app.logger.warning("Deferred %d SOLID.Jobs workplace checks", len(deferred))
    db.session.commit()
    if publisher_error is not None:
        raise publisher_error
    return True


def run_solid_loop(app):
    with app.app_context():
        path = Path(db.engine.url.database).with_suffix(".solidjobs.lock")
    with requests.Session() as session:
        session.headers["User-Agent"] = AGENT
        while True:
            delay = 60
            try:
                with path.open("a") as lock, app.app_context():
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    stamp = db.session.scalar(db.select(SourceRefresh.started_ns).where(SourceRefresh.source == WORKPLACE_REVIEW))
                    db.session.remove()
                    if not stamp or time.time_ns() - stamp >= HOUR * 1_000_000_000:
                        reconcile(inventory(session))
                    if verify_batch(session):
                        delay = 1
            except BlockingIOError:
                pass
            except requests.HTTPError as error:
                delay = 300
                if error.response is not None:
                    wait = error.response.headers.get("Retry-After", "")
                    if wait.isdecimal():
                        delay = max(delay, int(wait))
                    elif wait:
                        try:
                            delay = max(delay, parsedate_to_datetime(wait).timestamp() - time.time())
                        except (TypeError, ValueError, OverflowError):
                            pass
                app.logger.warning("SOLID.Jobs returned an HTTP error; retrying after %.0f seconds: %s", delay, error)
            except (ValueError, OSError, requests.RequestException) as error:
                app.logger.warning("SOLID.Jobs website refresh delayed: %s", error)
                delay = 300
            except Exception:
                app.logger.exception("Unexpected SOLID.Jobs website refresh failure")
                delay = 300
            time.sleep(delay)
