"""The keyless OPM bulk endpoint includes current and historic public announcements."""
from datetime import datetime
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

from utils.countries import COUNTRIES
from utils.feed_common import date_iso, end_of_day, fetch_response, location_country, pay_range
from utils.us_places import place_counties, town_area

URL = "https://data.usajobs.gov/api/historicjoa"
# USAJOBS calls U.S. citizens and nationals "the public". Every other hiring path is a group of
# current or former federal staff, veterans or their families, so applicants from anywhere else
# cannot apply. Listings say so in plain words.
PUBLIC_PATH = "the public"


def eligibility(paths):
    if not paths:
        return []
    return ["us-citizens"] if any(p.casefold() == PUBLIC_PATH for p in paths) else ["us-federal-groups"]


# OPM models these duty stations as U.S. states. The directory has a
# separate ISO entry for each inhabited U.S. territory.
TERRITORY_STATES = {
    "American Samoa": "AS", "Guam": "GU", "Northern Mariana Islands": "MP",
    "Puerto Rico": "PR", "Virgin Islands": "VI", "U.S. Virgin Islands": "VI",
}


def territorial_duty_station(country, state):
    if country == "USA" and state in TERRITORY_STATES:
        return COUNTRIES[TERRITORY_STATES[state]].name, ""
    return country, state


def normalize(record, today, counties=None):
    if "positionOpeningStatus" not in record or not record.get("usajobsControlNumber"):
        raise ValueError("Unrecognized USAJOBS announcement")
    if record["positionOpeningStatus"] != "Accepting applications":
        return None
    start, end = date_iso(record.get("positionOpenDate")), date_iso(record.get("positionCloseDate"))
    if not start or not end or not start <= today <= end:
        return None
    if any(record.get(key) for key in ("rightsRestriction", "copyrightRestriction", "thirdPartyRestriction")):
        return None
    paths = [p["hiringPath"] for p in record.get("hiringpaths", record.get("hiringPaths", [])) or [] if p.get("hiringPath")]
    if paths and all(p.casefold() == "custom announcement" for p in paths):
        return None
    stations = {}
    for place in record.get("positionlocations", record.get("positionLocations", [])) or []:
        country = location_country(place.get("positionLocationCountry"))
        state = (place.get("positionLocationState") or "").strip()
        if country:
            station = territorial_duty_station(country, "" if state == country else state)
            area = None
            if station[0] == "USA" and counties is not None:
                area = town_area(station[1], place.get("positionLocationCity"), counties)
            stations.setdefault(station, [])
            if area not in stations[station]:
                stations[station].append(area)
    # One place per state, repeated only for each further town named in it, so every town keeps its own area.
    places, areas = [], []
    for station, found in stations.items():
        named = [area for area in found if area] or [None]
        places.extend([station] * len(named))
        areas.extend(named)
    places = places or [("Location unspecified", "")]
    ad_id = str(record["usajobsControlNumber"])
    if not ad_id.isascii() or not ad_id.isdecimal() or not record.get("positionTitle"):
        raise ValueError("Invalid USAJOBS announcement ID or title")
    about = []
    for label, value in (("Who may apply", record.get("whoMayApply")), ("Hiring paths", ", ".join(paths)),
                         ("Appointment", record.get("appointmentType")), ("Schedule", record.get("workSchedule"))):
        if value:
            about.append(f"{label}: {value}")
    about.append(f"Applications close {end.isoformat()}. See the official announcement for eligibility and duties.")
    return {
        "id": ad_id, "title": record["positionTitle"], "company": record.get("hiringAgencyName"),
        "country": places[0][0], "region": places[0][1], "locations": places[1:],
        "salary_text": pay_range(record.get("minimumSalary"), record.get("maximumSalary"), "USD", record.get("salaryType")),
        "description": "\n".join(about), "apply_url": "https://www.usajobs.gov/job/" + ad_id,
        "expires_at": end_of_day(end, "America/New_York"), "support_facts": eligibility(paths),
        **({"areas": areas} if any(areas) else {}),
    }


def fetch_usajobs():
    today = datetime.now(ZoneInfo("America/New_York")).date()
    counties = place_counties()
    params = {"StartPositionCloseDate": today.isoformat(), "EndPositionOpenDate": today.isoformat()}
    next_url = URL
    seen_urls, seen_ids = set(), set()
    expected = None
    while next_url:
        if next_url in seen_urls:
            raise ValueError("USAJOBS repeated a page")
        seen_urls.add(next_url)
        with fetch_response(next_url, params=params) as response:
            data = response.json()
        params = None
        if not isinstance(data.get("data"), list):
            raise ValueError("Missing USAJOBS records")
        paging = data.get("paging")
        if paging is None:
            # OPM omits the paging object on the final (short) page.
            if expected is None:
                if len(data["data"]) >= 500:
                    raise ValueError("Missing USAJOBS pagination")
                expected = len(data["data"])
        else:
            count = int(paging["metadata"]["totalCount"])
            if expected is None:
                expected = count
            if count != expected - len(seen_ids):
                raise ValueError("USAJOBS inventory changed during pagination; retry the full refresh")
        for record in data["data"]:
            job = normalize(record, today, counties)
            seen_ids.add(str(record["usajobsControlNumber"]))
            if job:
                yield job
        link = (paging or {}).get("next")
        next_url = urljoin(URL, link) if link else None
        if next_url:
            parts = urlsplit(next_url)
            if (parts.scheme, parts.netloc, parts.path.lower()) != ("https", "data.usajobs.gov", "/api/historicjoa"):
                raise ValueError("Unexpected USAJOBS continuation URL")
    if not expected or len(seen_ids) != expected:
        raise ValueError("Incomplete USAJOBS inventory")
