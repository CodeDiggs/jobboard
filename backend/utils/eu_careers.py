"""Short vacancy records published by EU Careers for reviewed EU employers."""
import re
import time
from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from utils.countries import find_country
from utils.feed_common import fetch_response

SITE = "https://eu-careers.europa.eu"
INDEX = SITE + "/jobs_en"
EMPLOYERS = {
    "European Commission",
    "Council of the European Union",
    "European External Action Service (EEAS)",
    "European Labour Authority (ELA)",
    "European Union Agency for Asylum (EUAA)",
    "European Union Agency for the Operational Management of Large-Scale IT Systems (eu-LISA)",
}


def parse_card(card, now):
    link = card.select_one("a.eujmp-vacancy-result__title[href]")
    employer = card.select_one(".eujmp-vacancy-result__top-meta li")
    time_tag = card.select_one(".eujmp-vacancy-result__top-meta time[datetime]")
    if not link or not employer or not time_tag or not re.fullmatch(r"/jobs/[\w-]+_en", link["href"]):
        raise ValueError("Unrecognized EU Careers vacancy card")
    path = link["href"]
    company = employer.get_text(" ", strip=True)
    closes = datetime.fromisoformat(time_tag["datetime"])
    if closes.tzinfo is None:
        raise ValueError("EU Careers deadline has no time zone")
    if company not in EMPLOYERS or closes.timestamp() <= now:
        return path, None
    places = []
    for icon in card.select(".eujmp-vacancy-result__location-icon"):
        city, _, name = icon.parent.get_text(" ", strip=True).rpartition(",")
        country = find_country(name.strip())
        if country and city.strip():
            places.append((country.name, city.strip()))
    if not places:
        return path, None
    return path, {"id": path, "title": link.get_text(" ", strip=True), "company": company,
                  "country": places[0][0], "region": places[0][1], "locations": places[1:],
                  "expires_at": int(closes.timestamp()), "apply_url": SITE + path}


def fetch_eu_careers():
    page = last = 0
    seen = set()
    now = time.time()
    while True:
        url = INDEX if not page else f"{INDEX}?page={page}"
        with fetch_response(url) as response:
            soup = BeautifulSoup(response.content, "html.parser")
        cards = soup.select(".eujmp-vacancy-result")
        summary = soup.find(string=re.compile(r"^Showing results [\d,]+ to [\d,]+$"))
        if not cards or not summary:
            raise ValueError("EU Careers did not return a recognizable results page")
        for card in cards:
            path, job = parse_card(card, now)
            if path in seen:
                raise ValueError("Repeated EU Careers vacancy across pages")
            seen.add(path)
            if job:
                yield job
        if len(seen) != int(summary.rsplit(" ", 1)[-1].replace(",", "")):
            raise ValueError("Incomplete EU Careers results page")
        for anchor in soup.select("nav.ecl-pagination a[href]"):
            match = re.fullmatch(r"\?page=(\d+)", anchor["href"])
            if match:
                last = max(last, int(match[1]))
        next_link = soup.select_one('nav.ecl-pagination a[aria-label="Go to next page"]')
        if not next_link:
            if page != last:
                raise ValueError("EU Careers pagination ended early")
            return
        page += 1
        if urljoin(url, next_link["href"]) != f"{INDEX}?page={page}":
            raise ValueError("Unexpected EU Careers pagination link")
