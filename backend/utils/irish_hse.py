"""The Health Service Executive's own vacancies, from its public job search at about.hse.ie.

The HSE is the employer. Ireland's open-data and public-sector reuse regulations (S.I. No. 376 of 2021)
make documents that public bodies publish reusable for commercial and non-commercial purposes, and the
HSE's re-use statement required credit to the HSE. Only adverts that the HSE itself places ("Advertisement
source: HSE", "This job is in the HSE") and that are open to all applicants are kept. Pages are read one
at a time with a pause. Any failure stops the import, so the last complete snapshot stays in place.
"""
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from utils.feed_common import PublisherHTTPError, fetch_response

SITE = "https://about.hse.ie"
SEARCH = f"{SITE}/jobs/job-search/"
DETAIL = re.compile(r"/jobs/job-search/[^/?#\s]+/")
ZONE = ZoneInfo("Europe/Dublin")
PAGE_PAUSE_SECONDS = 2
DETAIL_PAUSE_SECONDS = 1
MAX_PAGES = 80
SUMMARY = re.compile(r"Showing (\d+) to (\d+) of (\d+) results")


def _page(markup):
    soup = BeautifulSoup(markup, "html.parser")
    heading = soup.select_one('[data-testid="hse-listing__title"]')
    match = SUMMARY.fullmatch(heading.get_text(" ", strip=True)) if heading else None
    if not match:
        raise ValueError("Unrecognized HSE job search page")
    paths = []
    for link in soup.select('li[data-testid="hse-listing__item"] a[data-testid="hse-listing__link"][href]'):
        if not DETAIL.fullmatch(link["href"]):
            raise ValueError("Invalid HSE job link")
        paths.append(link["href"])
    start, end, total = (int(n) for n in match.groups())
    return start, end, total, paths


def _fields(markup):
    soup = BeautifulSoup(markup, "html.parser")
    title = soup.select_one('h1[data-testid="hse-page-title"]')
    fields = {}
    for heading in soup.select("main h2.hse-heading-m"):
        value = heading.find_next_sibling()
        if value is not None and value.name == "p":
            fields[heading.get_text(" ", strip=True)] = " ".join(value.get_text(" ", strip=True).split())
        elif value is not None and value.name == "ul":
            items = [" ".join(li.get_text(" ", strip=True).split()) for li in value.find_all("li")]
            fields[heading.get_text(" ", strip=True)] = items[0] if len(items) == 1 else ""
    return (" ".join(title.get_text(" ", strip=True).split()) if title else ""), fields


def parse_detail(markup, now):
    """Return a listing for an HSE-placed, open, current advert, or None."""
    title, fields = _fields(markup)
    if (not title or fields.get("Advertisement source") != "HSE"
            or fields.get("Important Information") != "This job is in the HSE."
            or fields.get("Advertisement Type") != "Open to all"):
        return None
    try:
        closes = datetime.strptime(" ".join(fields.get("Closing date", "").split()), "%d/%m/%Y %H:%M:%S")
    except ValueError:
        return None
    expires = int(closes.replace(tzinfo=ZONE).timestamp())
    if expires <= now:
        return None
    return {"title": title, "company": "Health Service Executive", "country": "Ireland",
            "region": fields.get("County", ""), "expires_at": expires}


def fetch_irish_hse(fetch=fetch_response, pause=None):
    pause = pause or time.sleep
    now = time.time()
    seen, total, page, previous_end = set(), None, 1, 0
    while total is None or previous_end < total:
        if page > MAX_PAGES:
            raise ValueError("HSE job search is longer than expected")
        if page > 1:
            pause(PAGE_PAUSE_SECONDS)
        with fetch(f"{SEARCH}?page={page}") as response:
            start, end, count, paths = _page(response.content)
        if total is None:
            total = count
        elif count != total:
            raise ValueError("HSE job search changed during the import")
        if count and (start != previous_end + 1 or end - start + 1 != len(paths)):
            raise ValueError("Incomplete HSE job search page")
        previous_end = end if count else 0
        page += 1
        for path in paths:
            if path in seen:
                continue
            seen.add(path)
            pause(DETAIL_PAUSE_SECONDS)
            try:
                with fetch(SITE + path) as response:
                    row = parse_detail(response.content, now)
            except PublisherHTTPError as error:
                # An advert withdrawn between the list and its page is simply gone.
                if error.status in (404, 410):
                    continue
                raise
            if row:
                yield {"id": path.strip("/").rsplit("/", 1)[-1], **row, "apply_url": SITE + path}
