"""Current Platsbanken ads from the Swedish Public Employment Service's JobStream."""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import requests


SNAPSHOT_URL = "https://jobstream.api.jobtechdev.se/v2/snapshot"
AD_URL = "https://arbetsformedlingen.se/platsbanken/annonser/"


def _in_sweden(address):
    if address.get("country_concept_id"):
        return address["country_concept_id"] == "i46j_HmG_v64"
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
    if not _in_sweden(address):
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
        "country": "Sweden",
        "region": address.get("region") or "",
        "company": (ad.get("employer") or {}).get("name"),
        "description": (ad.get("description") or {}).get("text"),
        "salary_text": ad.get("salary_description") or None,
        "apply_url": AD_URL + ad_id,
    }


def fetch_platsbanken_jobs():
    headers = {"Accept": "application/jsonl", "User-Agent": "CodeDiggsJobBoard/1.0 (+https://codediggs.com/)"}
    with requests.get(SNAPSHOT_URL, headers=headers, stream=True, timeout=(15, 120)) as response:
        response.raise_for_status()
        media_type = response.headers.get("Content-Type", "").partition(";")[0].strip().lower()
        if response.status_code != 200 or media_type != "application/jsonl":
            raise ValueError("Expected a complete JobStream JSON Lines snapshot")
        found = False
        for number, line in enumerate(response.iter_lines(chunk_size=65536), 1):
            if not line.strip():
                continue
            try:
                row = normalize_ad(json.loads(line))
            except (ValueError, TypeError, AttributeError) as error:
                raise ValueError(f"Invalid Platsbanken ad on line {number}: {error}") from error
            if row is not None:
                found = True
                yield row
        if not found:
            raise ValueError("The JobStream snapshot contained no identifiable Swedish listings")
