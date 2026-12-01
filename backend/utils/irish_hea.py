"""The Irish Higher Education Authority's own public recruitment notices."""
import re
import time
from datetime import datetime
from hashlib import sha256
from io import BytesIO
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from utils.feed_common import fetch_response, public_url

VACANCIES = "https://hea.ie/vacancies/"
ZONE = ZoneInfo("Europe/Dublin")
MAX_BOOKLET = 8 * 1024 * 1024


def booklet_workplace(url):
    with fetch_response(url, stream=True) as response:
        content = BytesIO()
        for chunk in response.iter_content(64 * 1024):
            content.write(chunk)
            if content.tell() > MAX_BOOKLET:
                raise ValueError("HEA candidate booklet is too large")
    content.seek(0)
    try:
        reader = PdfReader(content)
        if not reader.pages:
            raise ValueError("HEA candidate booklet has no pages")
        cover = reader.pages[0].extract_text() or ""
    except PdfReadError as error:
        raise ValueError("Incomplete HEA candidate booklet") from error
    # Use only the marked workplace on the cover. An HR contact's address does not qualify.
    match = re.search(r"(?im)^\s*(?:work )?location\s*:[ \t]*([^\r\n]+)", cover)
    if match:
        city = re.search(r"\b(Dublin|Cork|Galway|Limerick|Waterford)\b", match[1], re.I)
        if city:
            return city[1].title()
    return None


def fetch_irish_hea():
    with fetch_response(VACANCIES) as response:
        soup = BeautifulSoup(response.content, "html.parser")
    section = soup.select_one("section#content")
    if not section or not soup.title or soup.title.get_text(strip=True) != "Vacancies | Higher Education Authority":
        raise ValueError("Unrecognized HEA vacancy page")
    cards = section.select("article.article")
    if not cards and not re.search(r"no (?:current |open )?vacancies", section.get_text(" ", strip=True), re.I):
        raise ValueError("HEA vacancy inventory is unavailable")
    now = time.time()
    for card in cards:
        heading = card.select_one("header h2")
        link = card.select_one("p.cta a[href]")
        url = public_url(link["href"], {"hea.ie", "www.hea.ie"}) if link else None
        if not heading or not url or not urlsplit(url).path.lower().endswith(".pdf"):
            continue
        text = card.select_one(".content")
        deadline = re.search(r"closing date\s*:\s*(\d{1,2})(?:[.:](\d{2}))?\s*([ap]m)\s*,?\s*(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]+)\s+(\d{4})",
                             text.get_text(" ", strip=True) if text else "", re.I)
        if not deadline:
            continue
        hour, minute, period, day, month, year = deadline.groups()
        closes = datetime.strptime(f"{hour}:{minute or '00'}{period} {day} {month} {year}",
                                   "%I:%M%p %d %B %Y").replace(tzinfo=ZONE)
        if closes.timestamp() <= now:
            continue
        region = booklet_workplace(url)
        if region:
            yield {"id": sha256(url.encode()).hexdigest(), "title": heading.get_text(" ", strip=True),
                   "company": "Higher Education Authority", "country": "Ireland", "region": region,
                   "apply_url": url, "expires_at": int(closes.timestamp())}
