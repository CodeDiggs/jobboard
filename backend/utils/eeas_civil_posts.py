"""Selected civilian contract posts from current EEAS calls and their original rosters."""
import re
import time
from datetime import datetime
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

from utils import eeas_delegations as eeas
from utils.feed_common import PublisherHTTPError
from utils.notice_documents import pdf_text, plain, restricted
from utils.source_policy import CATALOG

SOURCE = "eeascivilposts"
MISSIONS = {
    "EUAM RCA": ("Central African Republic", "Bangui", "CA"),
    "EUCAP Sahel Mali": ("Mali", "Bamako", "MA"),
}
# Only reviewed civilian occupations with a directly open contract column.
OCCUPATIONS = {"Finance Officer", "Procurement Officer", "Legal Adviser", "Nurse",
               "Medical Adviser", "Human Resources Officer"}
DATE = r"\d{1,2} [A-Za-z]+ \d{4}"
TIME = r"\d{2}:\d{2}"
GOALKEEPER = "https://goalkeeper.eeas.europa.eu/registrar/web"
ROW = re.compile(r"^(CA|MA)\s+(\d{2,3})\s+(.+?)\s+(Bangui|Bamako)\s+"
                 r"(ASAP|\d{1,2} [A-Za-z]+ \d{4})\s+(YES|-)\s+(?:YES|-)$")
CLOSED = re.compile(r"\b(?:withdrawn|cancelled|canceled|applications (?:are )?closed)\b", re.I)


def contracted_posts(document, mission, deadline):
    country, city, prefix = MISSIONS[mission]
    compact = " ".join(document.split())
    if restricted(compact):
        return
    if (not re.search(r"\b" + re.escape(mission) + r"\s+\d+-\d{4} Call for Contributions\b", compact)
            or "Post Ref.: Post Title: Location: Availability: Open to Contracted Applications" not in compact
            or "Third States" not in compact
            or "citizenship of an EU Member State applying under Contracted Employment Regime" not in compact
            or GOALKEEPER not in compact):
        raise ValueError("Unrecognized mission roster or contracted eligibility")
    cutoff = re.search(r"Deadline for Applications\s*\|\s*[A-Za-z]+,\s*(" + DATE + r"),\s*(" + TIME
                       + r")\s*(CEST|CET)\b", compact, re.I)
    if not cutoff:
        raise ValueError("Missing mission roster deadline")
    annex_time = datetime.strptime(f"{cutoff[1]} {cutoff[2]}", "%d %B %Y %H:%M")
    if annex_time != deadline.replace(tzinfo=None) or cutoff[3] != deadline.tzname():
        raise ValueError("The annex and notice disagree on the application deadline")
    withdrawn = {ref.upper() for ref in re.findall(r"\b((?:CA|MA)\s+\d{2,3})\s*[:–—-]?\s*(?:(?:has been|is)\s+)?"
                               r"(?:withdrawn|cancelled|canceled)\b", compact, re.I)}
    roster = re.split(r"Deadline for Applications", document, maxsplit=1, flags=re.I)[0]
    for line in roster.splitlines():
        row = ROW.fullmatch(" ".join(line.split()))
        if row and row[1] == prefix and row[3] in OCCUPATIONS and row[4] == city and row[6] == "YES":
            reference = f"{row[1]} {row[2]}"
            if reference not in withdrawn:
                yield reference, row[3], country, city, row[5]


def registration_link(link):
    url = plain(link)
    if not re.fullmatch(re.escape(GOALKEEPER) + r"/DPA/\d+/details\.do", url):
        return False
    target = link["href"]
    return target == url or target.startswith("https://urldefense.com/v3/__" + url.replace("https://", "https:/") + "__;")


def call_jobs(url, mission, now):
    page = eeas.page(url)
    article = page.select_one("article.node--type-vacancy.node--view-mode-full")
    canonical = page.select_one('link[rel="canonical"][href]')
    node = next((c[10:] for c in (page.body.get("class", []) if page.body else [])
                 if re.fullmatch(r"page-node-\d+", c)), None)
    if not article or not node or not canonical or canonical["href"].removesuffix("_en") != url.removesuffix("_en"):
        raise ValueError("Missing original EEAS mission notice")
    status = article.select_one("span.vacancy")
    if not status:
        raise ValueError("Missing mission notice status")
    if not eeas.STATUS.intersection(status.get("class", [])):
        return
    title = plain(article.select_one("h1"))
    body = article.select_one(".field--name-field-text")
    instructions = plain(body)
    if (mission.casefold() not in title.casefold() or plain(article.select_one(eeas.CATEGORY)) != "CSDP Mission post"
            or CLOSED.search(title + " " + instructions) or restricted(instructions)):
        return
    if not body or not any(registration_link(link) for link in body.select("a[href]")):
        return
    clock = re.search(r"deadline for applications:\s*(" + DATE + r") at (" + TIME + r") \(Brussels time\)",
                      plain(article), re.I)
    if not clock:
        raise ValueError("Missing Brussels closing time")
    deadline = datetime.strptime(" ".join(clock.groups()), "%d %B %Y %H:%M").replace(tzinfo=ZoneInfo("Europe/Brussels"))
    if deadline.timestamp() <= now:
        return
    annexes = [urljoin(url, a["href"]) for a in body.select("a[href]")
               if re.match(r"Annex\s+1\b", plain(a), re.I)]
    if len(annexes) != 1:
        raise ValueError("Missing or ambiguous mission roster")
    target = urlsplit(annexes[0])
    if (target.scheme != "https" or target.netloc != urlsplit(eeas.HOST).netloc or
            not target.path.startswith("/sites/default/files/") or not target.path.lower().endswith(".pdf")):
        return
    document = eeas.paced_read(annexes[0], lambda address: pdf_text(address, max_pages=3))
    for reference, role, country, city, availability in contracted_posts(document, mission, deadline):
        start = "as soon as possible" if availability == "ASAP" else availability
        yield {"id": f"{node}-{reference.replace(' ', '')}", "title": role, "company": mission,
               "country": country, "region": city, "expires_at": int(deadline.timestamp()), "apply_url": url,
               "support_facts": ["eu-citizens"],
               "description": f"Post {reference}. The advertised start is {start}. EU citizens can apply directly for "
                              "contracted employment through EEAS Goalkeeper. See the original call for requirements."}


def fetch_civil_posts():
    site = CATALOG[SOURCE]["site"]
    index = eeas.page(site)
    results = index.select_one(".view-filterpage-vacancies")
    if not results or plain(index.select_one("h1")) != "Vacancies":
        raise ValueError("Unrecognized EEAS current vacancies page")
    cards = results.select(".node--type-vacancy")
    if not cards and not results.select_one(".view-empty"):
        raise ValueError("EEAS did not confirm an empty vacancy list")
    for card in cards:
        link = card.select_one("h3.card-title a[href]")
        status = card.select_one("span.vacancy")
        if not link or not status:
            raise ValueError("Incomplete EEAS vacancy card")
        if not eeas.STATUS.intersection(status.get("class", [])) or plain(card.select_one(eeas.CATEGORY)) != "CSDP Mission post":
            continue
        title = plain(link).casefold()
        mission = next((m for m in MISSIONS if m.casefold() in title), None)
        if not mission or "call for contributions" not in title or not re.fullmatch(r"/eeas/[\w%-]+_en", link["href"]):
            continue
        try:
            yield from call_jobs(eeas.HOST + link["href"], mission, time.time())
        except PublisherHTTPError as error:
            if error.status not in (404, 410):
                raise
