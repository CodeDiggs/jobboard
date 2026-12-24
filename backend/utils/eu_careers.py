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
# The site answered a burst of back-to-back pages with HTTP 429 (Dec 23), so pages are spaced out.
PAGE_PAUSE_SECONDS = 3
EMPLOYERS = {
    "European Commission",
    "Council of the European Union",
    "European External Action Service (EEAS)",
    "European Labour Authority (ELA)",
    "European Union Agency for Asylum (EUAA)",
    "European Union Agency for the Operational Management of Large-Scale IT Systems (eu-LISA)",
}
# Agencies and bodies whose own website terms allow reuse with credit (reviewed December 23, 2026).
# The catalogue names them by full title with the acronym in parentheses.
# EDA, EBA and F4E authorise reproduction with the source acknowledged, ECDC licenses its material
# under CC BY 4.0 and EUSPA allows reproduction credited "© EUSPA". The EDPB authorises reuse for
# commercial and non-commercial purposes with the source acknowledged (reviewed December 24, 2026). Not added: CEPOL (commercial use
# needs permission), ACER (translations need its approval), the European Parliament (non-official-language
# translations need a set disclaimer), EFSA (links must not appear beside advertising), ESMA and EIOPA
# (translations need a set disclaimer), the ECB (modified information must be marked), Eurojust (private
# use only), the ETF and AMLA (commercial use needs permission) and the Translation Centre (no reuse terms shown).
AGENCY_ACRONYMS = {"EMSA", "EUDA", "Eurofound", "ENISA", "CJEU", "EDA", "EBA", "F4E", "ECDC", "EUSPA", "EDPB"}


def reviewed(company):
    acronym = re.search(r"\(([\w-]+)\)$", company)
    return company in EMPLOYERS or bool(acronym and acronym[1] in AGENCY_ACRONYMS)


def parse_card(card, now):
    link = card.select_one("a.eujmp-vacancy-result__title[href]")
    employer = card.select_one(".eujmp-vacancy-result__top-meta li")
    time_tag = card.select_one(".eujmp-vacancy-result__top-meta time[datetime]")
    if not time_tag:
        # Since December 2026 the deadline sits in the lower list, labelled as the application deadline.
        time_tag = next((item.select_one("time[datetime]") for item in card.select(".eujmp-vacancy-result__bottom-meta > li")
                         if item.get_text(" ", strip=True).casefold().startswith("application deadline")
                         and item.select_one("time[datetime]")), None)
    if not link or not employer or not time_tag or not re.fullmatch(r"/jobs/[\w-]+_en", link["href"]):
        raise ValueError("Unrecognized EU Careers vacancy card")
    path = link["href"]
    company = employer.get_text(" ", strip=True)
    closes = datetime.fromisoformat(time_tag["datetime"])
    if closes.tzinfo is None:
        raise ValueError("EU Careers deadline has no time zone")
    if not reviewed(company) or closes.timestamp() <= now:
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


def complete_short_page(soup, cards):
    # The catalogue's range can include slots without a publicly rendered vacancy.
    # Its numbered rows independently identify every card applicants can see.
    first_row = cards[0].find_parent(class_="ecl-layout-item")
    if not first_row or not first_row.find_parent(id="eujmp-vacancy-listing"):
        return False
    rows = first_row.parent.find_all(recursive=False)
    return len(rows) == len(cards) and all(
        f"ecl-layout-item--{index}" in row.get("class", [])
        and row.select(".eujmp-vacancy-result") == [card]
        for index, (row, card) in enumerate(zip(rows, cards), start=1)
    )


def fetch_eu_careers(pause=None):
    pause = pause or time.sleep
    page = last = previous_end = 0
    advertised_total = None
    seen = set()
    now = time.time()
    while True:
        url = INDEX if not page else f"{INDEX}?page={page}"
        if page:
            pause(PAGE_PAUSE_SECONDS)
        with fetch_response(url) as response:
            soup = BeautifulSoup(response.content, "html.parser")
        cards = soup.select(".eujmp-vacancy-result")
        summary = soup.find(string=re.compile(r"^Showing results [\d,]+ to [\d,]+$"))
        if not cards or not summary:
            raise ValueError("EU Careers did not return a recognizable results page")
        start, end = (int(n.replace(",", "")) for n in re.findall(r"[\d,]+", summary))
        total_heading = soup.select_one("#eujmp-vacancy-listing h4 span")
        if total_heading:
            match = re.fullmatch(r"\(([\d,]+)\)", total_heading.get_text(strip=True))
            if not match:
                raise ValueError("Unrecognized EU Careers inventory total")
            total = int(match[1].replace(",", ""))
            if page and total != advertised_total:
                raise ValueError("EU Careers inventory changed during pagination")
            advertised_total = total
        elif advertised_total is not None:
            raise ValueError("Missing EU Careers inventory total")
        page_size = end - previous_end
        if (start not in ({1} if not page else {previous_end, previous_end + 1}) or page_size < len(cards)
                or (advertised_total is not None and end > advertised_total)):
            raise ValueError("Inconsistent EU Careers result range")
        if page_size > len(cards) and (advertised_total is None or not complete_short_page(soup, cards)):
            raise ValueError("Incomplete EU Careers results page")
        previous_end = end
        for card in cards:
            path, job = parse_card(card, now)
            if path in seen:
                raise ValueError("Repeated EU Careers vacancy across pages")
            seen.add(path)
            if job:
                yield job
        for anchor in soup.select("nav.ecl-pagination a[href]"):
            match = re.fullmatch(r"\?page=(\d+)", anchor["href"])
            if match:
                last = max(last, int(match[1]))
        next_link = soup.select_one('nav.ecl-pagination a[aria-label="Go to next page"]')
        if not next_link:
            if page != last or (advertised_total is not None and end != advertised_total):
                raise ValueError("EU Careers pagination ended early")
            return
        page += 1
        if urljoin(url, next_link["href"]) != f"{INDEX}?page={page}":
            raise ValueError("Unexpected EU Careers pagination link")
