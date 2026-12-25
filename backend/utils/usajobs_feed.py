"""The keyless OPM bulk endpoint includes current and historic public announcements."""
import re
from datetime import datetime
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

from utils.countries import COUNTRIES
from utils.feed_common import date_iso, end_of_day, fetch_response, location_country, pay_range

URL = "https://data.usajobs.gov/api/historicjoa"
# USAJOBS calls U.S. citizens and nationals "the public". Every other hiring path is a group of
# current or former federal staff, veterans or their families, so applicants from anywhere else
# cannot apply. Listings say so in plain words.
PUBLIC_PATH = "the public"


# Overseas duty stations carry a city but no state. Japan's US installations sit in a few
# prefectures, so a known base town gives the prefecture. Unknown towns stay without one.
JAPAN_BASE_TOWNS = {
    "Okinawa": ("okinawa", "okinawa city", "kadena", "camp foster", "camp kinser", "camp courtney", "camp hansen",
                "camp schwab", "camp lester", "camp mctureous", "futenma", "ginowan", "urasoe", "chatan", "naha",
                "kin", "nago", "torii station", "yomitan", "white beach", "uruma", "kitanakagusuku"),
    "Kanagawa": ("yokosuka", "atsugi", "camp zama", "zama", "sagamihara", "yokohama", "ayase", "sagami"),
    "Tokyo": ("yokota", "fussa", "tokyo", "akasaka", "hardy barracks", "tama"),
    "Yamaguchi": ("iwakuni",),
    "Nagasaki": ("sasebo",),
    "Aomori": ("misawa",),
    "Shizuoka": ("camp fuji", "gotemba"),
    "Hiroshima": ("kure", "akizuki"),
    "Kyoto": ("kyogamisaki", "kyotango"),
}
BASE_PREFECTURES = {town: prefecture for prefecture, towns in JAPAN_BASE_TOWNS.items() for town in towns}


def japan_prefecture(city):
    name = re.sub(r"[^a-z ]+", " ", str(city or "").casefold())
    name = re.sub(r"\b(air base|ab|naval air facility|naf|fleet activities|cfa|navy base|army base|marine corps air station|mcas|japan)\b", " ", name)
    return BASE_PREFECTURES.get(" ".join(name.split()), "")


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


def normalize(record, today):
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
    places = []
    for place in record.get("positionlocations", record.get("positionLocations", [])) or []:
        country = location_country(place.get("positionLocationCountry"))
        state = (place.get("positionLocationState") or "").strip()
        if country:
            state = "" if state == country else state
            if country == "Japan" and not state:
                state = japan_prefecture(place.get("positionLocationCity"))
            places.append(territorial_duty_station(country, state))
    places = list(dict.fromkeys(places)) or [("Location unspecified", "")]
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
    }


def fetch_usajobs():
    today = datetime.now(ZoneInfo("America/New_York")).date()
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
            job = normalize(record, today)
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
