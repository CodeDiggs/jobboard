from datetime import date, datetime, time, timedelta
from decimal import Decimal
from functools import lru_cache
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import pycountry
import requests

AGENT = "CodeDiggsJobBoard/1.0 (+https://codediggs.com/)"
COUNTRY_ALIASES = {
    "United States": "USA", "United States of America": "USA", "United Kingdom": "United Kingdom",
    "Korea, South": "South Korea", "Korea, Republic of": "South Korea", "Republic of Korea": "South Korea",
    "Czech Republic": "Czechia", "Viet Nam": "Vietnam", "Türkiye": "Turkey",
    "Taiwan, Province of China": "Taiwan", "British Indian Ocean Territory": "British Indian Ocean Territory",
}


@lru_cache(maxsize=1024)
def location_country(name):
    name = (name or "").strip()
    if not name:
        return ""
    if name in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[name]
    try:
        value = pycountry.countries.lookup(name)
        full = getattr(value, "common_name", value.name)
        return COUNTRY_ALIASES.get(full, full)
    except LookupError:
        return name


@lru_cache(maxsize=1024)
def country_code(name):
    aliases = {"Kosovo": "XK", "South Korea": "KR", "Taiwan": "TW", "Turkey": "TR", "Vietnam": "VN"}
    if name in aliases:
        return aliases[name]
    try:
        return pycountry.countries.lookup(name).alpha_2
    except LookupError:
        return None


def end_of_day(day, zone):
    return int(datetime.combine(day + timedelta(days=1), time.min, ZoneInfo(zone)).timestamp())


def date_iso(value):
    return date.fromisoformat(str(value)[:10]) if value else None


def public_url(value, hosts=None):
    if not isinstance(value, str):
        return None
    try:
        url = urlsplit(value.strip())
        if url.scheme == "https" and url.hostname and not url.username and not url.password and (hosts is None or url.hostname in hosts):
            return value.strip()
    except ValueError:
        pass
    return None


def fetch_response(url, **kwargs):
    response = requests.get(url, headers={"User-Agent": AGENT}, timeout=(12, 100), allow_redirects=False, **kwargs)
    if response.status_code != 200:
        status = response.status_code
        response.close()
        raise ValueError(f"{urlsplit(url).hostname} returned HTTP {status}; expected a complete response")
    return response


def pay_range(lo, hi, currency, unit=None):
    values = []
    for raw in (lo, hi):
        if raw in (None, ""):
            continue
        amount = Decimal(str(raw))
        if amount > 0:
            values.append(f"{amount:,f}".rstrip("0").rstrip(".") if "." in f"{amount:f}" else f"{amount:,f}")
    amounts = " – ".join(dict.fromkeys(values))
    return " ".join(filter(None, [currency, amounts, unit])) if amounts else None
