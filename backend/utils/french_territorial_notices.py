"""Check a selection of DGAFP territorial notices against the live recruitment portal."""
import json
import re
import unicodedata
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
# Some notices give a postal code or the territory's name instead of "(986)".
# Saint-Barthélemy and Saint-Martin share Guadeloupe's 971 postal range. 980xx is Monaco.
POSTAL_CODES = {"97133": "977", "97150": "978"}
POSTAL_PREFIXES = ("971", "972", "973", "974", "975", "976", "986", "987", "988")
# Names no mainland commune carries. Several mainland communes are called
# Saint-Martin or Saint-Barthélemy, so those two must match the whole text.
TERRITORY_NAMES = {
    "guadeloupe": "971", "martinique": "972", "guyane": "973", "guyane francaise": "973", "la reunion": "974",
    "ile de la reunion": "974", "saint pierre et miquelon": "975", "mayotte": "976", "wallis et futuna": "986",
    "polynesie francaise": "987", "nouvelle caledonie": "988",
}
WHOLE_NAMES = {"saint barthelemy": "977", "saint barth": "977", "collectivite de saint barthelemy": "977",
               "saint martin": "978", "collectivite de saint martin": "978"}
MAX_ATTEMPTS = 8


def plain(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def territory_code(text):
    """Territory code from a location without a "(NNN)" department code, or None."""
    text = str(text or "")
    if re.search(r"\(\s*([0-9]{2,3}|2[AB])\s*\)", text, re.I):
        return None  # a coded department decides on its own; never override it
    codes = set()
    for postal in re.findall(r"(?<!\d)(\d{5})(?!\d)", text):
        if postal in POSTAL_CODES:
            codes.add(POSTAL_CODES[postal])
        elif postal[:3] in POSTAL_PREFIXES:
            codes.add(postal[:3])
        else:
            # A mainland or Monaco postal code: never move the job to a territory.
            return None
    name = plain(re.sub(r"(?<!\d)\d{5}(?!\d)", " ", text))
    if not codes and name in WHOLE_NAMES:
        codes.add(WHOLE_NAMES[name])
    padded = f" {name} "
    codes.update(code for label, code in TERRITORY_NAMES.items() if f" {label} " in padded)
    if "977" in codes or "978" in codes:
        codes.discard("971")  # their postal codes and addresses may also say Guadeloupe
    return codes.pop() if len(codes) == 1 else None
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
    if not isinstance(address, dict):
        return None
    parts = [str(address.get(k) or "") for k in ("addressLocality", "postalCode")]
    if not any(f"({code})" in part for part in parts) and territory_code(" ".join(parts)) != code:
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
