"""Current Platsbanken vacancies from the Swedish Public Employment Service."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

from utils.feed_common import AGENT
from utils.platsbanken_workplaces import overseas_place


SEARCH_URL = "https://jobsearch.api.jobtechdev.se/search"
SWEDEN = "i46j_HmG_v64"
PAGE_SIZE = 100
ADDRESS_FIELDS = "country_concept_id,country_code,country,region,city"
FIELDS = ("total{value},hits{id,headline,removed,publication_date,"
          f"workplace_address{{{ADDRESS_FIELDS}}},workplace_addresses{{{ADDRESS_FIELDS}}},"
          "workplace_model{concept_id,label},employer{name},description{text},application_details{url},salary_description,"
          "last_publication_date,application_deadline}")
AD_URL = "https://arbetsformedlingen.se/platsbanken/annonser/"


def _in_sweden(address):
    if address.get("country_concept_id"):
        return address["country_concept_id"] == SWEDEN
    if address.get("country_code"):
        return str(address["country_code"]).upper() in {"199", "SE"}
    return (address.get("country") or "").casefold() in {"sverige", "sweden"}


def normalize_ad(ad):
    if not isinstance(ad, dict):
        raise ValueError("Unrecognized Platsbanken ad format")
    if ad.get("removed") is True:
        return None
    if "workplace_address" not in ad:
        raise ValueError("A Platsbanken ad is missing its workplace field")
    address = ad["workplace_address"] or {}
    if not isinstance(address, dict):
        raise ValueError("Unrecognized Platsbanken workplace address")
    additional = ad.get("workplace_addresses") or []
    if not isinstance(additional, list):
        raise ValueError("Unrecognized Platsbanken workplace list")
    places = []
    for workplace in [address, *(item for item in additional if item != address)]:
        if not isinstance(workplace, dict):
            raise ValueError("Unrecognized Platsbanken workplace address")
        if _in_sweden(workplace):
            place = "Sweden", workplace.get("region") or ""
        else:
            place = overseas_place(workplace, ad)
        if place and place not in places:
            places.append(place)
    if not places:
        return None

    ad_id = str(ad.get("id") or "")
    title = (ad.get("headline") or "").strip()
    if not ad_id.isascii() or not ad_id.isdecimal() or not title:
        raise ValueError("A Swedish ad is missing a valid Platsbanken ID or headline")
    deadlines = []
    for key in ("application_deadline", "last_publication_date"):
        if ad.get(key):
            deadline = datetime.fromisoformat(ad[key].replace("Z", "+00:00"))
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=ZoneInfo("Europe/Stockholm"))
            deadlines.append(int(deadline.timestamp()))
    return {
        "id": ad_id, "expires_at": min(deadlines) if deadlines else None,
        "title": title,
        "country": places[0][0],
        "region": places[0][1],
        "locations": places[1:],
        "company": (ad.get("employer") or {}).get("name"),
        "description": (ad.get("description") or {}).get("text"),
        "salary_text": ad.get("salary_description") or None,
        "apply_url": AD_URL + ad_id,
    }


def _search(session, **params):
    with session.get(SEARCH_URL, params=params, timeout=(12, 60)) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError("Expected a complete JobSearch page")
        data = response.json()
    total, hits = data["total"]["value"], data["hits"]
    if not isinstance(total, int) or total < 0 or not isinstance(hits, list):
        raise ValueError("Unrecognized JobSearch page")
    return total, hits


def _same_second(session, stamp):
    # Thousands of ads can be imported simultaneously. Resolve a tie by ID only
    # within that second, so the normal crawl never hits the 2,000-offset limit.
    query = {"published-after": stamp, "published-before": stamp, "limit": PAGE_SIZE, "sort": "id"}
    for _ in range(3):
        total, batch = _search(session, **query)
        if total > 2000 + PAGE_SIZE:
            raise ValueError(f"JobSearch cannot page all ads published at {stamp}")
        rows = {}
        for offset in range(0, total, PAGE_SIZE):
            if offset:
                current, batch = _search(session, offset=offset, **query)
                if current != total:
                    break
            if len(batch) != min(PAGE_SIZE, total - offset):
                break
            for ad in batch:
                if ad["publication_date"] != stamp:
                    raise ValueError("JobSearch returned an ad outside its requested second")
                rows[ad["id"]] = ad
        else:
            if len(rows) == total:
                return rows.values()
    raise ValueError(f"Incomplete Swedish job results at {stamp}")


def _current_ads(session, cutoff):
    after = None
    while True:
        query = {"published-before": cutoff, "sort": "pubdate-asc", "limit": PAGE_SIZE}
        if after:
            query["published-after"] = after
        total, batch = _search(session, **query)
        if len(batch) != min(total, PAGE_SIZE):
            raise ValueError("JobSearch returned an incomplete page")
        stamps = [ad["publication_date"] for ad in batch]
        if stamps != sorted(stamps) or any(stamp > cutoff or (after and stamp < after) for stamp in stamps):
            raise ValueError("Unexpected Swedish publication order")
        if len({ad["id"] for ad in batch}) != len(batch):
            raise ValueError("JobSearch returned duplicate ads on a page")
        if total <= PAGE_SIZE:
            yield from batch
            return
        boundary = stamps[-1]
        if stamps[0] == boundary:
            yield from _same_second(session, boundary)
            after = (datetime.fromisoformat(boundary) + timedelta(seconds=1)).isoformat()
        else:
            # The next request includes all ads in the boundary second, including
            # ties not returned on this page. Earlier seconds are already complete.
            yield from (ad for ad in batch if ad["publication_date"] < boundary)
            after = boundary


def fetch_platsbanken_jobs():
    with requests.Session() as session:
        session.headers.update({"User-Agent": AGENT, "Accept": "application/json", "X-Fields": FIELDS})
        retry = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
        session.mount("https://", HTTPAdapter(max_retries=retry))
        cutoff = datetime.now(ZoneInfo("Europe/Stockholm")).replace(tzinfo=None, microsecond=0)
        for ad in _current_ads(session, cutoff.isoformat()):
            row = normalize_ad(ad)
            if row is not None:
                yield row
            elif ad.get("removed") is True:
                raise ValueError("JobSearch returned a withdrawn ad in its current inventory")
