"""The Isle of Man Public Service's own vacancies, read from its careers site (run on Jobtrain).

The Isle of Man Government publishes its information under the Isle of Man Open Government Licence
(https://hr.gov.im/open-government-licence), which allows commercial reuse with attribution. Only the
fields on the public search cards are kept, one card page at a time, so the import never holds more than
one page of markup in memory.
"""
import re
import time
from datetime import datetime

from bs4 import BeautifulSoup

from utils.feed_common import end_of_day, fetch_response

SITE = "https://www.jobtrain.co.uk/iomgovjobs"
CARDS = f"{SITE}/Home/_JobCard"
DETAIL = re.compile(r"/iomgovjobs/Job/JobDetail\?JobId=(\d{1,9})")
PAGE_SIZE = 12
MAX_PAGES = 60
PAUSE_SECONDS = 2
ZONE = "Europe/Isle_of_Man"
# Internal-only adverts are closed to the public, and talent pools are standing registers rather than
# a particular vacancy, so neither counts as a current public opening.
NOT_PUBLIC = re.compile(r"\binternal(?:\s+applicants)?\s+only\b|\btalent\s+pool\b", re.I)


def _field(card, name):
    node = card.select_one(f"p.jobdetailsitem.{name}")
    if not node:
        return ""
    label = node.find("strong")
    if label:
        label.extract()
    return " ".join(node.get_text(" ", strip=True).split())


def parse_cards(markup):
    """Return (total, rows) for one search-card page. Raise when the page is not a card page."""
    soup = BeautifulSoup(markup, "html.parser")
    total = soup.select_one("input#totalMatchRecords")
    if not total or not str(total.get("value", "")).isdecimal():
        raise ValueError("Unrecognized Isle of Man vacancy page")
    rows = []
    for card in soup.select("div.job-card"):
        link = card.select_one('a[href*="/Job/JobDetail?JobId="]')
        match = DETAIL.fullmatch(link["href"]) if link else None
        if not match:
            raise ValueError("Invalid Isle of Man vacancy reference")
        rows.append({"id": match[1], "title": " ".join(link.get_text(" ", strip=True).split()),
                     "closing": _field(card, "closingdate"), "salary": _field(card, "salary"),
                     "department": _field(card, "department")})
    return int(total["value"]), rows


def fetch_isle_of_man(fetch=fetch_response, pause=time.sleep):
    now = time.time()
    seen, total, page = set(), None, 0
    while total is None or page * PAGE_SIZE < total:
        if page >= MAX_PAGES:
            raise ValueError("Isle of Man vacancy list is longer than expected")
        if page:
            pause(PAUSE_SECONDS)
        with fetch(f"{CARDS}?Skip={page * PAGE_SIZE}") as response:
            count, rows = parse_cards(response.content)
        if total is None:
            total = count
        elif count != total:
            raise ValueError("Isle of Man vacancy list changed during the import")
        if not rows and page * PAGE_SIZE < total:
            raise ValueError("Incomplete Isle of Man vacancy list")
        page += 1
        for row in rows:
            if row["id"] in seen:
                continue
            seen.add(row["id"])
            if not row["title"] or NOT_PUBLIC.search(row["title"]):
                continue
            try:
                closes = datetime.strptime(row["closing"], "%d/%m/%Y").date()
            except ValueError:
                continue
            expires = end_of_day(closes, ZONE)
            if expires <= now:
                continue
            yield {"id": row["id"], "title": row["title"], "company": row["department"] or "Isle of Man Government",
                   # The card's location is a workplace (a hospital or depot), not a town, so it is left out.
                   "country": "Isle of Man", "region": "", "salary_text": row["salary"] or None,
                   "apply_url": f"{SITE}/Job/JobDetail?JobId={row['id']}", "expires_at": expires}
