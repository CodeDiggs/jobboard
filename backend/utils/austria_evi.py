"""Austrian federal job notices (Stellenausschreibungen) from evi.gv.at, the federal notice platform.

Federal employers must publish their vacancy notices on EVI (Ausschreibungsgesetz 1989). Official notices
(Bekanntmachungen) are free works under § 7 of the Austrian Copyright Act; EVI's own terms say nothing about
reuse, so the owner chose this basis knowing no lawyer has confirmed it. Only a few facts are kept: the title,
the hiring authority, the federal state of the workplace, the closing time and the link to the original.

The notice sitemap lists every notice. Each notice page is read one at a time with a pause, and its
schema.org JobPosting supplies the facts. A notice is kept only while it is open and only when it admits
anyone with unrestricted access to the Austrian labour market; notices limited to Austrian or EU/EEA
nationals, and notices that state no rule, are left out. Any failure stops the import, so the last
complete snapshot stays in place.
"""
import html
import json
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from utils.feed_common import PublisherHTTPError, fetch_response

SITE = "https://www.evi.gv.at"
SITEMAP = f"{SITE}/sitemap-stellenausschreibungen.xml"
NOTICE = re.compile(re.escape(SITE) + r"/b/jb/([a-z0-9]{3}-[a-z0-9]{3})")
ZONE = ZoneInfo("Europe/Vienna")
PAUSE_SECONDS = 2
MAX_NOTICES = 1500
OPEN_TO_WORKERS = re.compile(
    r"(?:unbeschränkte[nr]?|uneingeschränkte[nr]?)\s+Zugang\s+zum\s+(?:österreichischen\s+)?Arbeitsmarkt", re.I)
DESCRIPTION = ("Official Austrian federal job notice. Applicants need Austrian citizenship or unrestricted access "
               "to the Austrian labour market. Read the full notice and apply through the original.")

STATES = ("Wien", "Niederösterreich", "Oberösterreich", "Steiermark", "Tirol", "Kärnten", "Salzburg",
          "Vorarlberg", "Burgenland")
# Towns named as workplaces in federal notices. A name is listed only where it means one place.
TOWNS = {
    "Niederösterreich": ("St. Pölten", "Krems", "Krems an der Donau", "Wiener Neustadt", "Baden", "Mödling",
                         "Klosterneuburg", "Tulln", "Horn", "Zwettl", "Korneuburg", "Mistelbach", "Hollabrunn",
                         "Gänserndorf", "Bruck an der Leitha", "Amstetten", "Melk", "Scheibbs", "Lilienfeld",
                         "Neunkirchen", "Gmünd", "Waidhofen an der Thaya", "Waidhofen/Ybbs", "Waidhofen an der Ybbs",
                         "Wieselburg", "Göllersdorf", "Gerasdorf", "Schwechat", "Stockerau", "Perchtoldsdorf"),
    "Oberösterreich": ("Linz", "Wels", "Steyr", "Gmunden", "Vöcklabruck", "Ried im Innkreis", "Braunau",
                       "Braunau am Inn", "Schärding", "Grieskirchen", "Eferding", "Freistadt", "Perg", "Rohrbach",
                       "Kirchdorf an der Krems", "Garsten", "Mondsee", "St. Florian", "Bad Ischl", "Traun", "Leonding",
                       "Enns", "Urfahr"),
    "Steiermark": ("Graz", "Leoben", "Bruck an der Mur", "Kapfenberg", "Judenburg", "Knittelfeld", "Liezen",
                   "Hartberg", "Weiz", "Feldbach", "Leibnitz", "Deutschlandsberg", "Voitsberg", "Murau",
                   "Gleisdorf", "Obersteiermark", "Oststeiermark", "Weststeiermark", "Südsteiermark",
                   "Steirischer Zentralraum"),
    "Tirol": ("Innsbruck", "Hall in Tirol", "Kufstein", "Kitzbühel", "Schwaz", "Wörgl", "Lienz", "Imst",
              "Landeck", "Reutte", "Telfs"),
    "Kärnten": ("Klagenfurt", "Klagenfurt am Wörthersee", "Klagenfurt-Wölfnitz", "Villach", "Wolfsberg",
                "Spittal an der Drau", "St. Veit an der Glan", "Feldkirchen in Kärnten", "Völkermarkt"),
    "Salzburg": ("Hallein", "Zell am See", "St. Johann im Pongau", "Tamsweg", "Radstadt", "Elixhausen",
                 "Bischofshofen", "Saalfelden"),
    "Vorarlberg": ("Bregenz", "Dornbirn", "Feldkirch", "Bludenz", "Hohenems"),
    "Burgenland": ("Eisenstadt", "Oberwart", "Güssing", "Mattersburg", "Neusiedl am See", "Oberpullendorf",
                   "Jennersdorf"),
}
PLACE_STATE = {name.casefold(): state for state, names in TOWNS.items() for name in names}
PLACE_STATE.update({state.casefold(): state for state in STATES})
PLACE_STATE.update({"wiener": "Wien", "steirischer": "Steiermark", "ph tirol": "Tirol", "hofburg innsbruck": "Tirol"})
SEPARATORS = re.compile(r",|;|/(?!Ybbs)|\bund\b|\boder\b|\bsowie\b", re.I)


def notice_urls(markup):
    text = markup.decode("utf-8-sig") if isinstance(markup, bytes) else markup
    if "<urlset" not in text:
        raise ValueError("Unrecognized EVI notice sitemap")
    urls = []
    for found in re.findall(r"<loc>\s*([^<]*?)\s*</loc>", text):
        url = html.unescape(found)
        if not NOTICE.fullmatch(url):
            raise ValueError("Unexpected EVI notice address")
        if url not in urls:
            urls.append(url)
    return urls


def _part_state(part):
    text = re.sub(r"\(.*?\)", " ", part)
    text = re.sub(r"\b\d{4}\b", " ", text)
    text = re.sub(r"\b(?:Raum|Bildungsregion|Hochschulstandort|Sprengel des|im Bereich)\b", " ", text, flags=re.I)
    text = " ".join(text.split()).strip(" .-").casefold()
    if not text:
        return None, True
    if text in PLACE_STATE:
        return PLACE_STATE[text], True
    hits = {state for name, state in PLACE_STATE.items() if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", text)}
    if len(hits) == 1:
        return hits.pop(), True
    return None, False


def federal_state(address):
    """Return the one federal state named by a workplace text, or "" when it names several or an unknown place."""
    if not isinstance(address, str):
        return ""
    states = set()
    for part in SEPARATORS.split(address):
        if not part.strip():
            continue
        state, known = _part_state(part)
        if not known:
            # A street address names one town; an unknown part elsewhere could be anywhere.
            if re.search(r"\d", part) and len(states) <= 1:
                continue
            return ""
        if state:
            states.add(state)
    return states.pop() if len(states) == 1 else ""


def _posting(markup):
    soup = BeautifulSoup(markup, "html.parser")
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("@type") == "JobPosting":
            return data
    return None


def parse_notice(markup, now):
    """Return a listing for an open notice that admits anyone with access to the labour market, or None."""
    posting = _posting(markup)
    if posting is None:
        raise ValueError("EVI notice without job data")
    title = " ".join(str(posting.get("title") or "").split())
    company = " ".join(str((posting.get("hiringOrganization") or {}).get("name") or "").split())
    requirements = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(posting.get("description") or ""))).split())
    try:
        closes = datetime.strptime(str(posting.get("validThrough") or ""), "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    expires = int(closes.replace(tzinfo=ZONE).timestamp())
    if not title or not company or expires <= now or not OPEN_TO_WORKERS.search(requirements):
        return None
    location = posting.get("jobLocation") or {}
    country = ((location.get("containedInPlace") or {}).get("address") or {}).get("addressCountry")
    if country not in (None, "AT"):
        return None
    return {"title": title, "company": company, "country": "Austria",
            "region": federal_state(location.get("address")), "expires_at": expires, "description": DESCRIPTION}


def fetch_austria_evi(fetch=fetch_response, pause=None):
    pause = pause or time.sleep
    now = time.time()
    with fetch(SITEMAP) as response:
        urls = notice_urls(response.content)
    if not urls:
        raise ValueError("EVI notice sitemap is empty")
    if len(urls) > MAX_NOTICES:
        raise ValueError("EVI notice sitemap is longer than expected")
    for url in urls:
        pause(PAUSE_SECONDS)
        try:
            with fetch(url) as response:
                row = parse_notice(response.content, now)
        except PublisherHTTPError as error:
            # A notice withdrawn between the sitemap and its page is simply gone.
            if error.status in (404, 410):
                continue
            raise
        if row:
            yield {"id": NOTICE.fullmatch(url)[1], **row, "apply_url": url}
