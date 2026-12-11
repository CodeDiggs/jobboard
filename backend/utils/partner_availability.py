"""Check the public frames already offered to applicants. Keep only availability."""
from datetime import datetime, timezone
import re
import time
import unicodedata

from bs4 import BeautifulSoup
import requests

from utils.countries import COUNTRIES
from utils.feed_common import AGENT

INTERVAL = 60 * 60
MAX_AGE = 2 * INTERVAL
UN = "unvacancies.org"
UN_LOCATION = re.compile(r"https://unvacancies\.org/jobs/location/([a-z0-9]+(?:-[a-z0-9]+)*)")
JOBEE_MARKETS = {"HK": ("Hong Kong",), "AE": ("United Arab Emirates", "Dubai", "Abu Dhabi")}
NON_VACANCY = re.compile(r"\b(?:request for (?:proposal|quotation)s?|invitation to bid|expression of interest for firms|"
                         r"consult(?:ing|ancy) firm|procurement notice|call for tenders)\b", re.I)


def key(text):
    normalized = unicodedata.normalize("NFKD", text.casefold())
    return re.sub(r"[^a-z0-9]+", "-", normalized.encode("ascii", "ignore").decode()).strip("-")


def widget_routes(boards):
    for code, entries in boards.items():
        for entry in entries:
            if entry.get("referral_only"):
                continue
            url = entry["url"]
            place = UN_LOCATION.fullmatch(url)
            if place:
                slug = place[1]
                yield code, UN, slug, f"https://unvacancies.org/embed/jobs/limit/5/location/{slug}/ref/ijobboard/theme/light"
            elif code in JOBEE_MARKETS and re.fullmatch(r"https://jobee\.pro/jobs/browse/[a-z0-9-]+", url):
                yield code, "Jobee", "", "https://jobee.pro/embed/jobs?country=" + code
            elif code == "KE" and url.rstrip("/") == "https://www.ajiraplex.com/jobs/kenya":
                yield code, "AjiraPlex", "", ("https://www.ajiraplex.com/partners/jobs/widget?"
                                              "country=KE&limit=5&page=1&title=Jobs+in+Kenya&theme=teal&partner=ijoboard")


def workplace(meta, places):
    if not meta:
        return False
    _, separator, location = meta.get_text(" ", strip=True).partition(" · ")
    if not separator or re.search(r"\b(?:remote|worldwide|unspecified|not specified)\b", location, re.I):
        return False
    return any(key(part) in places for part in re.split(r"\s*(?:,|·|—)\s*", location))


def un_deadline(page, code, slug):
    heading = page.select_one("h1")
    if not heading or key(heading.get_text(" ", strip=True)) != "latest-un-jobs-in-" + slug:
        return 0
    places = {slug, *(key(name) for name in COUNTRIES[code].aliases if len(name) > 3)}
    deadlines = []
    for row in page.select('a.job[href^="https://unvacancies.org/jobs/"]'):
        title = row.select_one(".t")
        date = row.select_one(".dl[title]")
        if not title or NON_VACANCY.search(title.get_text(" ", strip=True)) or not date or not workplace(row.select_one(".m"), places):
            continue
        try:
            # A date without a time is insufficient to promise the opening on its closing day.
            closes = datetime.strptime(date["title"], "Closes %d %b %Y").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        deadlines.append(closes.timestamp())
    return max(deadlines, default=0)


def widget_until(page, code, publisher, slug, now):
    limit = now + MAX_AGE
    if publisher == UN:
        return min(limit, un_deadline(page, code, slug))
    if publisher == "Jobee":
        heading = page.select_one("h1")
        if not heading or not heading.get_text(" ", strip=True).startswith("Jobs in " + JOBEE_MARKETS[code][0]):
            return 0
        places = {key(place) for place in JOBEE_MARKETS[code]}
        for row in page.select("main li"):
            if row.select_one('h2 a[href^="/jobs/"]') and workplace(row.select_one("p"), places):
                return limit
    if publisher == "AjiraPlex":
        for row in page.select(".widget-jobs article"):
            if row.select_one('h2 a[href^="https://www.ajiraplex.com/jobs/"]') and workplace(row.select_one(".widget-job-meta"), {"kenya"}):
                return limit
    return 0


def refresh(app, boards):
    # A denial or rate limit stops further requests to that publisher for this pass.
    paused = set()
    positive = set()
    with requests.Session() as session:
        session.headers.update({"User-Agent": AGENT})
        for code, publisher, slug, url in widget_routes(boards):
            until = 0
            if publisher not in paused:
                try:
                    with session.get(url, timeout=(5, 8), allow_redirects=False) as response:
                        if response.status_code == 200:
                            page = BeautifulSoup(response.content, "html.parser")
                            until = widget_until(page, code, publisher, slug, time.time())
                        elif response.status_code in (403, 429):
                            paused.add(publisher)
                except requests.RequestException:
                    pass
            if until > time.time():
                positive.add(code)
            # Replace atomically. Readers never wait for a publisher request.
            state = dict(app.extensions.get("partner_widgets", {}))
            state[code, publisher] = until
            app.extensions["partner_widgets"] = state
    app.logger.info("Publisher widgets confirmed for %d markets; paused publishers: %s",
                    len(positive), ", ".join(sorted(paused)) or "none")


def run_loop(app):
    from routes.job_routes import directory_boards
    while True:
        refresh(app, directory_boards())
        time.sleep(INTERVAL)


def available_collections(app):
    if app.config.get("PUBLIC_PREVIEW"):
        return {}
    now = time.time()
    available = {code: name for (code, name), until in app.extensions.get("partner_widgets", {}).items() if until > now}
    # Use the same fresh, unexpired dataset the first-party HTML collection renders.
    from routes import acer_website, workinbelize_website
    if acer_website.has_current_jobs(app):
        available["SI"] = "ACER"
    if workinbelize_website.has_current_jobs(app):
        available["BZ"] = "Work in Belize"
    return available
