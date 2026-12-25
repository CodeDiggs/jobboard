"""County and town for U.S. duty stations, from the Census Bureau's public-domain place-by-county list.

A town is shown only when it names a Census place in the job's state. Its county is shown only when every
place of that name in the state lies wholly in one county; a city that spans several counties (New York,
Dallas, Kansas City) keeps its town with no county, so we never guess."""
import csv
import io
import json
import logging
import re
import time
import unicodedata
from pathlib import Path

from flask import current_app, has_app_context

from utils.feed_common import fetch_response

log = logging.getLogger(__name__)

PLACE_COUNTY_URL = "https://www2.census.gov/geo/docs/reference/codes2020/national_place_by_county2020.txt"
CACHE_NAME = "us-place-counties-2020.json"
CACHE_DAYS = 30

STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
    "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming",
}

# New York City's five boroughs are its five counties.
BOROUGH_COUNTIES = {
    "Manhattan": "New York County", "Bronx": "Bronx County", "Brooklyn": "Kings County",
    "Queens": "Queens County", "Staten Island": "Richmond County",
}
BOROUGH_SPELLINGS = {
    "manhattan": "Manhattan", "bronx": "Bronx", "the bronx": "Bronx", "brooklyn": "Brooklyn", "bklyn": "Brooklyn",
    "queens": "Queens", "qns": "Queens", "staten island": "Staten Island",
    # Long Island City is a Queens postal name.
    "long island city": "Queens", "l i city": "Queens", "lic": "Queens",
}
TOWN_NAMES = {("New York", "new york"): "New York City", ("New York", "new york city"): "New York City"}


def plain(text):
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    text = re.sub(r"[.,'’]", "", text).replace("-", " ")
    text = re.sub(r"\bsaint\b", "st", text)
    text = re.sub(r"\bft\b", "fort", text)
    return " ".join(text.split())


def place_name(namelsad):
    """'Pasadena city' -> 'Pasadena'; 'Lexington-Fayette urban county' -> 'Lexington-Fayette'."""
    words = (namelsad or "").replace("(balance)", "").split()
    while words and (words[-1] == "CDP" or words[-1].islower()):
        words.pop()
    return " ".join(words)


def parse_place_counties(text):
    """{state name: {plain town: [county, or "" when same-named places touch more than one county, Census name]}}."""
    sample = text[:2000]
    delimiter = "|" if "|" in sample else "\t" if "\t" in sample else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    required = {"STATE", "COUNTYNAME", "PLACENAME"}
    if not required <= set(reader.fieldnames or ()):
        raise ValueError("Unrecognized Census place-by-county layout")
    counties = {}
    for row in reader:
        state, name = STATES.get((row["STATE"] or "").strip()), place_name(row["PLACENAME"])
        town, county = plain(name), (row["COUNTYNAME"] or "").strip()
        if state and town and county:
            found = counties.setdefault(state, {}).setdefault(town, [set(), name])
            found[0].add(county)
    if sum(map(len, counties.values())) < 10000:
        raise ValueError("Census place-by-county list looks incomplete")
    return {state: {town: [next(iter(found)) if len(found) == 1 else "", name] for town, (found, name) in towns.items()}
            for state, towns in counties.items()}


def cache_path():
    return Path(current_app.instance_path) / CACHE_NAME if has_app_context() else None


def place_counties():
    """The lookup, refreshed from the Census Bureau every 30 days; {} when it can't be had (towns then stay out)."""
    path = cache_path()
    cached = None
    if path and path.exists():
        try:
            cached = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cached = None
        if cached and time.time() - path.stat().st_mtime < CACHE_DAYS * 86400:
            return cached
    try:
        with fetch_response(PLACE_COUNTY_URL) as response:
            raw = response.content
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")
        fresh = parse_place_counties(text)
    except Exception as error:  # county and town are extras; the jobs still import without them
        log.warning("Census place-by-county list unavailable: %s", error)
        return cached or {}
    if path:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(fresh, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            temporary.replace(path)
        except OSError as error:
            log.warning("Could not cache the Census place-by-county list: %s", error)
    return fresh


def borough(text):
    """The borough an NYC work location names outright, else None. Street names never count."""
    key = plain(text)
    for spelling, name in BOROUGH_SPELLINGS.items():
        if re.search(rf"(?:^|\s){re.escape(spelling)}(?:\s+(?:ny|n y|nyc|new york))?$", key):
            return name
    return None


def town_area(state, city, counties):
    """[county or None, town] for a duty station, or None when the city isn't a place we can name."""
    key = plain(city)
    if not state or not key:
        return None
    if state == "New York":
        named = BOROUGH_SPELLINGS.get(key)
        if named:
            return [BOROUGH_COUNTIES[named], named]
    town = TOWN_NAMES.get((state, key))
    found = counties.get(state, {}).get("new york" if town == "New York City" else key)
    if not found:
        return [None, town] if town else None
    county, name = found
    return [county or None, town or name]
