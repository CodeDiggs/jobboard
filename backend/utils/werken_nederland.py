"""Vacancy facts from the Dutch government's published recruitment sitemap."""
import json
import logging
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, datetime, time as midnight
from itertools import islice
from pathlib import Path
from threading import local
from urllib.parse import unquote
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup, SoupStrainer
from flask import has_app_context

from extensions import db
from utils.feed_common import AGENT, fetch_response

SITE = "https://www.werkenvoornederland.nl"
SITEMAP = SITE + "/sitemap-vacatures.xml"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ZONE = ZoneInfo("Europe/Amsterdam")
HTTP = local()
LOGGER = logging.getLogger(__name__)
NOTICE = re.compile(re.escape(SITE) + r"/vacatures/[^/?#]+$")
CURACAO = r"cura[cç]ao"
ISLAND_NOTICE = re.compile(r"(?:^|-)" + CURACAO + r"(?:-|$)", re.I)
ISLAND_BASE = re.compile(
    r"(?:^|[.!?]\s+)(?:je werkt vanuit (?:onze |de )?(?:locatie|vestiging|kantoor) op "
    r"|(?:je |jouw |de )?standplaats\s*(?:is\s+|:\s*)|je werkt (?:op locatie )?op )"
    + CURACAO + r"\b", re.I)
REGISTER = Path(__file__).resolve().parents[1] / "data/dutch-localities.txt"
LOCALITIES = {name.casefold(): name for name in REGISTER.read_text(encoding="utf-8").splitlines()
              if name and not name.startswith("#")}
# Use the familiar names consistently in the board's region filter.
LOCALITIES.update({"den haag": "Den Haag", "'s-gravenhage": "Den Haag",
                   "den bosch": "Den Bosch", "'s-hertogenbosch": "Den Bosch"})
# These names also identify Caribbean workplaces in the Dutch public service.
for ambiguous in ("sint maarten", "willemstad"):
    LOCALITIES.pop(ambiguous, None)
SEPARATOR = re.compile(r"\s*[,/|;&]\s*|\s+(?:of|en)\s+", re.I)
OFFICE_NOTE = re.compile(r"\s+\((?:ut|ilt|pbl|kim|ndw|rijnstraat(?: \d+)?|turfmarkt \d+|"
                         r"papendorpseweg|zuiderzeelaan [\d-]+|leeghwaterlaan \d+ paleis van justitie)\)$", re.I)


def workplace_towns(label):
    label = " ".join(label.replace("’", "'").split()).casefold()
    if label in LOCALITIES:
        return [LOCALITIES[label]]
    towns = []
    for part in SEPARATOR.split(label):
        # The portal also publishes street addresses followed by "te" and the town.
        town = re.sub(r"^.+\s+\d+[a-z]?\s+te\s+", "", OFFICE_NOTE.sub("", part))
        if town in LOCALITIES:
            towns.append(LOCALITIES[town])
    return towns


def inventory():
    with fetch_response(SITEMAP) as response:
        try:
            root = ElementTree.fromstring(response.content)
        except ElementTree.ParseError as exc:
            raise ValueError("Incomplete Dutch vacancy sitemap") from exc
    if root.tag != NS + "urlset":
        raise ValueError("Unexpected Dutch vacancy sitemap")
    entries = {}
    for node in root.findall(NS + "url"):
        url, stamp = node.findtext(NS + "loc") or "", node.findtext(NS + "lastmod")
        if not NOTICE.fullmatch(url) or not stamp or url in entries:
            raise ValueError("Invalid or repeated Dutch vacancy URL")
        entries[url] = stamp
    if not entries:
        raise ValueError("Empty Dutch vacancy sitemap")
    return entries


def has_curacao_base(html, towns):
    if not any(re.fullmatch(CURACAO, town, re.I) for town in towns):
        return False
    body = BeautifulSoup(html, "html.parser")
    sections = body.select("#bijzonderheden_anchor, #dit_ga_je_doen_anchor, #hier_kom_je_te_werken_anchor")
    if not sections:
        raise ValueError("Missing employer text on Curaçao vacancy")
    return any(ISLAND_BASE.search(" ".join(part.stripped_strings))
               for section in sections for part in section.select("p, li"))


def listing(html, url, *, curacao=False):
    if re.search(r"alle rechten voorbehouden|all rights reserved|(?:deze vacature|deze tekst) mag niet worden overgenomen", html, re.I):
        return None
    head = BeautifulSoup(html, "html.parser", parse_only=SoupStrainer(["script", "link"]))
    canonical = head.select_one('link[rel="canonical"][href]')
    if not canonical or canonical["href"] != url:
        if curacao:
            raise ValueError("Missing canonical Curaçao vacancy")
        return None
    for script in head.select('script[type="application/ld+json"]'):
        data = json.loads(script.get_text(), strict=False)
        if not isinstance(data, dict) or data.get("@type") != "JobPosting":
            continue
        title = str(data.get("title") or "").strip()
        company = str((data.get("hiringOrganization") or {}).get("name") or "").strip()
        ref = str((data.get("identifier") or {}).get("value") or "").strip()
        if not all((title, company, ref, data.get("validThrough"), data.get("datePosted"))):
            return None
        opens = date.fromisoformat(data["datePosted"][:10])
        # The publisher says "apply before" the specified local calendar day.
        closes = datetime.combine(date.fromisoformat(data["validThrough"][:10]), midnight.min, ZONE)
        places = data.get("jobLocation") or []
        towns = []
        address_countries = ("NL", "CW") if curacao else ("NL",)
        for place in places if isinstance(places, list) else [places]:
            address = place.get("address") or {}
            city = (address.get("addressLocality") or "").strip()
            if address.get("addressCountry") in address_countries and city and city not in towns:
                towns.append(city)
        if not towns or data.get("jobLocationType") == "TELECOMMUTE":
            return None
        country = "Netherlands"
        if curacao:
            if not has_curacao_base(html, towns):
                return None
            country, towns = "Curaçao", [""]  # The publisher identifies the island, without naming a city.
        return {"id": ref, "title": title, "company": company, "country": country, "region": towns[0],
                "locations": [(country, town) for town in towns[1:]], "apply_url": url,
                "opens": opens.isoformat(), "expires_at": int(closes.timestamp())}
    if curacao:
        raise ValueError("Missing job posting on Curaçao vacancy")
    return None


def download(url, *, curacao=False):
    # Four readers, each paused before every request, stay below the published 10 requests/second.
    if not hasattr(HTTP, "session"):
        HTTP.session = requests.Session()
        HTTP.session.headers["User-Agent"] = AGENT
    time.sleep(.65)
    try:
        with HTTP.session.get(url, timeout=(10, 25), allow_redirects=False) as response:
            if response.status_code in (301, 302, 307, 308, 404, 410):
                return True, None
            if response.status_code in (401, 403, 429):
                raise ValueError(f"Dutch site restricted access (HTTP {response.status_code})")
            response.raise_for_status()
            if response.status_code != 200 or "text/html" not in response.headers.get("Content-Type", ""):
                return False, None
            return True, listing(response.content.decode("utf-8-sig"), url, curacao=curacao)
    except (requests.RequestException, UnicodeError, json.JSONDecodeError):
        # Retry just this notice on the next inventory pass. Never cache an error as a withdrawal.
        return False, None


def fetch_curacao():
    now = datetime.now(ZONE)
    seen = set()
    for url in inventory():
        if not ISLAND_NOTICE.search(unquote(url.rsplit("/", 1)[-1])):
            continue
        verified, job = download(url, curacao=True)
        if not verified:
            raise ValueError("Incomplete Curaçao vacancy check")
        if job and job.pop("opens") <= now.date().isoformat() and now.timestamp() < job["expires_at"]:
            if job["id"] in seen:
                raise ValueError("Repeated Curaçao vacancy identifier")
            seen.add(job["id"])
            yield job


def verified_jobs(manifest, stored):
    now = datetime.now(ZONE)
    seen = set()
    for url, stamp in manifest.items():
        if url not in stored or stored[url][0] != stamp:
            continue
        job = json.loads(stored[url][1])
        if not job or job.pop("opens") > now.date().isoformat() or job["expires_at"] <= now.timestamp() or job["id"] in seen:
            continue
        # Check cached records as well. The publisher labels some overseas vacancies as NL.
        labels = [job["region"], *(town for _, town in job.get("locations", []))]
        towns = list(dict.fromkeys(town for label in labels for town in workplace_towns(label)))
        if not towns:
            continue
        job["region"] = towns[0]
        job["locations"] = [("Netherlands", town) for town in towns[1:]]
        seen.add(job["id"])
        yield job


def fetch_werken_nederland(publish_progress=None):
    manifest = inventory()
    filename = ":memory:"
    if has_app_context() and db.engine.dialect.name == "sqlite" and db.engine.url.database not in (None, ":memory:"):
        filename = Path(db.engine.url.database).with_suffix(".werken-nl.sqlite")
    with closing(sqlite3.connect(filename, timeout=15)) as cache:
        cache.execute("CREATE TABLE IF NOT EXISTS notices (url TEXT PRIMARY KEY, stamp TEXT, record TEXT)")
        stored = {url: (stamp, row) for url, stamp, row in cache.execute("SELECT url,stamp,record FROM notices")}
        missing = iter(url for url, stamp in manifest.items() if url not in stored or stored[url][0] != stamp)
        checked = failed = 0
        with ThreadPoolExecutor(max_workers=4) as readers:
            while batch := list(islice(missing, 20)):
                # Keep verified details for unchanged notices, including across interrupted runs.
                batch_failures = 0
                for url, (verified, job) in zip(batch, readers.map(download, batch)):
                    if not verified:
                        batch_failures += 1
                        continue
                    content = json.dumps(job, ensure_ascii=False)
                    with cache:
                        cache.execute("INSERT OR REPLACE INTO notices VALUES (?,?,?)", (url, manifest[url], content))
                    stored[url] = manifest[url], content
                if batch_failures == len(batch) and len(batch) >= 4:
                    raise ValueError("Dutch vacancy detail service is unavailable")
                failed += batch_failures
                checked += len(batch)
                if publish_progress and (checked == 20 or checked % 100 == 0):
                    publish_progress(verified_jobs(manifest, stored))
        with cache:
            cache.executemany("DELETE FROM notices WHERE url=? AND stamp=?",
                              ((url, stored[url][0]) for url in stored.keys() - manifest.keys()))
        if failed:
            LOGGER.warning("Dutch inventory has %d unverified notices to retry next refresh", failed)
        yield from verified_jobs(manifest, stored)
