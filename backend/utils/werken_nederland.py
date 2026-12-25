"""Vacancy facts from the Dutch government's published recruitment sitemap."""
import json
import logging
import math
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, datetime, time as midnight
from itertools import islice
from pathlib import Path
from threading import local
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup, SoupStrainer
from flask import has_app_context

from extensions import db
from utils.countries import COUNTRIES
from utils.feed_common import AGENT, PublisherHTTPError, fetch_response
from utils.notice_documents import page, plain

SITE = "https://www.werkenvoornederland.nl"
SITEMAP = SITE + "/sitemap-vacatures.xml"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ZONE = ZoneInfo("Europe/Amsterdam")
INTERNSHIP_TERMS = "https://www.sso3w.nl/onze-diensten/stages"
EMBASSIES = {"MZ": "Maputo", "UG": "Kampala"}
HTTP = local()
LOGGER = logging.getLogger(__name__)
NOTICE = re.compile(re.escape(SITE) + r"/vacatures/[^/?#]+$")
CURACAO = r"cura[cç]ao"
ISLAND_NOTICE = re.compile(r"(?:^|-)" + CURACAO + r"(?:-|$)", re.I)
ISLAND_BASE = re.compile(
    r"(?:^|[.!?]\s+)(?:je werkt vanuit (?:onze |de )?(?:locatie|vestiging|kantoor) op "
    r"|(?:je |jouw |de )?standplaats\s*(?:is\s+|:\s*)|je werkt (?:op locatie )?op )"
    + CURACAO + r"\b", re.I)
SINT_MAARTEN_NOTICE = re.compile(r"(?:^|-)(?:sint-maarten|philipsburg)(?:-|$)", re.I)
# The island ministry's published reference has no geographic label in its URL.
SINT_MAARTEN_SEED = SITE + "/vacatures/senior-policy-officer-engels-BZK-2026-6884"
ISLAND_TOWNS = {"sint maarten", "philipsburg"}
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


def has_sint_maarten_base(html, towns):
    if not any(town.casefold() in ISLAND_TOWNS for town in towns):
        return False
    body = BeautifulSoup(html, "html.parser")
    duties = body.select_one("#dit_ga_je_doen_anchor")
    if not duties:
        raise ValueError("Missing Sint Maarten job description")
    text = " ".join(duties.stripped_strings)
    explicit_base = re.search(r"\b(?:work(?:ing)? (?:on|in)|based (?:on|in)|standplaats(?: is)?|werkt op|"
                              r"(?:je|jij) werkt in een (?:klein )?team op) "
                              r"(?:the (?:small )?island of |het eiland )?(?:Sint Maarten|Philipsburg)\b", text, re.I)
    island_ministry = re.search(r"Ministry of VROMI\b", text, re.I) and re.search(
        r"on the (?:small )?island of Sint Maarten\b", text, re.I)
    return bool(explicit_base or island_ministry)


def real_estate_form(html, notice):
    button = BeautifulSoup(html, "html.parser").select_one('button[data-govan-action="apply-external"]:not([disabled])')
    action = re.fullmatch(r"applyExternClick\('(https://bzk\.career\.emply\.com/apply/([a-z0-9-]+)/[a-z0-9-]+/nl)'\)",
                          button.get("onclick", "").strip()) if button else None
    if action and urlsplit(notice).path.startswith("/vacatures/" + action[2] + "-"):
        return action[1]
    return None


def embassy_internship(html, data, url, market, towns):
    city = EMBASSIES[market]
    if (towns != [city] or data.get("employmentType") != "INTERN"
            or (data["hiringOrganization"].get("name") or "").strip() != "Ministerie van Buitenlandse Zaken"):
        return None
    ref = re.search(r"-(BZ-\d{4}-\d+)$", url)
    title = data["title"].strip().casefold()
    if not ref or not re.fullmatch(r"stage bij de nederlandse ambassade (?:te|in) " + city.casefold(), title):
        return None
    body = BeautifulSoup(html, "html.parser")
    duties = plain(body.select_one("#dit_ga_je_doen_anchor")).casefold()
    office = plain(body.select_one("#hier_kom_je_te_werken_anchor")).casefold()
    if not duties or not office:
        raise ValueError("Missing Dutch embassy workplace evidence")
    if (not re.search(r"nederlandse ambassade (?:te|in) " + city.casefold() + r"\b", duties)
            or not re.search(r"\b" + ("mozambique" if market == "MZ" else "(?:uganda|oeganda)") + r"\b", duties + " " + office)):
        return None
    pay = data.get("baseSalary") or {}
    value = pay.get("value") or {}
    amount = value.get("value")
    if (pay.get("currency") != "EUR" or value.get("unitText") != "MONTH"
            or type(amount) not in (float, int) or amount <= 0 or not math.isfinite(amount)):
        return None
    apply = body.select_one('button[data-govan-action="apply-external"][onclick]')
    if not apply or not body.find("a", href=INTERNSHIP_TERMS):
        return None
    destination = re.fullmatch(
        r"applyExternClick\('(https://minbuza\.career\.emply\.com/apply/([a-z0-9-]+)/[a-zA-Z0-9]+/(?:nl|en))'\)",
        apply["onclick"])
    if not destination or city.casefold() not in destination[2].split("-"):
        return None
    return {"id": ref[1], "country": COUNTRIES[market].name, "region": city, "locations": [],
            "form_url": destination[1], "salary_text": f"EUR {amount:g} per month (internship allowance)",
            "support_facts": ["dutch-nationals"],
            "description": "Paid embassy internship. Applicants must have Dutch nationality and remain "
                           "enrolled at a recognized educational institution throughout the internship. "
                           "See the employer’s notice for the specific course and language requirements."}


def fetch_embassy_internships():
    manifest = inventory()
    postings = []
    identifiers = set()
    now = datetime.now(ZONE)
    for url in manifest:
        slug = unquote(url.rsplit("/", 1)[-1]).casefold().split("-")
        for market, city in EMBASSIES.items():
            if city.casefold() not in slug:
                continue
            verified, job = download(url, market=market)
            if not verified:
                raise ValueError(f"Incomplete {city} embassy vacancy check")
            if not job or job.pop("opens") > now.date().isoformat() or now.timestamp() >= job["expires_at"]:
                continue
            try:
                form = page(job.pop("form_url"))
            except PublisherHTTPError as error:
                if error.status in (404, 410):
                    continue
                raise
            expected = f'Solliciteren voor "{job["title"]}"'.casefold()
            if not any(plain(heading).casefold() == expected for heading in form.select("h1")):
                continue
            if job["id"] in identifiers:
                raise ValueError("Repeated Dutch embassy internship reference")
            identifiers.add(job["id"])
            postings.append(job)
    if postings:
        conditions = plain(page(INTERNSHIP_TERMS)).casefold()
        if ("géén nederlandse nationaliteit" not in conditions
                or "niet bij een nederlandse vertegenwoordiging in het buitenland" not in conditions
                or "gedurende de gehele stageperiode ingeschreven" not in conditions):
            raise ValueError("Dutch Foreign Ministry internship eligibility needs review")
    return postings


def listing(html, url, *, market="NL"):
    if re.search(r"alle rechten voorbehouden|all rights reserved|(?:deze vacature|deze tekst) mag niet worden overgenomen", html, re.I):
        return None
    head = BeautifulSoup(html, "html.parser", parse_only=SoupStrainer(["script", "link"]))
    canonical = head.select_one('link[rel="canonical"][href]')
    if not canonical or canonical["href"] != url:
        if market != "NL":
            raise ValueError("Missing canonical Dutch government vacancy")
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
        address_countries = {"NL", market}
        for place in places if isinstance(places, list) else [places]:
            address = place.get("address") or {}
            city = (address.get("addressLocality") or "").strip()
            if address.get("addressCountry") in address_countries and city and city not in towns:
                towns.append(city)
        if not towns or "TELECOMMUTE" in (data.get("jobLocationType") or []):
            return None
        country = "Netherlands"
        fields = {}
        if market in EMBASSIES:
            if isinstance(places, list) and len(places) != 1:
                return None
            fields = embassy_internship(html, data, url, market, towns)
            if not fields:
                return None
        elif market != "NL":
            verifies_base = {"CW": has_curacao_base, "SX": has_sint_maarten_base}[market]
            if not verifies_base(html, towns):
                return None
            if market == "SX" and company.split(" (")[0] == "Rijksvastgoedbedrijf":
                form_url = real_estate_form(html, url)
                if not form_url:
                    return None
                fields["form_url"] = form_url
            country = COUNTRIES[market].name
            towns = ["Philipsburg" if market == "SX" and "philipsburg" in {t.casefold() for t in towns} else ""]
        return {"id": ref, "title": title, "company": company, "country": country, "region": towns[0],
                "locations": [(country, town) for town in towns[1:]], "apply_url": url,
                "opens": opens.isoformat(), "expires_at": int(closes.timestamp()), **fields}
    if market != "NL":
        raise ValueError("Missing job posting on Dutch government vacancy")
    return None


def download(url, *, market="NL"):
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
            return True, listing(response.content.decode("utf-8-sig"), url, market=market)
    except (requests.RequestException, UnicodeError, json.JSONDecodeError):
        # Retry just this notice on the next inventory pass. Never cache an error as a withdrawal.
        return False, None


def national_cache_path():
    if has_app_context() and db.engine.dialect.name == "sqlite" and db.engine.url.database not in (None, ":memory:"):
        return Path(db.engine.url.database).with_suffix(".werken-nl.sqlite")
    return None


def island_candidates(market, manifest):
    pattern = SINT_MAARTEN_NOTICE if market == "SX" else ISLAND_NOTICE
    urls = {url for url in manifest if pattern.search(unquote(url.rsplit("/", 1)[-1]))}
    if market == "SX":
        if SINT_MAARTEN_SEED in manifest:
            urls.add(SINT_MAARTEN_SEED)
        # The national collector already visits each dated notice. Recheck the original
        # island duties when that inventory identifies another island workplace.
        path = national_cache_path()
        if path and path.is_file():
            with closing(sqlite3.connect(path, timeout=15)) as cache:
                if cache.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='notices'").fetchone():
                    for url, record in cache.execute("SELECT url, record FROM notices"):
                        if url in manifest and (job := json.loads(record)):
                            towns = [job["region"], *(place for _, place in job.get("locations", []))]
                            if any(town.casefold() in ISLAND_TOWNS for town in towns):
                                urls.add(url)
    return sorted(urls)


def fetch_island(market):
    now = datetime.now(ZONE)
    seen = set()
    for url in island_candidates(market, inventory()):
        verified, job = download(url, market=market)
        if not verified:
            raise ValueError(f"Incomplete {COUNTRIES[market].name} vacancy check")
        if job and job.pop("opens") <= now.date().isoformat() and now.timestamp() < job["expires_at"]:
            form_url = job.pop("form_url", None)
            if form_url:
                try:
                    form = page(form_url)
                except PublisherHTTPError as error:
                    if error.status in (301, 302, 303, 307, 308, 404, 410):
                        continue
                    raise
                if plain(form.select_one(".csa_jobapply h1")) != f'Solliciteren voor "{job["title"]}"':
                    continue
            if job["id"] in seen:
                raise ValueError(f"Repeated {market} vacancy identifier")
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
    filename = national_cache_path() or ":memory:"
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
