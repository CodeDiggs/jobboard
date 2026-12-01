"""Get on Board's website-only vacancies and their publisher-confirmed workplaces."""
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from xml.etree import ElementTree as XML

from bs4 import BeautifulSoup

from extensions import db
from models import GetOnBoardOffer, GetOnBoardPlace, SourceRefresh
from utils.countries import country_code
from utils.feed_common import fetch_response, public_url
from utils.listing_version import fresh_sources, mark_listings_changed
from utils.source_policy import CATALOG

SOURCE = "getonboard"
SITE = "https://www.getonbrd.com"
PAGE_SIZE = 120
MARKETS = frozenset(CATALOG[SOURCE]["markets"])
LOCAL_COUNTRIES = {"brasil": "BR", "méxico": "MX", "perú": "PE"}


def market_code(value):
    return LOCAL_COUNTRIES.get(value.strip().casefold()) or country_code(value)


def publisher_feed():
    with fetch_response(SITE + "/jobs/feed.xml") as response:
        root = XML.fromstring(response.content)
    if root.tag != "source" or (root.findtext("publisher") or "").strip() != "Get on Board":
        raise ValueError("Unexpected Get on Board feed")
    notices = {}
    for row in root.findall("job"):
        key = (row.findtext("id") or "").strip()
        if not key or key in notices:
            raise ValueError("Missing or duplicate Get on Board feed identifier")
        notices[key] = {child.tag: (child.text or "").strip() for child in row}
    return notices


def search_pages():
    page = 1
    pages = None
    seen = set()
    while pages is None or page <= pages:
        # The public search requires a filter. Independently check every job's modality.
        params = {"remote": "false", "page": page, "per_page": PAGE_SIZE, "lang": "en",
                  "expand[]": ["location_cities", "modality"]}
        with fetch_response(SITE + "/api/v0/search/jobs", params=params) as response:
            body = response.json()
        meta, rows = body["meta"], body["data"]
        count = meta["total_pages"]
        if (type(count) is not int or count < 0 or meta["page"] != page or meta["per_page"] != PAGE_SIZE
                or (pages is not None and count != pages) or not isinstance(rows, list)
                or (page < count and len(rows) != PAGE_SIZE) or (count > 0 and not rows)
                or (count == 0 and rows)):
            raise ValueError("Incomplete Get on Board search edition")
        pages = count
        for row in rows:
            key = row["id"]
            if not key or key in seen:
                raise ValueError("Missing or repeated Get on Board search identifier")
            seen.add(key)
            yield key, row["attributes"]
        page += 1


def original_lines(html):
    """Keep the publisher's words as visible text; the template escapes all content."""
    if not html:
        return []
    document = BeautifulSoup(html, "html.parser")
    for node in document.find_all(["script", "style"]):
        node.decompose()
    for node in document.find_all("br"):
        node.replace_with("\n")
    for node in document.find_all(["p", "li", "div", "h2", "h3", "h4"]):
        node.insert_before("\n")
        node.append("\n")
    return [line.strip() for line in document.get_text().splitlines() if line.strip()]


def listing(notice, attributes, now):
    if attributes["remote"] is not False or attributes["remote_modality"] not in ("hybrid", "no_remote"):
        return None
    declared = {market_code(name) for name in notice["country"].split(",")}
    locations = set()
    for city in attributes["location_cities"]["data"]:
        place = city["attributes"]
        name, market = place["name"].strip(), market_code(place["country"])
        if name and market in MARKETS and market in declared:
            locations.add((market, name))
    if not locations or not notice.get("city"):
        return None
    link = public_url(notice["url"], {"www.getonbrd.com"})
    if not link or urlsplit(link).path.rstrip("/").rsplit("/", 1)[-1] != notice["id"] or not notice["title"] or not notice["company"]:
        raise ValueError("Missing original job notice, title or employer")
    closes = datetime.strptime(notice["expire"], "%d/%m/%Y").replace(tzinfo=timezone.utc)
    expires = int((closes + timedelta(days=1)).timestamp())
    if expires <= now:
        return None
    sections = []
    for field in ("projects", "functions", "description", "desirable", "benefits"):
        lines = original_lines(attributes.get(field))
        if lines:
            sections.append({"heading": attributes.get(field + "_headline"), "lines": lines})
    fields = {k: notice.get(k, "") for k in ("title", "company", "city", "country", "region", "salary",
                                               "jobtype", "working_hours", "experience", "expire")}
    fields.update(url=link, sections=sections)
    return {"published": int(attributes["published_at"]), "expires": expires, "fields": fields}, sorted(locations)


def refresh():
    # Stage both complete publisher responses before changing the visible edition.
    started = time.time_ns()
    notices = publisher_feed()
    offers, places = [], []
    for key, attributes in search_pages():
        if key not in notices:
            continue
        result = listing(notices[key], attributes, started // 1_000_000_000)
        if result is not None:
            offer, locations = result
            offers.append(dict(key=key, **offer))
            places.extend(dict(offer_key=key, market=market, city=city) for market, city in locations)
    # The hosted scheduler holds its existing cross-process lock throughout this operation.
    with db.session.begin():
        db.session.execute(db.delete(GetOnBoardPlace))
        db.session.execute(db.delete(GetOnBoardOffer))
        if offers:
            db.session.execute(db.insert(GetOnBoardOffer), offers)
            db.session.execute(db.insert(GetOnBoardPlace), places)
        db.session.merge(SourceRefresh(source=SOURCE, started_ns=started))
        mark_listings_changed()
    return len(offers)


def visible_places():
    now = time.time()
    return db.select(GetOnBoardPlace).join(GetOnBoardOffer).where(
        fresh_sources({SOURCE}).exists(), GetOnBoardOffer.expires > int(now))


def country_counts():
    counts = visible_places().with_only_columns(
        GetOnBoardPlace.market, db.func.count(db.distinct(GetOnBoardPlace.offer_key))
    ).group_by(GetOnBoardPlace.market)
    return dict(db.session.execute(counts).all())


def offers_for(market, city=""):
    rows = visible_places().with_only_columns(GetOnBoardPlace.offer_key).where(GetOnBoardPlace.market == market)
    if city:
        rows = rows.where(GetOnBoardPlace.city == city)
    return db.select(GetOnBoardOffer).where(GetOnBoardOffer.key.in_(rows))
