"""Match overseas Platsbanken workplace IDs to the country named in the ad."""
import csv
import re
from functools import lru_cache
from pathlib import Path

from babel import Locale

from utils.countries import COUNTRIES

REMOTE_MODEL = "L4T8_Z9y_DkN"
FULLY_REMOTE = re.compile(
    r"\b(?:fully remote|(?:100\s*%|helt)\s*(?:remote|på distans)|work from anywhere|"
    r"arbeta varifrån du vill)\b", re.I)
LOCATION = re.compile(
    r"\b(?:based in|located in|relocat(?:e|ing) to|work(?:ing)? in|"
    r"arbetsplats|arbetsort|placeringsort|stationeringsort|placering|"
    r"placerad[et]? (?:i|på)|arbeta(?:r)? (?:i|på)|jobba(?:r)? (?:i|på)|"
    r"arbejdssted|arbeidssted|work location|workplace|location|plats)\b"
    r"\s*[:–-]?\s*([^\n.;|!?]{1,75})", re.I)


@lru_cache(maxsize=1)
def country_terms():
    path = Path(__file__).resolve().parents[1] / "data" / "platsbanken-countries.tsv"
    english, swedish = Locale("en").territories, Locale("sv").territories
    countries = {}
    with path.open(encoding="utf-8") as source:
        for code, concept, label in csv.reader(source, delimiter="\t"):
            names = {name for name in (label, swedish.get(code), english.get(code)) if name}
            pattern = "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True))
            countries[concept] = code, re.compile(r"(?<!\w)(?:" + pattern + r")(?!\w)", re.I)
    return countries


def overseas_place(address, ad):
    entry = country_terms().get(address.get("country_concept_id"))
    if not entry:
        return None
    code, name = entry
    if (code == "SE" or not name.fullmatch(address.get("country") or "")
            or not (ad.get("application_deadline") or ad.get("last_publication_date"))
            or not (ad.get("employer") or {}).get("name")):
        return None
    title, description = ad.get("headline") or "", (ad.get("description") or {}).get("text") or ""
    model = ad.get("workplace_model") or {}
    if (model.get("concept_id") == REMOTE_MODEL or (model.get("label") or "").casefold() == "distansarbete"
            or FULLY_REMOTE.search(title + "\n" + description)):
        return None
    if "topcv.vn" in (description + " " + ((ad.get("application_details") or {}).get("url") or "")).casefold():
        return None
    # The native feed sometimes codes the language market or a recruiter's
    # address as the country. Require corroboration from the vacancy itself.
    if not name.search(title) and not any(name.search(match[1]) for match in LOCATION.finditer(description)):
        return None
    return COUNTRIES[code].name, address.get("region") or address.get("city") or ""
