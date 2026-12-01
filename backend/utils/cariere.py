"""Civil-service vacancies from Moldova's official publisher interface."""
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from utils.feed_common import fetch_response, public_url

FEED = "https://cariere.gov.md/widget/vacancies"
ZONE = ZoneInfo("Europe/Chisinau")


def fetch_cariere():
    now = datetime.now(ZONE)
    seen = set()
    expected = None
    while expected is None or len(seen) < expected:
        offset = len(seen)
        params = {"results_on_page": 1000, "json": 1, "offset": offset}
        with fetch_response(FEED, params=params) as response:
            page = response.json()
        rows = page["data"]
        if not isinstance(rows, list) or page["filters"]["offset"] != offset:
            raise ValueError("Invalid Cariere.gov.md result page")
        # The service supplies the full count on the first page only.
        if expected is None:
            expected = int(page["total"])
        if expected < 0 or offset + len(rows) > expected or (not rows and offset < expected):
            raise ValueError("Incomplete Cariere.gov.md inventory")
        for row in rows:
            ref = str(row["id"])
            url = public_url(row["vacancy_link"], {"cariere.gov.md"})
            if not ref.isdecimal() or ref in seen or not url or urlsplit(url).path.rsplit("/", 1)[-1] != ref:
                raise ValueError("Invalid or repeated Cariere.gov.md vacancy")
            seen.add(ref)
            published = datetime.fromisoformat(row["publication_date"]).replace(tzinfo=ZONE)
            end = datetime.fromisoformat(row["extended_date"] or row["expiration_date"]).replace(tzinfo=ZONE)
            locality = (row["localitatea"] or "").strip()
            if not published <= now < end or not row.get("locality_id") or not locality:
                continue
            # These are localities from the publisher's Moldovan CUATM classifier.
            title, employer = row["post_vacant"].strip(), row["authority"].strip()
            if not title or not employer:
                raise ValueError("Missing Moldovan vacancy title or public authority")
            yield {"id": ref, "country": "Moldova", "region": locality, "title": title, "company": employer,
                   "apply_url": url, "expires_at": int(end.timestamp())}
