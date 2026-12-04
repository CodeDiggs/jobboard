"""Check a selection of DGAFP territorial notices against the live recruitment portal."""
import json
import re
from datetime import datetime, time as day_time
from html import unescape
from urllib.parse import quote, urljoin
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
import requests

from utils.feed_common import AGENT, public_url

PORTAL = "https://choisirleservicepublic.gouv.fr"
TERRITORIES = {
    "971": ("Guadeloupe", "America/Guadeloupe"), "972": ("Martinique", "America/Martinique"),
    "973": ("French Guiana", "America/Cayenne"), "974": ("Réunion", "Indian/Reunion"),
    "975": ("Saint Pierre and Miquelon", "America/Miquelon"), "976": ("Mayotte", "Indian/Mayotte"),
    "977": ("Saint Barthélemy", "America/St_Barthelemy"), "978": ("Saint Martin (French part)", "America/Marigot"),
    "986": ("Wallis and Futuna", "Pacific/Wallis"), "987": ("French Polynesia", "Pacific/Tahiti"),
    "988": ("New Caledonia", "Pacific/Noumea"),
}
COUNTRY_DEPARTMENTS = {country: code for code, (country, _) in TERRITORIES.items()}
MAX_ATTEMPTS = 8
MAX_LINKS = 3


def has_application_link(page):
    for link in page.select("main a[href]"):
        if not link.get_text(" ", strip=True).casefold().startswith("postuler"):
            continue
        href = link["href"]
        if public_url(href):
            return True
        if href.lower().startswith("mailto:") and re.fullmatch(r"[^:/\s?]*@[^:/\s?]+", href[7:].partition("?")[0]):
            return True
    return False


def check_notice(session, job, code, now):
    ref = job["id"]
    if len(ref) > 160 or not re.fullmatch(r"[\w][\w .'-]*", ref):
        return None
    url = PORTAL + "/offre-emploi/" + quote(ref, safe="") + "/"
    with session.get(url, timeout=(4, 8), allow_redirects=False) as response:
        if response.is_redirect and urljoin(url, response.headers.get("Location", "")) == PORTAL + "/offre-depubliee/":
            return {"withdrawn": True}
        if response.status_code >= 429:
            response.raise_for_status()
        if response.status_code != 200:
            return None
        page = BeautifulSoup(response.content, "html.parser", from_encoding="utf-8")
    number = page.select_one("main p.number")
    if not number or number.get_text(" ", strip=True).rsplit(":", 1)[-1].strip() != ref:
        return None
    for script in page.select('script[type="application/ld+json"]'):
        try:
            posting = json.loads(script.get_text())
        except ValueError:
            continue
        if isinstance(posting, dict) and posting.get("@type") == "JobPosting":
            break
    else:
        return None
    place = posting.get("jobLocation")
    address = place.get("address") if isinstance(place, dict) else None
    if not isinstance(address, dict) or not any(f"({code})" in str(address.get(k, "")) for k in ("addressLocality", "postalCode")):
        return None
    title = posting.get("title")
    if not isinstance(title, str) or not title.strip() or not has_application_link(page):
        return None

    # Revalidate daily and suppress a verified selection if two checks are missed.
    expiry = int(now.timestamp()) + 48 * 3600
    if job.get("expires_at"):
        expiry = min(expiry, job["expires_at"])
    for paragraph in page.select("main p"):
        match = re.fullmatch(r"Date limite de candidature\s*:\s*(\d{2}/\d{2}/\d{4})", paragraph.get_text(" ", strip=True))
        if match:
            try:
                day = datetime.strptime(match[1], "%d/%m/%Y").date()
            except ValueError:
                return None
            # No time is published. Close at the start of the date in the earlier zone.
            expiry = min(expiry, *(int(datetime.combine(day, day_time.min, ZoneInfo(zone)).timestamp())
                                   for zone in ("Europe/Paris", TERRITORIES[code][1])))
            break
    if expiry <= now.timestamp():
        return {"withdrawn": True}
    return {"title": " ".join(unescape(title).split()), "apply_url": url, "expires_at": expiry, "description": None}


def verify_territorial_links(jobs, now):
    markets = {}
    for job in jobs.values():
        code = COUNTRY_DEPARTMENTS.get(job["country"])
        if code and not job["locations"].difference({(job["country"], job["region"])}):
            markets.setdefault(code, []).append(job)
    with requests.Session() as session:
        session.headers["User-Agent"] = AGENT
        for code, candidates in markets.items():
            confirmed = 0
            for job in reversed(candidates[-MAX_ATTEMPTS:]):
                try:
                    result = check_notice(session, job, code, now)
                except requests.RequestException:
                    # Leave remaining national export rows as reference-only on a publisher outage.
                    return
                if not result:
                    continue
                if result.get("withdrawn"):
                    del jobs[job["id"]]
                    continue
                job.update(result)
                confirmed += 1
                if confirmed == MAX_LINKS:
                    break
