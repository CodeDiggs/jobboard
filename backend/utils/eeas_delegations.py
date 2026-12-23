"""EEAS-authored local employment and funded traineeships from each delegation's vacancy index."""
import re
import time
from datetime import datetime, timedelta, timezone
from io import BytesIO
from threading import Lock
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile
from zoneinfo import ZoneInfo

from utils.countries import COUNTRIES
from utils.feed_common import PublisherHTTPError, PublisherRateLimit, fetch_response, mailbox_digest, mailto_link
from utils.notice_documents import page as read_page, plain, restricted
from utils.source_policy import CATALOG

HOST = "https://www.eeas.europa.eu"
# SHA-256 of the official application mailboxes (utils.feed_common.mailbox_digest), kept instead of the addresses.
GUINEA_MAILBOX = "f5a7e148472024a7010ff4d9bfd6e9ff219cdc36cafab1f23c0a303637e3aa9f"
WTO_MAILBOX = "efd46d8a22dd7c4f6fccfa2211276eafc6321d29b4c24e4c6dee5dedfab9905e"
_request_lock = Lock()
_next_request = 0.0
_rate_limit = None
# Some delegations represent several countries. Match the duty station on the posting itself.
OFFICES = {
    "BB": ("barbados", "Bridgetown", "America/Barbados"),
    "CH": ("switzerland", "Bern", "Europe/Zurich"),
    "CU": ("cuba", "Habana", "America/Havana"),
    "CV": ("cabo-verde", "", "Atlantic/Cape_Verde"),
    "GN": ("guinea", "", "Africa/Conakry"),
    "GY": ("guyana", "Georgetown", "America/Guyana"),
    "IS": ("iceland", "Reykjavík", "Atlantic/Reykjavik"),
    "JO": ("jordan", "Amman", "Asia/Amman"),
    "LK": ("sri-lanka", "Colombo", "Asia/Colombo"),
    "MD": ("moldova", "Chisinau", "Europe/Chisinau"),
    "MK": ("north-macedonia", "Skopje", "Europe/Skopje"),
    "MY": ("malaysia", "Kuala Lumpur", "Asia/Kuala_Lumpur"),
    "NO": ("norway", "Oslo", "Europe/Oslo"),
    "NZ": ("aotearoa-new-zealand", "Wellington", "Pacific/Auckland"),
    "US": ("united-states-america", "Washington, D.C.", "America/New_York"),
}
CATEGORY = ".field--name-field-category .field__item"
STATUS = {"new_opportunity", "expiring_soon"}
CLOCK = r"(?<![\d+:])(\d{1,2}):(\d\d)(?!\d)"


def page(url):
    return paced_read(url, read_page)


def paced_read(url, reader):
    global _next_request, _rate_limit
    with _request_lock:
        if _rate_limit and time.time() < _rate_limit.retry_at:
            raise _rate_limit
        wait = _next_request - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        try:
            return reader(url)
        except PublisherRateLimit as error:
            _rate_limit = error
            raise
        finally:
            _next_request = time.monotonic() + 6


def closing_time(article, code, timezone_name):
    date_tag = article.select_one(".field--name-field-deadline time[datetime]")
    if not date_tag:
        return None
    day = datetime.strptime(plain(date_tag), "%d.%m.%Y")
    zone = ZoneInfo(timezone_name)
    dates = (day.strftime("%d/%m/%Y"), day.strftime("%d %B %Y"), f"{day.day} {day:%B %Y}")
    candidates = []
    for element in article.select("p,li"):
        text = plain(element)
        if not any(d.casefold() in text.casefold() for d in dates):
            continue
        if re.search(r"\bby noon\s*\(EST\)", text, re.I):
            candidates.append(day.replace(hour=12, tzinfo=timezone(timedelta(hours=-5))).timestamp())
            continue
        clock = re.search(CLOCK, text)
        if not clock:
            continue
        hour, minute = map(int, clock.groups())
        if hour > 23 or minute > 59:
            continue
        local = day.replace(hour=hour, minute=minute)
        offset = re.search(r"UTC\s*([+-])(\d{1,2})(?::(\d{2}))?", text, re.I)
        if offset:
            delta = timedelta(hours=int(offset[2]), minutes=int(offset[3] or 0))
            explicit = timezone(delta if offset[1] == "+" else -delta)
            candidates.append(local.replace(tzinfo=explicit).timestamp())
            if code == "MY":  # The local notice also gives civil time, one hour earlier than its printed offset.
                candidates.append(local.replace(tzinfo=zone).timestamp())
        else:
            candidates.append(local.replace(tzinfo=zone).timestamp())
    # The CMS inserts a generic noon UTC even for date-only notices.
    return int(min(candidates)) if candidates else int(day.replace(tzinfo=zone).timestamp())


def washington_office(article, location):
    city = r"Washington,?\s+D\.?\s*C\.?"
    paragraphs = [plain(p) for p in article.select("p,li")]
    office = any(re.search(r"EU Delegation to the United States of America\s*,\s*" + city, p, re.I)
                 for p in paragraphs)
    role = any(re.search(r"\bThe post of .+?\(Local Agent Job Profile .+?\) in the Delegation[’']s .+? Section\b",
                         p, re.I) for p in paragraphs)
    apply = any(re.search(r"send your completed application to eeasjobs-[\w.-]+@eeas\.europa\.eu(?=\s|$)", p, re.I)
                for p in paragraphs)
    if location and not re.fullmatch(city + r"(?:,?\s+(?:USA|United States(?: of America)?))?", location, re.I):
        return False
    for p in paragraphs:
        station = re.search(r"\b(?:location|duty station|place of (?:work|employment))\s*:\s*(.+)", p, re.I)
        if station:
            value = station[1].rstrip(".").strip()
            if value.casefold() != "in person" and not re.match(city + r"(?:\W|$)", value, re.I):
                return False
    return office and role and apply


def cabo_verde_traineeship(article, title, location, url):
    # This office names the host country without a city. Related cards are outside the notice body.
    if location.casefold() != "cabo verde" or not re.search(r"\bat the .+?section of the EU Delegation to Cabo Verde\b", title, re.I):
        return False
    body = article.select_one(".field--name-field-text")
    text = plain(body)
    if (not re.search(r"\bfunded traineeships? for young graduates at the EU Delegation to Cabo Verde\b", text, re.I)
            or "monthly grant" not in text.casefold()
            or re.search(r"\b(?:location|duty station|place of (?:work|employment))\s*:", text, re.I)):
        return False
    mailbox = re.compile(r"^mailto:delegation-cabo-verde-[\w.-]+@eeas\.europa\.eu$", re.I)
    if not any(link.find_parent("p") and "submit their application" in plain(link.find_parent("p")).casefold()
               for link in body.find_all("a", href=mailbox)):
        return False
    for link in body.select("a[href]"):
        if "application form" in plain(link).casefold():
            form = urlsplit(urljoin(url, link["href"]))
            if (form.scheme == "https" and form.netloc == urlsplit(HOST).netloc
                    and form.path.startswith("/sites/default/files/") and form.path.lower().endswith(".docx")):
                return True
    return False


def guinea_application(article, title, location, url):
    # The employer identifies the host delegation but does not always publish a city.
    host = "au sein de la délégation de l'ue en république de guinée"
    heading = title.casefold().replace("’", "'")
    places = {"guinea", "guinée", "république de guinée", "conakry", "conakry, guinée", "conakry, guinea"}
    if (not heading.startswith("stage subventionné pour jeunes diplômés ") or not heading.endswith(host)
            or (location and location.casefold() not in places)):
        return None
    body = article.select_one(".field--name-field-text")
    text = plain(body).casefold().replace("’", "'")
    if ("au sein de la section" not in text or "délégation de l'ue" not in text
            or "recevra une subvention mensuelle" not in text or "seuls les citoyens guinéens" not in text
            or re.search(r"\b(?:annulé|retiré|clôturé|fermé)e?s?\b|\b(?:withdrawn|cancelled)\b", text)
            or re.search(r"(?:reproduction|réutilisation) (?:est )?interdite", text)):
        return None
    city = "Conakry" if location.casefold().startswith("conakry") else ""
    for item in body.select("p, li"):
        station = re.search(r"\b(?:lieu (?:du stage|de travail|d'affectation)|duty station|location|place of work)"
                            r"\s*:\s*([^.;]+)", plain(item).casefold().replace("’", "'"))
        if station:
            place = station[1].strip()
            if place not in places:
                return None
            if place.startswith("conakry"):
                city = "Conakry"
    date_tag = article.select_one(".field--name-field-deadline time[datetime]")
    teaser = plain(article.select_one(".field--name-field-text-teaser")).replace("’", "'")
    cutoff = re.search(r"délai pour l'envoi des candidatures\s*:\s*(\d{2}/\d{2}/\d{4})\b", teaser, re.I)
    if not cutoff or cutoff[1].replace("/", ".") != plain(date_tag):
        return None
    address = mailto_link(body, GUINEA_MAILBOX)
    if not address or "envoyer votre candidature" not in plain(address.find_parent("p")).casefold():
        return None
    for link in body.select("a[href]"):
        if "formulaire de candidature pour stage subventionné" in plain(link).casefold():
            target = urlsplit(urljoin(url, link["href"]))
            if (target.scheme == "https" and target.netloc == urlsplit(HOST).netloc
                    and target.path.startswith("/sites/default/files/") and target.path.lower().endswith(".docx")):
                return target.geturl(), city
    return None


def current_traineeship_form(url):
    # An employer can remove the form before it removes its vacancy notice.
    with fetch_response(url, stream=True) as response:
        data = bytearray()
        for block in response.iter_content(65536):
            data.extend(block)
            if len(data) > 2 * 1024 * 1024:
                return False
    try:
        with ZipFile(BytesIO(data)) as package:
            document = package.getinfo("word/document.xml")
            if document.file_size > 4 * 1024 * 1024 or document.flag_bits & 1:
                return False
            root = ElementTree.fromstring(package.read(document))
    except (BadZipFile, KeyError, ElementTree.ParseError, NotImplementedError):
        return False
    if root.tag != "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}document":
        return False
    words = " ".join("".join(root.itertext()).casefold().split())
    return "candidature pour un stage" in words and "citoyen(ne) du pays hôte" in words


def detail(soup, code, url, now, *, office=None):
    namespace, city, timezone_name = office or OFFICES[code]
    article = soup.select_one("article.node--type-vacancy.node--view-mode-full")
    key = next((c.removeprefix("page-node-") for c in soup.body.get("class", []) if re.fullmatch(r"page-node-\d+", c)), None) if soup.body else None
    canonical = soup.select_one('link[rel="canonical"][href]')
    original = urlsplit(canonical["href"]) if canonical else None
    # Drupal's language-neutral canonical sometimes omits the listing's final "_en".
    if (not article or not key or not original or original.netloc != urlsplit(HOST).netloc or
            original.path.removesuffix("_en") != urlsplit(url).path.removesuffix("_en")):
        raise ValueError("Missing original EEAS vacancy")
    if not urlsplit(url).path.startswith("/delegations/" + namespace + "/"):
        return None
    status = article.select_one("span.vacancy")
    if status and not STATUS.intersection(status.get("class", [])):
        return None
    category, title = plain(article.select_one(CATEGORY)), plain(article.select_one("h1"))
    notice = plain(article)
    if restricted(notice):
        return None
    heading = re.sub(r"^eeas vacancy:\s*", "", title.casefold())
    location = plain(article.select_one(".field--name-field-location-text .field__item"))
    funded = category == "Trainee" and heading.startswith("funded traineeship") and "monthly grant" in notice.casefold()
    extra = {}
    if code == "GN":
        if not status or category != "Trainee":
            return None
        application = guinea_application(article, title, location, url)
        if not application:
            return None
        funded = True
        form, city = application
        location = city
        extra = {"form_url": form, "description": "Stage réservé aux citoyens guinéens. Une subvention mensuelle est prévue."}
    if code == "CV":
        if category != "Trainee" or not cabo_verde_traineeship(article, title, location, url):
            return None
        funded = True
    if not title or (category != "Local Agent" and not funded):
        return None
    country = COUNTRIES[code].name
    if code == "US":
        if category != "Local Agent" or not washington_office(article, location):
            return None
        location = city
    if namespace in {"un-geneva", "world-trade-organization-wto"}:
        if not funded or location.casefold() not in {"geneva", "geneva, switzerland"}:
            return None
        if namespace == "un-geneva":
            if not article.find("a", href=re.compile(r"^mailto:delegation-geneva-[\w.-]+@eeas\.europa\.eu$", re.I)):
                return None
        elif not mailto_link(article, WTO_MAILBOX):
            return None
        if namespace == "world-trade-organization-wto":
            forms = (urljoin(url, link["href"]) for link in article.select("a[href]")
                     if "application form" in plain(link).casefold())
            if not any(form.startswith(HOST + "/sites/default/files/") for form in forms):
                return None
    country_only = location.casefold() in {"", country.casefold()}
    city_in_notice = country_only and re.search(r"\bLOCATION\s*:\s*" + re.escape(city) + r"\b", notice, re.I)
    if city.casefold() not in location.casefold() and not city_in_notice:
        # These funded placements name the host in the notice without giving a city.
        guyana_host = (code == "GY" and location.casefold() == "guyana"
                       and re.search(r"\bof the EU Delegation in Guyana\b", notice, re.I))
        macedonian_host = (code == "MK" and country_only
                           and re.search(r"\bat the EU Delegation to North Macedonia\b", title, re.I)
                           and re.search(r"\bwithin the [^.!?]{1,100}?section of the EU Delegation to North Macedonia\b", notice, re.I))
        if not funded or not (guyana_host or macedonian_host) or re.search(r"\bLOCATION\s*:", notice, re.I):
            return None
        city = ""
    until = closing_time(article, code, timezone_name)
    if not until or until <= now:
        return None
    return dict(id=key, title=title, company="European External Action Service", country=country,
                region=city, expires_at=until, apply_url=url, **extra)


def index_paths(base, namespace=None, *, first_page_only=False):
    """Yield open Local Agent and Trainee notice paths from every page of a vacancy index."""
    next_url, seen = base, set()
    page_number = 0
    while next_url:
        index = page(next_url)
        results = index.select_one(".view-filterpage-vacancies")
        if not results or plain(index.select_one("h1")) != "Vacancies":
            raise ValueError("Unrecognized EEAS country index")
        cards = results.select(".node--type-vacancy")
        if not cards and not (results.select_one(".view-empty") or re.search(r"no (?:results|vacancies) (?:found|available)", plain(results), re.I)):
            raise ValueError("Missing EEAS results")
        for card in cards:
            link, status = card.select_one("h3.card-title a[href]"), card.select_one("span.vacancy")
            if not link or not status:
                raise ValueError("Incomplete EEAS vacancy card")
            path = urlsplit(link["href"]).path
            if path in seen:
                raise ValueError("Repeated EEAS vacancy page")
            seen.add(path)
            if not (set(status.get("class", [])) & STATUS) or plain(card.select_one(CATEGORY)) not in ("Local Agent", "Trainee"):
                continue
            if not re.fullmatch("/delegations/" + (re.escape(namespace) if namespace else r"[a-z0-9-]+") + r"/[\w%-]+_en", path):
                continue
            yield path
        next_link = results.select_one('li.pager__item--next a[href], a[rel="next"][href]')
        next_url = urljoin(base, next_link["href"]) if next_link and not first_page_only else None
        page_number += 1
        if next_url and (urlsplit(next_url).netloc != urlsplit(base).netloc or
                         urlsplit(next_url).path != urlsplit(base).path or urlsplit(next_url).query != f"page={page_number}"):
            raise ValueError("Unexpected EEAS country pagination")


def fetch_delegation(source):
    policy = CATALOG[source]
    if policy.get("eeas_discovery"):
        yield from discovered_delegations(source)
        return
    code, base = policy["markets"][0], policy["site"]
    office = policy.get("eeas_office", OFFICES[code])
    for path in index_paths(base, office[0]):
        url = HOST + path
        try:
            notice = page(url)
            job = detail(notice, code, url, time.time(), office=office)
            if job:
                form = job.pop("form_url", None)
                if form and not paced_read(form, current_traineeship_form):
                    continue
        except PublisherHTTPError as error:
            if error.status in (404, 410) or (code == "GN" and error.status in (301, 302, 303, 307, 308)):
                continue  # A withdrawn or rerouted Guinea application cannot qualify the market.
            raise
        if job:
            yield job


# Delegations with their own catalogue entry keep their reviewed rules; discovery leaves them alone.
EXCLUDED_NAMESPACES = {"un-geneva", "world-trade-organization-wto"}
FORGET_AFTER = 120 * 24 * 60 * 60
SITE_LINK = re.compile(r"^/vacancies/site/(\d+)_en$")


def configured_namespaces():
    names = {office[0] for office in OFFICES.values()} | EXCLUDED_NAMESPACES
    for policy in CATALOG.values():
        if policy.get("collector") == "eeas" and not policy.get("eeas_discovery"):
            names.add(policy.get("eeas_office", OFFICES.get(policy["markets"][0], ("",)))[0])
    return names


def namespace_words(namespace):
    return r"[\s-]+".join(map(re.escape, namespace.split("-")))


def office_code(namespace):
    from utils.feed_common import country_code
    return country_code(namespace.replace("-", " "))


def country_from_location(location):
    from utils.feed_common import country_code
    if not location:
        return None
    return country_code(location) or country_code(location.rsplit(",", 1)[-1].strip())


def earliest_zone(code, day):
    """The country's timezone whose midnight comes first, so a date-only deadline never runs late."""
    zones = []
    try:
        with open("/usr/share/zoneinfo/zone.tab", encoding="utf-8") as table:
            zones = [line.rstrip("\n").split("\t")[2] for line in table
                     if not line.startswith("#") and line.split("\t")[0] == code]
    except (OSError, IndexError):
        zones = []
    if not zones:
        return "Pacific/Kiritimati"  # UTC+14: the earliest midnight anywhere.
    return max(zones, key=lambda name: day.replace(tzinfo=ZoneInfo(name)).utcoffset())


def discovered_detail(soup, namespace, url, now):
    """Generic rules for a delegation without a reviewed entry: the notice must show where the job is."""
    article = soup.select_one("article.node--type-vacancy.node--view-mode-full")
    key = next((c.removeprefix("page-node-") for c in soup.body.get("class", []) if re.fullmatch(r"page-node-\d+", c)), None) if soup.body else None
    canonical = soup.select_one('link[rel="canonical"][href]')
    original = urlsplit(canonical["href"]) if canonical else None
    if (not article or not key or not original or original.netloc != urlsplit(HOST).netloc or
            original.path.removesuffix("_en") != urlsplit(url).path.removesuffix("_en")):
        raise ValueError("Missing original EEAS vacancy")
    if not urlsplit(url).path.startswith("/delegations/" + namespace + "/"):
        return None
    status = article.select_one("span.vacancy")
    if not status or not STATUS.intersection(status.get("class", [])):
        return None
    category, title = plain(article.select_one(CATEGORY)), plain(article.select_one("h1"))
    notice = plain(article)
    if not title or restricted(notice):
        return None
    heading = re.sub(r"^eeas vacancy:\s*", "", title.casefold())
    funded = category == "Trainee" and "traineeship" in heading and "monthly grant" in notice.casefold()
    if category != "Local Agent" and not funded:
        return None
    # The host office must be named, so a regional or headquarters post is never placed here.
    host = re.search(r"\b(?:EU|European Union) Delegation (?:to|in) (?:the )?" + namespace_words(namespace) + r"\b",
                     title + " " + notice, re.I)
    if not host or re.search(r"\bLOCATION\s*:", notice, re.I):
        return None
    location = plain(article.select_one(".field--name-field-location-text .field__item"))
    named = country_from_location(location)
    expected = office_code(namespace)
    if location and not named:
        return None  # A city alone cannot be checked against the delegation's country.
    code = named or expected
    if not code or code not in COUNTRIES or (expected and named and named != expected):
        return None
    country = COUNTRIES[code].name
    parts = [p.strip() for p in location.split(",")]
    region = parts[0] if len(parts) == 2 and country_from_location(parts[1]) == code else ""
    date_tag = article.select_one(".field--name-field-deadline time[datetime]")
    if not date_tag:
        return None
    zone = earliest_zone(code, datetime.strptime(plain(date_tag), "%d.%m.%Y"))
    until = closing_time(article, code, zone)
    if not until or until <= now:
        return None
    return dict(id=key, title=title, company="European External Action Service", country=country,
                region=region, expires_at=until, apply_url=url)


def site_of(notice):
    for link in notice.select("a[href]"):
        found = SITE_LINK.match(urlsplit(urljoin(HOST, link["href"])).path)
        if found and urlsplit(urljoin(HOST, link["href"])).netloc == urlsplit(HOST).netloc:
            return int(found[1])
    return None


def discovered_delegations(source):
    """Watch every delegation that has advertised a local post, without a release per office."""
    from extensions import db
    from models import EeasOffice

    policy = CATALOG[source]
    now = int(time.time())
    skip = configured_namespaces()
    offices = {row.slug: row for row in db.session.scalars(db.select(EeasOffice))}
    for slug, site in policy.get("eeas_seed_sites", {}).items():
        if slug not in skip and slug not in offices:
            offices[slug] = EeasOffice(slug=slug, site=site, last_qualified=now)
            db.session.add(offices[slug])
    notices = {}
    # The EEAS-wide list serves its newest notices on one page and ignores its own pager.
    # Offices found there stay watched through their own paginated index afterwards.
    for path in index_paths(policy["site"], first_page_only=True):
        namespace = path.split("/")[2]
        if namespace in skip or namespace in offices:
            continue
        url = HOST + path
        try:
            notice = page(url)
        except PublisherHTTPError as error:
            if error.status in (404, 410):
                continue
            raise
        notices[url] = notice
        site = site_of(notice)
        if site and discovered_detail(notice, namespace, url, now):
            offices[namespace] = EeasOffice(slug=namespace, site=site, last_qualified=now)
            db.session.add(offices[namespace])
    jobs = []
    for slug, office in sorted(offices.items()):
        if slug in skip:
            continue
        found = False
        for path in index_paths(f"{HOST}/vacancies/site/{office.site}_en", slug):
            url = HOST + path
            try:
                notice = notices.get(url) or page(url)
            except PublisherHTTPError as error:
                if error.status in (404, 410):
                    continue
                raise
            job = discovered_detail(notice, slug, url, time.time())
            if job:
                found = True
                jobs.append(job)
        if found:
            office.last_qualified = now
        elif office.last_qualified < now - FORGET_AFTER and slug not in policy.get("eeas_seed_sites", {}):
            db.session.delete(office)
    db.session.commit()
    yield from jobs
