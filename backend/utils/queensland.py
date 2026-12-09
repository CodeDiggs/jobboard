"""State-owned education vacancies in Queensland's SmartJobs results feed."""
import re
import time
from datetime import datetime
from urllib.parse import parse_qs, urljoin, urlsplit

from bs4 import BeautifulSoup

from utils.feed_common import fetch_response

SITE = "https://smartjobs.qld.gov.au"
SEARCH = SITE + "/jobtools/jncustomsearch.searchResults"
NEXT = SITE + "/jobtools/jncustomsearch.searchAction"
AGENCIES = {"15447": "Teach Queensland", "15067 ~ 15146": "Education"}
# Only the portal's actual Queensland work areas qualify. "Flexible", overseas
# and interstate options on their own do not establish a Queensland workplace.
AREAS = {
    "Brisbane Inner City", "Brisbane - North", "Brisbane - South", "Brisbane - East", "Brisbane - West",
    "Cairns region", "Central West Qld", "Darling Downs - Maranoa", "Far North Qld", "Gold Coast",
    "Ipswich region", "Logan - Beaudesert", "Mackay region", "Moreton Bay - North", "Moreton Bay - South",
    "North West Qld", "Rockhampton region", "South West Qld", "Sunshine Coast", "Toowoomba region",
    "Townsville region", "Wide Bay",
}


def parse_card(card, agency, now):
    link = card.select_one("h3 a[href]")
    label = card.select_one(".result-title")
    title = label.select_one("strong") if label else None
    if not link or not title:
        raise ValueError("Unrecognized Queensland vacancy")
    target = urlsplit(urljoin(SEARCH, link["href"]))
    if target.scheme != "https" or target.netloc != "smartjobs.qld.gov.au":
        raise ValueError("Unexpected Queensland vacancy host")
    if re.fullmatch(r"/jobs/QLD-[A-Za-z0-9_-]+", target.path):
        path = target.path
        ref = path.rsplit("/", 1)[-1]
    else:
        query = parse_qs(target.query)
        refs = query.get("in_jnCounter", [])
        if (target.path != "/jobtools/jncustomsearch.viewFullSingle" or query.get("in_organid") != ["14904"]
                or len(refs) != 1 or not re.fullmatch(r"[0-9]+", refs[0])):
            raise ValueError("Unrecognized Queensland vacancy reference")
        ref = refs[0]
        path = f"{target.path}?in_organid=14904&in_jnCounter={ref}"
    name = title.get_text(" ", strip=True)
    if label.get_text(" ", strip=True).removeprefix(name).strip(" ,") != agency:
        return path, None
    deadline = card.select_one("time.date-closes[datetime]")
    if not name or not deadline:
        return path, None
    closes = datetime.fromisoformat(deadline["datetime"])
    if closes.tzinfo is None:
        raise ValueError("Queensland closing time has no offset")
    areas = list(dict.fromkeys(a.strip() for group in card.select(".location .locality")
                              for a in group.get_text(" ", strip=True).split(",") if a.strip() in AREAS))
    if not areas or closes.timestamp() <= now:
        return path, None
    return path, {"id": ref, "title": name, "company": "Queensland Department of Education",
                  "country": "Australia", "region": "Queensland", "locations": [("Australia", a) for a in areas],
                  "apply_url": SITE + path, "expires_at": int(closes.timestamp())}


def agency_rows(code, agency, now):
    url = SEARCH
    params = {"in_organid": "14904", "in_orderby": "dateinput desc",
              "in_multi02_id": "requirements.agencynumber", "in_multi02": code}
    seen, expected = set(), None
    while True:
        with fetch_response(url, params=params) as resp:
            soup = BeautifulSoup(resp.content, "html.parser")
        heading = soup.select_one(".resultset-title")
        summary = heading.get_text(" ", strip=True) if heading else ""
        # Employer HTML in a synopsis can prematurely close the outer list.
        # Every result still has its own titled link and enclosing list item.
        cards = [label.find_parent("li") for label in soup.select("h3 > a[href] > .result-title")]
        if any(card is None for card in cards):
            raise ValueError("Queensland vacancy is missing its result card")
        if not seen and not cards and re.search(r"\b(?:0 matching jobs|no matching jobs)\b", summary, re.I):
            return
        if not any(a.get("href") in {"http://creativecommons.org/licenses/by/3.0/au/",
                                     "https://creativecommons.org/licenses/by/3.0/au/"}
                   for a in soup.select('[rel~="license"][href]')):
            raise ValueError("Queensland listing reuse notice changed")
        match = re.search(r"(\d+)[–—-](\d+) of ([\d,]+) matching job", summary)
        if not match:
            raise ValueError("Unrecognized Queensland results summary")
        first, last, total = (int(s.replace(",", "")) for s in match.groups())
        if first != len(seen) + 1 or last - first + 1 != len(cards) or expected not in (None, total):
            raise ValueError("Queensland results changed during pagination")
        expected = total
        for card in cards:
            path, job = parse_card(card, agency, now)
            if path in seen:
                raise ValueError("Repeated Queensland vacancy in an agency snapshot")
            seen.add(path)
            if job:
                yield job
        if last == total:
            return
        form = soup.select_one('form[name="resultsform"]')
        # Employer markup can also end the form before the portal's pagination.
        # The portal supplies the navigation control and the form supplies the filters.
        controls = soup.select('#pagination > ul > li.next > input[type="submit"][name="in_storeNextBut"][value="Next"]')
        if not form or urljoin(SEARCH, form.get("action", "")) != NEXT or len(controls) != 1:
            raise ValueError("Missing Queensland next-page form")
        params = {i["name"]: i.get("value", "") for i in form.select('input[type="hidden"][name]')}
        if params.get("in_multi02") != code or params.get("in_organid") != "14904":
            raise ValueError("Queensland next page changed the agency filter")
        # The next offset follows the results list and can be outside the form too.
        offsets = soup.select('input[type="hidden"][name="in_pg"]')
        if len(offsets) != 1 or offsets[0].get("value") != str(last):
            raise ValueError("Queensland next-page offset disagrees with the results summary")
        params["in_pg"] = str(last)
        params["in_storeNextBut"] = "Next"
        url = NEXT
        time.sleep(.3)


def fetch_queensland():
    seen = set()
    for code, name in AGENCIES.items():
        for job in agency_rows(code, name, time.time()):
            if job["id"] not in seen:
                seen.add(job["id"])
                yield job
