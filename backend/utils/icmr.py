"""Dated recruitment notices issued by India's medical research council and its institutes."""
import hashlib
import re
from datetime import datetime, time
from urllib.parse import parse_qs, urljoin, urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from utils.feed_common import fetch_response, public_url

BOARD = "https://www.icmr.gov.in/employment-opportunities"
ZONE = ZoneInfo("Asia/Kolkata")
HEADERS = ["Serial Number", "Title", "Institute Name", "Status", "Category", "Last/Interview Date", "Document"]
NON_VACANCIES = re.compile(r"\b(?:shortlisted|shortlisting|results?|merit list|selected candidates|"
                           r"expression of interest|interview schedule|cancelled|cancellation|shall be live shortly)\b", re.I)
CITIES = ("New Delhi", "Kolkata", "Bhubaneswar", "Chennai", "Mumbai", "Hyderabad", "Bengaluru", "Pune", "Keylong")


def _deadline(value, title):
    normalized = value.replace(".", "").replace("Sept ", "Sep ")
    for pattern in ("%b %d, %Y", "%B %d, %Y"):
        try:
            day = datetime.strptime(normalized, pattern).date()
            break
        except ValueError:
            continue
    else:
        raise ValueError("Unrecognized ICMR closing date")
    # This column can mean the day of an interview. Without a time, stop at
    # the start of that local day to avoid showing a closed application.
    clock = time.min
    stated_clock = re.search(r"\b(?:till|until|by|up to)\s+(\d{1,2}(?::\d{2})?)\s*([ap])\.?m\b", title, re.I)
    if stated_clock:
        value, period = stated_clock.groups()
        clock = datetime.strptime(value + period.upper() + "M", "%I:%M%p" if ":" in value else "%I%p").time()
    return int(datetime.combine(day, clock, ZONE).timestamp())


def _notice(cells, now):
    _, full_title, institute, status, _, date_value, _ = [c.get_text(" ", strip=True) for c in cells]
    if status.casefold() != "open" or not institute.startswith("ICMR") or not date_value or NON_VACANCIES.search(full_title):
        return None
    deadline = _deadline(date_value, full_title)
    if deadline <= now:
        return None
    # Link to the council's actual recruitment notice, never a candidate list,
    # results document, blank application form or third-party advertisement.
    links = []
    for link in cells[-1].select("a[href]:not([download])"):
        label = link.select_one(".title")
        label = (label or link).get_text(" ", strip=True).casefold()
        if not re.search(r"advertisement|notification|vacancy (notice|circular)", label):
            continue
        url = public_url(urljoin(BOARD, link["href"]), {"www.icmr.gov.in"})
        if url and urlsplit(url).path.lower().startswith("/icmrobject/uploads/recruitment/") and urlsplit(url).path.lower().endswith(".pdf"):
            links.append(("english" not in label, url))
    if not links:
        return None
    url = min(links, key=lambda item: item[0])[1]
    job_id = hashlib.sha256(url.encode()).hexdigest()
    title = re.split(r"\s+Last Date\b", full_title, 1, flags=re.I)[0].strip(" .")
    title = re.sub(r"^.*?\b(?:for the (?:project )?(?:posts?|positions?) of|invited for one post of)\s*", "",
                   title, count=1, flags=re.I)
    if len(title) > 120:
        title = title[:119].rsplit(" ", 1)[0] + "…"
    places = [city for city in CITIES if re.search(r"\b" + city + r"\b", full_title, re.I)]
    # The institute heading can be the advertising headquarters in another city.
    description = full_title
    if "extended" in full_title.casefold():
        description += " The ICMR recruitment register lists the deadline extension alongside the original advertisement."
    return {"id": job_id, "title": title, "description": description, "company": institute,
            "country": "India", "region": places[0] if len(places) == 1 else "",
            "apply_url": url, "expires_at": deadline}


def fetch_icmr():
    url = BOARD + "?status=Open"
    visited = set()
    now = datetime.now(ZONE).timestamp()
    while url:
        if url in visited:
            raise ValueError("Repeated ICMR vacancy page")
        visited.add(url)
        with fetch_response(url) as response:
            soup = BeautifulSoup(response.content, "html.parser")
        table = next((t for t in soup.select("table") if [th.get_text(" ", strip=True) for th in t.select("th")] == HEADERS), None)
        if table is None or table.tbody is None:
            raise ValueError("Unrecognized ICMR vacancy register")
        rows = table.tbody.find_all("tr", recursive=False)
        if not rows:
            raise ValueError("Missing ICMR table contents")
        for row in rows:
            cells = row.find_all("td", recursive=False)
            if len(cells) == 1 and re.fullmatch(r"no (?:records?|data|vacancies)(?: (?:available|found))?\.?",
                                                cells[0].get_text(" ", strip=True), re.I):
                continue
            if len(cells) != len(HEADERS):
                raise ValueError("Incomplete row in the ICMR vacancy register")
            notice = _notice(cells, now)
            if notice:
                yield notice
        next_link = soup.select_one("a[rel~=next], .pagination a[aria-label^=Next i]")
        url = None
        if next_link:
            url = public_url(urljoin(BOARD, next_link.get("href", "")), {"www.icmr.gov.in"})
            target = urlsplit(url or "")
            if target.path != "/employment-opportunities" or parse_qs(target.query).get("status") != ["Open"]:
                raise ValueError("Unexpected ICMR pagination link")
