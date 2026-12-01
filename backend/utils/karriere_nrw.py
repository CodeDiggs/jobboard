"""Vacancies and apprenticeships released to the state's Open.NRW dataset."""
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

import requests

from utils.feed_common import AGENT, end_of_day

SEARCH = "https://api.karriere.nrw/v1.0/opennrw/suche"
NOTICE = "https://karriere.nrw/stellenausschreibung/"
REGION = "North Rhine-Westphalia"


def fetch_karriere_nrw():
    today = datetime.now(ZoneInfo("Europe/Berlin")).date()
    with requests.Session() as session:
        session.headers["User-Agent"] = AGENT
        seen = set()
        page = 1
        while True:
            with session.get(SEARCH, params={"page": page}, timeout=(12, 45), allow_redirects=False) as response:
                if response.status_code != 200:
                    raise ValueError(f"Open.NRW returned HTTP {response.status_code}")
                data = response.json()
            if page == 1:
                expected, pages = int(data["count"]), int(data["pages"])
            if (expected < 0 or pages < 1 or data["count"] != expected or data["pages"] != pages
                    or not isinstance(data["items"], list) or (expected and not data["items"])):
                raise ValueError("Incomplete Open.NRW search result")
            for item in data["items"]:
                ref = str(UUID(item["uuid"]))
                if ref != item["uuid"] or ref in seen:
                    raise ValueError("Invalid or repeated Open.NRW reference")
                seen.add(ref)
                starts, ends = (date.fromisoformat(item[k]) for k in ("published", "deadline"))
                if not starts <= today <= ends or item["jobtype"] not in {"joboffer", "apprenticeship"}:
                    continue
                title = (item["title"] or "").strip()
                employer = (item["contracting_authority"] or item["authority"] or "").strip()
                if not title or not employer:
                    raise ValueError("Missing title or issuing authority in Open.NRW")
                place = (item["location"] or "").strip()
                yield {"id": ref, "country": "Germany", "region": REGION, "title": title, "company": employer,
                       "description": f"Workplace: {place}" if place else None,
                       "apply_url": NOTICE + ref, "expires_at": end_of_day(ends, "Europe/Berlin")}
            if page == pages:
                break
            page += 1
        if len(seen) != expected:
            raise ValueError("The number of distinct Open.NRW notices changed during pagination")
