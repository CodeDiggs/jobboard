"""French diplomatic duty stations from the DGAFP export and matching official notices."""
import json
import re
import time
from datetime import datetime, time as day_time, timedelta, timezone
from functools import lru_cache
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import requests
from babel import Locale
from babel.core import get_global
from bs4 import BeautifulSoup
from flask import has_app_context

from extensions import db
from models import JobOrigin
from utils.countries import COUNTRIES
from utils.feed_common import AGENT, PublisherRateLimit
from utils.public_datasets import french_resource, french_rows

SOURCE = "frdiplomatie"
PORTAL = "https://choisirleservicepublic.gouv.fr"
MINISTRY = "Ministère de l'Europe et des Affaires étrangères"
REFERENCE = re.compile(r"MAE_[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")
DEADLINE = re.compile(r"Date limite de candidature\s*:\s*(\d{2}/\d{2}/\d{4})")
FRENCH_NAMES = {name.casefold(): code for code, name in Locale("fr").territories.items() if code in COUNTRIES}
PARIS = ZoneInfo("Europe/Paris")


@lru_cache(maxsize=1)
def diplomatic_candidates(url, size):
    # The dated export is immutable. Keep only ministry records, so recurring
    # notice checks do not repeatedly download the national CSV.
    records = {}
    for row in french_rows(url, size):
        ref = row["Référence"]
        if (not REFERENCE.fullmatch(ref) or row["Organisme de rattachement"].strip() != MINISTRY
                or row["Statut du poste"].strip() != "Vacant" or row["Localisation du poste"].strip()):
            continue
        title = row["Intitulé du poste"].strip()
        if title and row["Date de première publication"] and row["Lieu d'affectation"].strip():
            first = datetime.strptime(row["Date de première publication"], "%d/%m/%Y").date()
            records[ref] = (title, first, row["Lieu d'affectation"])
    return records


def confirmed_notice(session, ref, title, workplace, now):
    url = f"{PORTAL}/offre-emploi/{ref}/"
    with session.get(url, timeout=(10, 25), allow_redirects=False) as response:
        if response.status_code in (404, 410):
            return None
        if response.is_redirect and urljoin(url, response.headers.get("Location", "")) == PORTAL + "/offre-depubliee/":
            return None
        if response.status_code == 429:
            raise PublisherRateLimit("choisirleservicepublic.gouv.fr", response.headers.get("Retry-After"))
        if response.status_code != 200:
            raise ValueError(f"French public-service notice returned HTTP {response.status_code}")
        page = BeautifulSoup(response.content, "html.parser")
    number = page.select_one("main p.number")
    if not number or number.get_text(" ", strip=True).split()[-1:] != [ref]:
        raise ValueError("Unexpected French public-service notice reference")
    for script in page.select('script[type="application/ld+json"]'):
        posting = json.loads(script.get_text())
        if isinstance(posting, dict) and posting.get("@type") == "JobPosting":
            break
    else:
        raise ValueError("Missing French public-service vacancy data")
    apply_url = f"https://emplois.diplomatie.gouv.fr/nos-offres/{ref[4:]}"
    if (posting.get("hiringOrganization") != MINISTRY or posting.get("title", "").strip() != title
            or not page.select_one(f'main a[href="{apply_url}"]')):
        return None
    label = (posting["jobLocation"]["address"].get("addressCountry") or "").strip().casefold()
    code = FRENCH_NAMES.get(label)
    if not code or code == "FR":
        return None
    # A mainland country label cannot establish a job in a separately listed territory.
    if code == "CN" and re.search(r"hong[ -]?kong|ma[ck]ao|macau", workplace, re.I):
        return None
    closes = None
    for paragraph in page.select("main p"):
        closes = DEADLINE.fullmatch(paragraph.get_text(" ", strip=True))
        if closes:
            break
    if not closes:
        return None
    day = datetime.strptime(closes[1], "%d/%m/%Y").date()
    zones = get_global("territory_zones").get(code, [])
    cutoff = min(datetime.combine(day, day_time.min, zone).timestamp()
                 for zone in [PARIS, *(ZoneInfo(name) for name in zones)])
    if cutoff <= now.timestamp():
        return None
    return {"id": ref, "title": title, "company": MINISTRY, "country": COUNTRIES[code].name,
            "region": "", "expires_at": int(cutoff), "apply_url": url}


def fetch_diplomatic_jobs():
    url, size, edition = french_resource()
    candidates = diplomatic_candidates(url, size)
    now = datetime.now(timezone.utc)
    day = now.astimezone(PARIS).date()
    active = set()
    if has_app_context():
        with db.engine.connect() as connection:
            active = set(connection.scalars(db.select(JobOrigin.external_id).where(
                JobOrigin.source == SOURCE, JobOrigin.active.is_(True))))
    with requests.Session() as session:
        session.headers["User-Agent"] = AGENT
        for ref, (title, first, workplace) in candidates.items():
            if first > day or (first < day - timedelta(days=60) and ref not in active):
                continue
            time.sleep(0.35)
            job = confirmed_notice(session, ref, title, workplace, now)
            if job:
                yield dict(job, source_date=edition.isoformat())
