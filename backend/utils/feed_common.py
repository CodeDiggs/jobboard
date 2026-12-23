from datetime import date, datetime, time, timedelta
from decimal import Decimal
from hashlib import sha256
from email.utils import parsedate_to_datetime
from time import time as unix_time
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import requests

from utils.countries import country_code, location_country

AGENT = "CodeDiggsJobBoard/1.0 (+https://codediggs.com/)"


class PublisherHTTPError(ValueError):
    def __init__(self, host, status):
        self.status = status
        super().__init__(f"{host} returned HTTP {status}; expected a complete response")


class PublisherRateLimit(ValueError):
    def __init__(self, host, retry_after):
        now = int(unix_time())
        try:
            self.retry_at = now + max(1, int(retry_after))
        except (TypeError, ValueError):
            try:
                self.retry_at = max(now + 1, int(parsedate_to_datetime(retry_after).timestamp()))
            except (TypeError, ValueError, OverflowError):
                self.retry_at = now + 3600
        super().__init__(f"{host} returned HTTP 429; next request at or after {self.retry_at}")


def end_of_day(day, zone):
    return int(datetime.combine(day + timedelta(days=1), time.min, ZoneInfo(zone)).timestamp())


def date_iso(value):
    return date.fromisoformat(str(value)[:10]) if value else None


def mailbox_digest(address):
    """SHA-256 of a lowercase mailbox. Collectors keep the digest of a publisher's official application mailbox
    instead of the address, so the public repository holds no publisher addresses."""
    return sha256(address.strip().lower().encode()).hexdigest()


def mailto_link(soup, digest):
    """The first mailto link whose whole address matches the digest."""
    for link in soup.select("a[href]"):
        href = link["href"]
        if href[:7].lower() == "mailto:" and mailbox_digest(href[7:]) == digest:
            return link
    return None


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
        retry_after = response.headers.get("Retry-After") if status == 429 else None
        response.close()
        if status == 429:
            raise PublisherRateLimit(urlsplit(url).hostname, retry_after)
        raise PublisherHTTPError(urlsplit(url).hostname, status)
    return response


def pay_range(lo, hi, currency, unit=None):
    def figure(raw):
        if raw is None or raw == "":
            return None
        amount = Decimal(str(raw))
        if amount <= 0:
            return None
        value = f"{amount:,f}"
        return value.rstrip("0").rstrip(".") if "." in value else value

    low, high = figure(lo), figure(hi)
    if not low and not high:
        return None
    if low and high:
        label = ""
        amount = low if low == high else f"{low} – {high}"
    elif low:
        label, amount = "From", low
    else:
        label, amount = "Up to", high
    return " ".join(filter(None, (label, currency, amount, unit)))
