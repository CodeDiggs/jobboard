"""Vacancy notices published by the Dutch government's Caribbean Netherlands service."""
import re
import time
from datetime import date, datetime
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from utils.countries import COUNTRIES
from utils.feed_common import end_of_day, fetch_response
from utils.source_policy import CATALOG

INDEX = CATALOG["rcnbq"]["site"]
NOTICE_URL = re.compile(re.escape(INDEX) + r"/[a-z0-9-]+")
ISLANDS = ("Bonaire", "Sint Eustatius", "Saba")
MONTHS = {month: n for n, month in enumerate(
    "januari februari maart april mei juni juli augustus september oktober november december".split(), 1)}
ZONE = "America/Kralendijk"


def page(url):
    with fetch_response(url) as response:
        return BeautifulSoup(response.content, "html.parser", from_encoding="utf-8")


def closing_time(label):
    # The last field in a notice's summary can end with a full stop.
    label = label.strip().removesuffix(".").strip()
    match = re.fullmatch(r"(\d{1,2}) (\w+) (\d{4})(?:\s+(?:om )?(\d{1,2})[:.](\d{2})(?: uur)?)?", label, re.I)
    if not match or match[2].lower() not in MONTHS:
        raise ValueError("Unrecognized RCN closing date")
    day = date(int(match[3]), MONTHS[match[2].lower()], int(match[1]))
    if match[4] is None:
        return end_of_day(day, ZONE)
    return int(datetime(day.year, day.month, day.day, int(match[4]), int(match[5]), tzinfo=ZoneInfo(ZONE)).timestamp())


def vacancy(url, now):
    soup = page(url)
    title = soup.select_one("h1")
    main = soup.select_one("main")
    if not main or not title or not title.get_text(strip=True):
        raise ValueError("Incomplete RCN vacancy page")
    rights = soup.find("meta", attrs={"name": "DCTERMS.rights"})
    body = " ".join(main.stripped_strings)
    if not rights or rights.get("content", "").strip() != "CC0 1.0 Universal" or re.search(r"©|auteursrecht|copyright", body, re.I):
        return None
    summary = main.select_one("aside")
    fields = [field.strip() for field in summary.get_text(" ", strip=True).split("|")] if summary else []
    labels = {}
    for field in fields:
        name, _, value = field.partition(":")
        labels[name.strip().casefold()] = " ".join(value.split())
    reference = labels.get("vacaturenummer", "")
    deadline = labels.get("sluitingsdatum")
    if not re.fullmatch(r"[\w-]+", reference) or not deadline:
        raise ValueError("Missing RCN reference or deadline")
    expires = closing_time(deadline)
    if expires <= now:
        return None

    # A course location or an island in the agency's name does not establish the duty station.
    islands = [island for island in ISLANDS if island.casefold() in labels]
    if not islands and not re.search(r"geplaatst op een van de eilanden van Caribisch Nederland\b", body, re.I):
        return None
    country = COUNTRIES["BQ"].name
    row = {"id": reference, "title": title.get_text(" ", strip=True), "country": country,
           "region": islands[0] if islands else "", "locations": [(country, island) for island in islands[1:]],
           "apply_url": url, "expires_at": expires}
    for item in main.select("li"):
        requirement = item.get_text(" ", strip=True).rstrip(".;")
        if requirement.casefold() in ("het nederlanderschap", "nederlandse nationaliteit"):
            row["description"] = requirement + "."
            break
    return row


def fetch_rcn():
    soup = page(INDEX)
    main = soup.select_one("main")
    if not main or not soup.h1 or soup.h1.get_text(strip=True) != "Vacatures":
        raise ValueError("Unexpected RCN vacancy index")
    links = (urljoin(INDEX, a["href"]) for a in main.select("a[href]"))
    urls = dict.fromkeys(url for url in links if NOTICE_URL.fullmatch(url))
    if not urls and not re.search(r"\bgeen (?:openstaande )?vacatures\b", main.get_text(" ", strip=True), re.I):
        raise ValueError("RCN vacancy index contained no recognizable notices or withdrawal notice")
    now = time.time()
    return [row for url in urls if (row := vacancy(url, now)) is not None]
