"""Import a provider-authorized inventory from a file or a dedicated job sitemap."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

from bs4 import BeautifulSoup

from utils.feed_common import AGENT, end_of_day, fetch_response, location_country, public_url
from utils.source_policy import CATALOG, grants, require_permission


def posting(item, timezone_name):
    ref = item.get("identifier")
    ref = ref.get("value") if isinstance(ref, dict) else ref
    url = public_url(item.get("url"))
    if item.get("@type") != "JobPosting" or not ref or not item.get("title") or not url:
        raise ValueError("Invalid schema.org JobPosting")
    expiry = item.get("validThrough")
    stamp = None
    if expiry:
        parsed = datetime.fromisoformat(expiry.replace("Z", "+00:00"))
        if len(expiry) == 10:
            stamp = end_of_day(parsed.date(), timezone_name)
        elif parsed.tzinfo is None:
            raise ValueError("Timestamp needs its source time zone")
        else:
            stamp = int(parsed.timestamp())
    locations = item.get("jobLocation", [])
    if isinstance(locations, dict):
        locations = [locations]
    places = []
    for loc in locations:
        address = loc.get("address") or {}
        country = address.get("addressCountry")
        if isinstance(country, dict):
            country = country.get("name")
        country = location_country(country)
        if country:
            places.append((country, address.get("addressRegion") or ""))
    places = list(dict.fromkeys(places)) or [("Location unspecified", "")]
    return {"id": str(ref), "title": item["title"], "country": places[0][0], "region": places[0][1],
            "locations": places[1:], "company": (item.get("hiringOrganization") or {}).get("name"),
            "apply_url": url, "expires_at": stamp,
            "description": BeautifulSoup(item.get("description") or "", "html.parser").get_text(" ", strip=True)}


def file_items(grant):
    filename = grant.get("snapshot_file")
    if not filename:
        raise ValueError("Supply the agreed, complete provider snapshot_file")
    data = json.loads(Path(filename).read_text(encoding="utf-8"))
    items = data.get("itemListElement")
    if data.get("@type") != "ItemList" or not isinstance(items, list) or data.get("numberOfItems") != len(items):
        raise ValueError("Expected a complete counted schema.org ItemList")
    for element in items:
        yield element.get("item", element)


def sitemap_items(source, grant):
    """Only the job sitemap and URL prefix named in the written agreement."""
    site = urlsplit(CATALOG[source]["site"])
    hosts = {site.hostname}
    sitemap = public_url(grant.get("sitemap_url"), hosts)
    prefix = public_url(grant.get("listing_prefix"), hosts)
    pause = grant.get("request_interval_seconds")
    if not sitemap or not prefix or not prefix.endswith("/") or not isinstance(pause, (int, float)) or pause <= 0:
        raise ValueError("The approved sitemap, same-host listing prefix and request interval are required")
    root = f"{site.scheme}://{site.netloc}"
    robots = RobotFileParser()
    with fetch_response(root + "/robots.txt") as response:
        robots.parse(response.text.splitlines())
    rate = robots.request_rate(AGENT)
    pause = max(pause, robots.crawl_delay(AGENT) or 0, rate.seconds / rate.requests if rate else 0)

    def read(url):
        if not robots.can_fetch(AGENT, url):
            raise ValueError("The publisher's robots policy disallows this URL")
        time.sleep(pause)
        current = grants()
        require_permission(source, current)
        if current[source] != grant:
            raise ValueError("The source agreement changed during collection")
        with fetch_response(url) as response:
            return response.content

    locations = ElementTree.fromstring(read(sitemap))
    tag = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    if locations.tag != tag + "urlset":
        raise ValueError("A dedicated, complete job URL sitemap is required")
    entries = locations.findall(tag + "url")
    if not entries:
        raise ValueError("The job sitemap is empty")
    seen_urls = set()
    for entry in entries:
        url = public_url(entry.findtext(tag + "loc"), hosts)
        if not url or not url.startswith(prefix) or url in seen_urls:
            raise ValueError("Unexpected or duplicate job URL in the supplied sitemap")
        seen_urls.add(url)
        soup = BeautifulSoup(read(url), "html.parser")
        found = []
        for script in soup.select('script[type="application/ld+json"]'):
            data = json.loads(script.get_text())
            records = data if isinstance(data, list) else [data]
            for node in records:
                if isinstance(node, dict):
                    found.extend(item for item in [node, *node.get("@graph", [])]
                                 if isinstance(item, dict) and item.get("@type") == "JobPosting")
        if len(found) != 1:
            raise ValueError("Expected one JobPosting at each approved URL")
        yield {**found[0], "url": url}


def fetch_partner(source):
    require_permission(source)
    grant = grants()[source]
    if grant["method"] == "sitemap":
        items = sitemap_items(source, grant)
    elif grant["method"] == "snapshot":
        items = file_items(grant)
    else:
        raise ValueError("Collection method differs from the available partner integration")
    seen = set()
    for item in items:
        row = posting(item, grant.get("timezone", "UTC"))
        if row["id"] in seen:
            raise ValueError("Duplicate job ID in partner inventory")
        seen.add(row["id"])
        if row["expires_at"] is None or row["expires_at"] > datetime.now(timezone.utc).timestamp():
            yield row
