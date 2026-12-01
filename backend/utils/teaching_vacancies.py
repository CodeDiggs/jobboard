"""Department for Education's live school vacancies in England."""
import json
import logging
import re
import time
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urljoin
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup
from flask import has_app_context

from extensions import db
from utils.feed_common import AGENT

SITE = "https://teaching-vacancies.service.gov.uk"
API = SITE + "/api/v1/jobs"
JOBS = SITE + "/jobs/"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def slug_for(url):
    if not isinstance(url, str) or not url.startswith(JOBS):
        raise ValueError("Unexpected Teaching Vacancies listing URL")
    slug = url[len(JOBS):]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        raise ValueError("Invalid Teaching Vacancies job slug")
    return slug


def inventory(xml):
    root = ElementTree.fromstring(xml)
    if root.tag != NS + "urlset":
        raise ValueError("Invalid Teaching Vacancies sitemap")
    entries = {}
    for node in root.findall(NS + "url"):
        url = node.findtext(NS + "loc") or ""
        if url.startswith(JOBS):
            slug = slug_for(url)
            stamp = node.findtext(NS + "lastmod")
            if not stamp or slug in entries:
                raise ValueError("Missing modification date or repeated Teaching Vacancies URL")
            entries[slug] = stamp
    return entries


def listing(item):
    if item.get("@type") != "JobPosting" or not item.get("title"):
        raise ValueError("Invalid Teaching Vacancies posting")
    slug = slug_for(item["url"])
    closes = datetime.fromisoformat(item["validThrough"])
    if closes.tzinfo is None:
        raise ValueError("Teaching Vacancies closing time has no time zone")
    locations = item["jobLocation"]
    addresses = [place["address"] for place in (locations if isinstance(locations, list) else [locations])]
    regions = list(dict.fromkeys(a.get("addressRegion") or a.get("addressLocality") or ""
                                 for a in addresses if a.get("addressCountry") == "GB"))
    if not regions:
        return None
    return {"id": slug, "title": item["title"], "company": (item.get("hiringOrganization") or {}).get("name"),
            "country": "United Kingdom", "region": regions[0],
            "locations": [("United Kingdom", region) for region in regions[1:]],
            "apply_url": item["url"], "expires_at": int(closes.timestamp())}


def fetch_json(session, url, *, withdrawn_ok=False):
    with session.get(url, timeout=(12, 40), allow_redirects=False) as response:
        if withdrawn_ok and response.status_code in (404, 410):
            return None
        if response.status_code != 200:
            raise ValueError(f"Teaching Vacancies returned HTTP {response.status_code}")
        return response.json()


def collect(session, manifest, cached):
    # The department's sitemap enumerates live, applicable postings individually.
    # Its bulk API orders by publication day, so tied dates can repeat across pages.
    current = {slug: cached[slug] for slug, stamp in manifest.items()
               if slug in cached and cached[slug][0] == stamp}
    missing = manifest.keys() - current.keys()
    if len(missing) > 100 or not manifest:
        page = 1
        while True:
            body = fetch_json(session, f"{API}.json?page={page}")
            pages, count = body["meta"]["totalPages"], body["meta"]["count"]
            if not manifest and count:
                raise ValueError("The vacancy sitemap is empty while the API still lists jobs")
            for job in body["data"]:
                slug = slug_for(job["url"])
                if slug in missing:
                    current[slug] = [manifest[slug], listing(job)]
                    missing.remove(slug)
            if page >= pages or not missing:
                break
            page += 1
    for slug in sorted(missing):
        item = fetch_json(session, f"{API}/{slug}.json", withdrawn_ok=True)
        if item is not None:
            if slug_for(item["url"]) != slug:
                raise ValueError("Teaching Vacancies returned a different vacancy")
            current[slug] = [manifest[slug], listing(item)]
    return current


def sponsored_vacancies(session):
    # The JSON API ignores this search parameter. Join only IDs explicitly
    # returned by the department's checked sponsorship filter to the API rows.
    sponsored = set()
    page = 1
    while True:
        params = {"visa_sponsorship_availability[]": "true", "page": page}
        with session.get(SITE + "/jobs", params=params, timeout=(12, 40), allow_redirects=False) as response:
            if response.status_code != 200:
                raise ValueError(f"Teaching Vacancies sponsorship index returned HTTP {response.status_code}")
            document = BeautifulSoup(response.content, "html.parser")
        checked = document.select_one('input[name="visa_sponsorship_availability[]"][value="true"][checked]')
        heading = document.select_one("main h1")
        count = re.fullmatch(r"Jobs? \(([0-9,]+)\)", heading.get_text(" ", strip=True)) if heading else None
        if not checked or not count:
            raise ValueError("Unrecognized Teaching Vacancies sponsorship filter")
        total = int(count[1].replace(",", ""))
        batch = {slug_for(urljoin(SITE, a["href"])) for a in document.select("main a.view-vacancy-link[href]")}
        if batch & sponsored or (not batch and total):
            raise ValueError("Incomplete Teaching Vacancies sponsorship index")
        sponsored.update(batch)
        if not document.select_one("a[rel~=next]"):
            if len(sponsored) != total:
                raise ValueError("Teaching Vacancies sponsorship count changed during collection")
            return sponsored
        if len(sponsored) >= total:
            raise ValueError("Unexpected Teaching Vacancies sponsorship pagination")
        page += 1


def fetch_teaching_vacancies():
    cache_path = None
    if has_app_context() and db.engine.dialect.name == "sqlite" and db.engine.url.database not in (None, ":memory:"):
        cache_path = Path(db.engine.url.database).with_suffix(".teaching-v1.json")
    cached = {}
    if cache_path and cache_path.is_file():
        try:
            decoded = json.loads(cache_path.read_text(encoding="utf-8"))
            if isinstance(decoded, dict):
                cached = decoded
        except (OSError, ValueError):
            pass
    with requests.Session() as session:
        session.headers["User-Agent"] = AGENT
        with session.get(SITE + "/sitemap.xml", timeout=(12, 50), allow_redirects=False) as response:
            if response.status_code != 200:
                raise ValueError(f"Teaching Vacancies sitemap returned HTTP {response.status_code}")
            try:
                manifest = inventory(response.content)
            except ElementTree.ParseError as error:
                raise ValueError("Incomplete Teaching Vacancies sitemap") from error
        current = collect(session, manifest, cached)
        try:
            sponsored = sponsored_vacancies(session)
        except (ValueError, requests.RequestException) as error:
            logging.getLogger(__name__).warning("Could not update the Teaching Vacancies sponsorship index: %s", error)
        else:
            # Keep the check with the vacancy's modification stamp. A revised
            # vacancy starts without the former disclosure if the index is down.
            checked_at = int(time.time())
            for slug, (stamp, row) in current.items():
                if row and (slug in sponsored or "sponsorship_checked_at" in row):
                    updated = dict(row)
                    if slug in sponsored:
                        updated["sponsorship_checked_at"] = checked_at
                    else:
                        updated.pop("sponsorship_checked_at", None)
                    current[slug] = [stamp, updated]
    if cache_path and current != cached:
        staged = NamedTemporaryFile(dir=cache_path.parent, mode="w", encoding="utf-8", delete=False)
        try:
            with staged:
                json.dump(current, staged, ensure_ascii=False, separators=(",", ":"))
            Path(staged.name).replace(cache_path)
        finally:
            Path(staged.name).unlink(missing_ok=True)
    now = time.time()
    for _, row in current.values():
        if row and row["expires_at"] > now:
            record = dict(row)
            checked = record.pop("sponsorship_checked_at", 0)
            record["support_facts"] = ["sponsored"] if checked > now - 86400 else []
            yield record
