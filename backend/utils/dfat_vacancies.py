"""Local diplomatic mission recruitment published by Australia's foreign ministry."""
import re
import time
from datetime import datetime
from urllib.parse import parse_qs, urljoin, urlsplit
from uuid import UUID
from zoneinfo import ZoneInfo

from requests.utils import requote_uri

from utils.countries import COUNTRIES
from utils.feed_common import public_url
from utils.notice_documents import page, pdf_text, plain, restricted, section_after
from utils.source_policy import CATALOG

TERMS = "https://www.dfat.gov.au/about-us/about-this-website/copyright"
DEPARTMENT = "Department of Foreign Affairs and Trade"
HCM = "https://hcmc.consulate.gov.au/hchi/Careers.html"


def local_time(value, pattern, zone):
    return int(datetime.strptime(value, pattern).replace(tzinfo=ZoneInfo(zone)).timestamp())


def application(anchor):
    link = public_url(anchor.get("href"), {"dfatcareers.nga.net.au"}) if anchor else None
    if link:
        params = parse_qs(urlsplit(link).query)
        for k in ("jati", "jobid"):
            if k in params:
                return str(UUID(params[k][0])), link
    raise ValueError("Missing official DFAT application link")


def table_rows(soup, zone, city, *, reviewed=None, instructions_url=None):
    headings = {"Hanoi": "Status of current selection exercises", "Ho Chi Minh City": "Current Job Vacancies",
                "": "Current vacancies"}
    zone_name = {"Asia/Brunei": "Brunei", "Asia/Ho_Chi_Minh": "Vietnam"}[zone]
    clock_suffix = f" ({zone_name} Time)"
    for table in soup.find_all("table"):
        heading = table.find_previous(["h2","h3"])
        if plain(heading) != headings[city]:
            continue
        intro = [plain(p) for p in table.find_all_previous("p", limit=3)]
        if city and not any("selection exercises" in p and city in p for p in intro):
            raise ValueError("Embassy workplace is missing")
        rows = table.find_all("tr")
        if not rows or [plain(c) for c in rows[0].find_all(["td","th"])] != ["Closing date","Position title","Department","Status"]:
            raise ValueError("Unrecognized embassy vacancies table")
        for tr in rows[1:]:
            cells = tr.find_all(["td","th"])
            if not any(plain(c) for c in cells):
                continue
            if len(cells) != 4:
                raise ValueError("Malformed embassy vacancy")
            deadline, title, department, status = map(plain, cells)
            if department != DEPARTMENT or status.casefold() != "advertised":
                continue
            key, link = application(cells[1].find("a", href=True))
            timed = deadline.casefold().endswith(clock_suffix.casefold())
            stamp = deadline[:-len(clock_suffix)] if timed else deadline
            fmt = "%A, %d %B %Y %I:%M %p" if timed else "%A, %d %B %Y"
            closes = datetime.strptime(stamp, fmt).replace(tzinfo=ZoneInfo(zone))
            workplace = city
            review = reviewed.get(key) if reviewed else None
            if review and review["title"] == title:
                if not instructions_url:
                    continue
                verified = datetime.fromisoformat(review["closes_at"]).astimezone(closes.tzinfo)
                # Fill a missing clock only for the same day. Earlier published cutoffs still win.
                if not timed and closes.date() == verified.date():
                    closes = verified
                else:
                    closes = min(closes, verified)
                workplace = review["city"]
                link = instructions_url
            yield key, title, workplace, link, int(closes.timestamp())
        return
    raise ValueError("Missing local recruitment table")


def brunei(soup, info):
    vacancies = next((h for h in soup.find_all(["h2", "h3"]) if plain(h) == "Current vacancies"), None)
    if vacancies is None:
        raise ValueError("Missing Brunei recruitment section")
    section = section_after(vacancies, lambda n: n.name in ("h2", "h3"))
    if not any(n.name == "table" or n.find("table") for n in section) and re.search(
            r"\bno (?:current |open )?(?:job )?vacancies\b", " ".join(map(plain, section)), re.I):
        return
    guide = next((h for h in soup.find_all(["h2", "h3"]) if plain(h) == "Guidelines for applicants"), None)
    instructions = section_after(guide, lambda n: n.name in ("h2", "h3")) if guide else []
    has_portal = any("applications should be submitted through" in plain(p).casefold()
                     and any(plain(a).casefold() == "online portal" and public_url(a["href"], {"dfatcareers.nga.net.au"})
                             for a in p.select("a[href]")) for p in instructions)
    yield from table_rows(soup, "Asia/Brunei", "", reviewed=info.get("reviewed_notices"),
                          instructions_url=info["site"] if has_portal else None)


def singapore(soup, site):
    heading = next((e for e in soup.find_all("h3") if plain(e) == "Employment Opportunities - Locally Engaged Staff"), None)
    if not heading:
        raise ValueError("Missing local recruitment section")
    section = section_after(heading, lambda n: n.name == "h3")
    summary = re.search(r"positions? currently open for recruitment:\s*(\d+)", " ".join(map(plain, section)), re.I)
    # The mission leaves an empty heading in place when its advertised count is zero.
    titles = [n for n in section if n.name == "h2" and plain(n)]
    if not summary or len(titles) != int(summary[1]):
        raise ValueError("Incomplete Singapore vacancy list")
    for title in titles:
        body = section_after(title, lambda n: n.name in ("h2", "h3"))
        closing = re.search(r"by (\d{1,2}:\d\d, \d{1,2} [A-Za-z]+ \d{4}) \(Singapore Time\)", " ".join(map(plain, body)), re.I)
        link = next((a for n in body for a in n.select("a[href]") if "online job application" in plain(a).lower()), None)
        if not closing or not link:
            raise ValueError("Incomplete Singapore vacancy notice")
        try:
            key, _ = application(link)
        except ValueError:
            # Some notices link only to the general locally engaged staff list, which does not identify
            # the position. Withhold that notice and keep checking the others.
            continue
        yield key, plain(title), "Singapore", site, local_time(closing[1], "%H:%M, %d %B %Y", "Asia/Singapore")


def tonga(soup, site):
    heading = next((h for h in soup.find_all("h4") if "NUKU’ALOFA" in plain(h).upper()), None)
    if not heading:
        raise ValueError("Missing Nuku’alofa employment section")
    section = section_after(heading, lambda n: "temporary employment register" in plain(n).casefold())
    for n in section:
        title = re.search(r"High Commission in Nuku[’']alofa invites applications for the position of (.+?)\.(?: |$)", plain(n), re.I)
        if not title:
            continue
        block = section_after(n, lambda el: el.name in ("h2", "h3", "h4") or "temporary employment register" in plain(el).casefold()
                              or "invites applications for the position" in plain(el))
        detail = next((a for el in block for a in el.select("a[href]") if re.search(r'/files/nkfa/.*\bNK\d+|/files/nkfa/.*_NK\d+', a["href"], re.I)), None)
        deadline = re.search(r"closing date for receipt of applications is (\d{1,2}:\d{2}\s*[ap]m) on (\w+ \d{1,2} \w+ \d{4})",
                             " ".join(map(plain, block)), re.I)
        if detail and deadline:
            ref = re.search(r"NK\d+", detail["href"], re.I)[0]
            yield ref, title[1], "Nuku’alofa", site, local_time(deadline[1].replace(" ", "") + " " + deadline[2],
                                                              "%I:%M%p %A %d %B %Y", "Pacific/Tongatapu")


def pretoria(soup, site):
    heading = next((h for h in soup.find_all("h2") if plain(h) == "Current Vacancies"), None)
    if not heading:
        raise ValueError("Missing Pretoria vacancies section")
    for n in section_after(heading, lambda el: el.name == "h2"):
        if n.name != "h4":
            continue
        anchor = n.find("a", href=True)
        link = public_url(requote_uri(urljoin(site, anchor["href"])), {urlsplit(site).hostname}) if anchor else None
        if not link or not urlsplit(link).path.lower().endswith(".pdf"):
            continue
        text = " ".join(pdf_text(link).split())
        closes = re.search(r"(\d{1,2}[:.]\d\d)\s*([ap]m)?\s*(?:\(?(?:local )?Pretoria time\)?)\s+on (\d{1,2} \w+ \d{4})", text, re.I)
        if closes and "High Commission in Pretoria invites" in text and "locally engaged" in text and not restricted(text):
            clock = closes[1].replace(".", ":") + (closes[2] or "")
            expires = local_time(clock + " " + closes[3], ("%I:%M%p" if closes[2] else "%H:%M") + " %d %B %Y",
                                 "Africa/Johannesburg")
            yield urlsplit(link).path, plain(anchor), "Pretoria", link, expires


def nairobi(soup, site):
    main = soup.select_one("#main")
    if not main:
        raise ValueError("Missing Nairobi recruitment section")
    def is_notice(node):
        return node.name == "p" and plain(node).casefold().startswith("roles available:")

    notices = [p for p in main.find_all("p") if is_notice(p)]
    if not notices and not re.search(r"\b(?:no current (?:job )?vacancies|currently no (?:job )?vacancies)\b", plain(main), re.I):
        raise ValueError("Unrecognized Nairobi recruitment notice")
    for notice in notices:
        section = section_after(notice, is_notice)
        content = " ".join(map(plain, section))
        if restricted(content) or not re.search(r"at the Department of Home Affairs\b", content, re.I):
            continue
        fields = {}
        for block in section:
            for row in block.select("tr"):
                cells = row.find_all(["td", "th"], recursive=False)
                if len(cells) == 2:
                    fields[plain(cells[0]).rstrip(":").casefold()] = plain(cells[1])
        if not fields.get("place of work"):
            raise ValueError("Nairobi notice is missing a workplace")
        if fields["place of work"].casefold() != "australian high commission, nairobi, kenya":
            continue
        closing = re.search(r"closing date for applications is (?:\w+\s+)?(\d{1,2} \w+ \d{4}),?\s+"
                            r"(\d{1,2}[:.]\d\d)\s*([ap]m)\s*\(Nairobi Time\)", content, re.I)
        title = fields.get("position")
        if not title or not closing or "how to apply" not in content.casefold():
            raise ValueError("Incomplete Nairobi recruitment notice")
        deadline = local_time(f"{closing[1]} {closing[2].replace('.', ':')}{closing[3]}",
                              "%d %B %Y %I:%M%p", "Africa/Nairobi")
        key = re.sub(r"\W+", "-", title.casefold()).strip("-")
        yield key, title, "Nairobi", site, deadline


def fetch_dfat(source):
    info = CATALOG[source]
    code, site = info["markets"][0], info["site"]
    country = COUNTRIES[code].name
    for url in ([site, HCM] if code == "VN" else [site]):
        soup = page(url)
        if not soup.select_one(f'a[href="{TERMS}"]'):
            raise ValueError("Mission page does not identify the reviewed reuse terms")
        if code == "VN":
            rows = table_rows(soup, "Asia/Ho_Chi_Minh", "Ho Chi Minh City" if url == HCM else "Hanoi")
        elif code == "BN":
            rows = brunei(soup, info)
        else:
            rows = {"KE": nairobi, "SG": singapore, "TO": tonga, "ZA": pretoria}[code](soup, site)
        for key, title, city, link, closes in rows:
            if title and closes > time.time():
                yield dict(id=key, title=title, company=info.get("employer", DEPARTMENT),
                           country=country, region=city, apply_url=link, expires_at=closes)
