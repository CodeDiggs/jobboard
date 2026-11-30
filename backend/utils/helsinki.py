"""Published municipal notices in the City of Helsinki's public job search."""
import json
import re
import time

import requests
from bs4 import BeautifulSoup

from utils.feed_common import AGENT

SEARCH = "https://helfi-rekry-elastic-proxy.api.hel.ninja/job_listings/_search"
PATHS = {"fi": "/fi/avoimet-tyopaikat/avoimet-tyopaikat/", "sv": "/sv/lediga-jobb/lediga-jobb/",
         "en": "/en/open-jobs/open-jobs/"}
FIELDS = ["title", "url", "_language", "field_postal_code", "field_recruitment_id",
          "field_organization_name", "field_publication_starts", "unpublish_on"]


def _first(record, field):
    values = record.get(field, [])
    return values[0] if values else None


def _workplace(url, ref, row):
    postal = _first(row, "field_postal_code") or ""
    if re.fullmatch(r"00[1-9][0-9]{2}", postal):
        return "Helsinki"
    # Some worksites are outside the city's postcode area or have a free-text
    # address. Use the original notice's country instead of guessing a location.
    with requests.get(url, headers={"User-Agent": AGENT}, timeout=(12, 30), allow_redirects=False) as response:
        if response.status_code in (404, 410):
            return None
        if response.status_code != 200:
            raise ValueError(f"Helsinki notice returned HTTP {response.status_code}")
        soup = BeautifulSoup(response.content, "html.parser")
    for script in soup.select('script[type="application/ld+json"]'):
        data = json.loads(script.get_text())
        for item in (data if isinstance(data, list) else data.get("@graph", [data])):
            if item.get("@type") == "JobPosting" and item.get("identifier", {}).get("value", "").casefold() == ref:
                places = item.get("jobLocation", [])
                for place in places if isinstance(places, list) else [places]:
                    address = place.get("address", {})
                    if address.get("addressCountry") in {"Finland", "FI", "Suomi"}:
                        return address.get("addressLocality") or ""
                return None
    raise ValueError("Helsinki notice does not identify the requested vacancy")


def fetch_helsinki():
    query = {"query": {"bool": {"filter": [{"term": {"entity_type": "node"}}, {"term": {"status": True}}]}},
             "_source": FIELDS, "size": 250, "sort": [{"nid": "asc"}, {"_language": "asc"}], "track_total_hits": True}
    now = int(time.time())
    jobs, seen = {}, set()
    expected = None
    while True:
        with requests.post(SEARCH, json=query, headers={"User-Agent": AGENT}, timeout=(12, 60), allow_redirects=False) as response:
            if response.status_code != 200:
                raise ValueError(f"Helsinki's job search returned HTTP {response.status_code}")
            page = response.json()
        total, hits = page["hits"]["total"], page["hits"]["hits"]
        shards = page["_shards"]
        if (page.get("timed_out") is not False or shards["failed"] or not shards["total"]
                or shards["successful"] != shards["total"] or total["relation"] != "eq"
                or (expected is not None and expected != total["value"])):
            raise ValueError("Incomplete Helsinki search results")
        expected = total["value"]
        for hit in hits:
            if hit["_id"] in seen:
                raise ValueError("Repeated Helsinki search result")
            seen.add(hit["_id"])
            row = hit["_source"]
            ref, lang = _first(row, "field_recruitment_id"), _first(row, "_language")
            path, title = _first(row, "url"), _first(row, "title")
            if not isinstance(ref, str) or not re.fullmatch(r"[a-z0-9-]+", ref) or not title or lang not in PATHS:
                raise ValueError("Unrecognized Helsinki notice")
            if path != PATHS[lang] + ref:
                raise ValueError("Unexpected Helsinki vacancy link")
            start, end = _first(row, "field_publication_starts"), _first(row, "unpublish_on")
            if not isinstance(start, int) or not isinstance(end, int):
                raise ValueError("Missing Helsinki publication window")
            if not start <= now < end:
                continue
            if title.strip().casefold().startswith(("avoin hakemus", "öppen ansökan", "open application")):
                continue
            # A translated notice counts once. Keep single-language Swedish postings, too.
            rank = ("en", "fi", "sv").index(lang)
            if ref not in jobs or rank < jobs[ref][0]:
                url = "https://www.hel.fi" + path
                region = _workplace(url, ref, row)
                if region is None:
                    continue
                jobs[ref] = (rank, {"id": ref, "title": title.strip(), "company": _first(row, "field_organization_name")
                                    or "City of Helsinki", "country": "Finland", "region": region,
                                    "apply_url": url, "expires_at": end})
        if len(seen) == expected:
            break
        if not hits or len(seen) > expected:
            raise ValueError("Truncated Helsinki job search")
        query["search_after"] = hits[-1]["sort"]
    for _, job in jobs.values():
        yield job
