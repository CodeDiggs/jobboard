"""European Commission contract-agent notices at the EU delegation in Armenia."""
import re
import time
from datetime import datetime
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

from utils.notice_documents import page, plain, restricted, section_after
from utils.source_policy import CATALOG

DELEGATIONS = "Contract Agent Vacancies - Delegations"
HEADQUARTERS = "Contract Agent Vacancies - Headquarters"
EMPTY = "No available vacancies for the time being."


def vacancy(table, site, now):
    fields = {}
    for row in table.select("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) != 2 or plain(cells[0]) in fields:
            raise ValueError("Unrecognized DG ENEST vacancy table")
        fields[plain(cells[0])] = cells[1]

    entity = fields["ENTITY"]
    if (not re.search(r"\bENEST\.[\w.]+\.DEL\.Armenia\.\d+\b", plain(entity), re.I)
            or not any(line.casefold() == "armenia, yerevan" for line in entity.stripped_strings)):
        return None
    if restricted(plain(table)) or re.search(r"\b(?:withdrawn|cancelled|canceled|vacancy closed|applications closed)\b",
                                              plain(table), re.I):
        return None
    title = plain(fields["TITLE"])
    instructions = plain(fields["CONTACT"]).casefold()
    mailbox = fields["CONTACT"].select_one("a[href^='mailto:delegation-armenia-'][href$='@eeas.europa.eu' i]")
    if not mailbox:
        mailbox = any(plain(span.select_one(".u")).casefold().startswith("delegation-armenia-")
                      and plain(span.select_one(".d")).casefold().replace("[dot]", ".").replace(" ", "") == "eeas.europa.eu"
                      for span in fields["CONTACT"].select("span.spamspan"))
    if not title or not mailbox or not all(word in instructions for word in ("application", "cv", "motivation letter")):
        return None
    link = fields["VACANCY NOTICE / JOB DESCRIPTION"].select_one("a[href]")
    number = plain(link)
    if not re.fullmatch(r"[0-9]{5,7}", number):
        raise ValueError("Missing DG ENEST post number")
    document = urlsplit(urljoin(site, link["href"]))
    if (document.scheme != "https" or document.netloc != urlsplit(site).netloc
            or not document.path.startswith("/document/download/")):
        return None
    # The notice gives a date without an hour. Stop at the start of that local date.
    closes = datetime.strptime(plain(fields["DEADLINE"]), "%d %B %Y").replace(tzinfo=ZoneInfo("Asia/Yerevan"))
    if closes.timestamp() <= now:
        return None
    # The job description PDF omits the application instructions. Link to the post
    # number on the Commission's own application page, alongside the recipient and deadline.
    return {"id": number, "title": title, "company": "European Commission · EU Delegation to Armenia",
            "country": "Armenia", "region": "Yerevan", "expires_at": int(closes.timestamp()),
            "apply_url": f"{site}#:~:text={number}"}


def fetch_enest(source):
    policy = CATALOG[source]
    site = policy["site"]
    soup = page(site)
    main = soup.select_one("main")
    canonical = soup.select_one('link[rel="canonical"][href]')
    if not main or not canonical or canonical["href"] != site or not soup.find("a", href=policy["terms"]):
        raise ValueError("Unrecognized DG ENEST source or reuse notice")
    heading = next((h for h in main.select("h3") if plain(h) == DELEGATIONS), None)
    following = heading.find_next_sibling(["h2", "h3"]) if heading else None
    if not following or plain(following) != HEADQUARTERS:
        raise ValueError("Could not identify the complete delegations section")
    section = section_after(heading, lambda tag: tag == following)
    tables = [table for part in section for table in ([part] if part.name == "table" else part.select("table"))]
    if not tables and not any(plain(part) == EMPTY for part in section):
        raise ValueError("DG ENEST did not confirm a complete vacancy edition")
    now = time.time()
    seen = set()
    for table in tables:
        job = vacancy(table, site, now)
        if job:
            if job["id"] in seen:
                raise ValueError("Duplicate DG ENEST post number")
            seen.add(job["id"])
            yield job
