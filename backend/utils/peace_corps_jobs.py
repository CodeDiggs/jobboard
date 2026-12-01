"""Paid locally recruited Peace Corps positions on individual country offices' sites."""
import re
import time
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from utils.countries import COUNTRIES
from utils.feed_common import public_url
from utils.notice_documents import page, pdf_text, plain, restricted, section_after
from utils.source_policy import CATALOG

DAY = r"([A-Za-z]+ \d{1,2}, \d{4})"
FILES = {"files.peacecorps.gov"}


def day(value, zone):
    return datetime.strptime(value, "%B %d, %Y").replace(tzinfo=ZoneInfo(zone))


def tanzania(section, site, now):
    for heading in section.find_all("h2"):
        ref = re.match(r"REF NO:\s*(PC \d+[-/]\d+)", plain(heading), re.I)
        if not ref:
            continue
        nodes = section_after(heading, lambda n: n.name in ("h1", "h2"))
        text = " ".join(map(plain, nodes))
        title = next((plain(n)[9:].strip() for n in nodes if plain(n).startswith("POSITION:")), "")
        opens = re.search(r"OPENING DATE\s*:\s*" + DAY, text, re.I)
        closes = re.search(r"CLOSING DATE\s*:\s*" + DAY + r"\s*\((\d{1,2}):(\d{2})\s*([ap]m)? Tanzania Time\)", text, re.I)
        link = next((a for n in nodes for a in n.select("a[href]") if plain(a).lower().startswith("full advert")), None)
        if not all((opens, closes, title, link)):
            raise ValueError("Incomplete Tanzanian employment notice")
        url = public_url(link["href"], FILES)
        if not url or not re.search(r"to be based at Peace Corps.{1,4} office in Oysterbay,?\s*Dar es Salaam", text, re.I):
            continue
        hour, minute = int(closes[2]), int(closes[3])
        if closes[4] and hour <= 12:
            hour = hour % 12 + (12 if closes[4].lower() == "pm" else 0)
        until = day(closes[1], "Africa/Dar_es_Salaam").replace(hour=hour, minute=minute)
        if day(opens[1], "Africa/Dar_es_Salaam").timestamp() <= now < until.timestamp() and not restricted(text):
            yield ref[1], title, "Dar es Salaam", url, int(until.timestamp())


def senegal(section, site, now):
    for heading in section.find_all("h2"):
        text = plain(heading)
        if not text.upper().startswith("POSITION ANNOUNCEMENT:"):
            continue
        nodes = section_after(heading, lambda n: n.name in ("h1", "h2"))
        body = " ".join(map(plain, nodes))
        deadline = re.search(r"Deadline\s*:\s*" + DAY, body, re.I)
        if not deadline:
            raise ValueError("Senegal vacancy date missing")
        if not re.search(r"position is based in Dakar, Senegal", body, re.I) or restricted(body):
            continue
        advert = next((a for n in nodes for a in n.select("a[href]") if "advert" in plain(a).lower()
                       and public_url(a["href"], FILES)), None)
        if advert:
            until = int(day(deadline[1], "Africa/Dakar").timestamp())
            if until > now:
                yield urlsplit(advert["href"]).path, text.split(":", 1)[1].strip(), "Dakar", site, until


def cameroon(section, site, now):
    heading = next((h for h in section.find_all("h2") if plain(h).upper() == "JOB ANNOUNCEMENTS"), None)
    if not heading:
        return
    nodes = section_after(heading, lambda n: n.name in ("h1", "h2"))
    for node in nodes:
        for a in node.select("a[href]"):
            url = public_url(a["href"], FILES)
            if not url or not re.fullmatch(r"/documents/SOW_[\w.-]+\.pdf", urlsplit(url).path, re.I):
                continue
            text = " ".join(pdf_text(url).split())
            if not re.search(r"Peace Corps Cameroon Personal Service Contract", text, re.I) or restricted(text):
                continue
            title = re.search(r"\bPosition\s*:\s*(.+?)\s+Supervisor\s*:", text, re.I)
            opens = re.search(r"Application opens\s*:\s*" + DAY, text, re.I)
            closes = re.search(r"Application closes\s*:\s*" + DAY, text, re.I)
            location = re.search(r"Location\s*:\s*(.{0,200}?)(?:application opens|\.)", text, re.I)
            if not all((title, opens, closes, location)):
                raise ValueError("Incomplete Cameroon contract notice")
            if not re.search(r"\bin Cameroon\b", location[1], re.I):
                continue
            until = int(day(closes[1], "Africa/Douala").timestamp())
            if day(opens[1], "Africa/Douala").timestamp() <= now < until:
                # The contract specifies a workplace in Cameroon. The town is assigned later.
                yield urlsplit(url).path, title[1], "", url, until


def fetch_peace_corps(source):
    info = CATALOG[source]
    code, site = info["markets"][0], info["site"]
    country = COUNTRIES[code].name
    soup = page(site)
    heading = soup.select_one("main h1")
    if not heading or plain(heading) != f"Contracts and Vacancies for {country}":
        raise ValueError("Unrecognized Peace Corps country recruitment page")
    section = heading.parent
    if not section.find("h2") and not re.search(r"no (?:current |open |available )?(?:vacanc|contract|job|position|opportunit)", plain(section), re.I):
        raise ValueError("Peace Corps vacancy area is missing")
    reader = {"TZ": tanzania, "SN": senegal, "CM": cameroon}[code]
    for ref, title, city, url, until in reader(section, site, time.time()):
        yield dict(id=ref, title=title, company=f"Peace Corps {country}", country=country, region=city, apply_url=url, expires_at=until)
