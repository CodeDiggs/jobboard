"""Open vacancy notices registered with Japan's National Personnel Authority."""
import hashlib
import re
import unicodedata
from datetime import date, datetime
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from utils.feed_common import AGENT, end_of_day, fetch_response, public_url
from utils.locations import PREFECTURES

URL = "https://www.jinji.go.jp/saiyo/saiyo/sonota/koubo_joho.html"
PREF_NAMES = ("北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 "
              "新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 "
              "奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 "
              "長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県").split()
ZONE = ZoneInfo("Asia/Tokyo")
ERA_DATE = re.compile(r"令和(元|\d+)年\s*(\d+)月\s*(\d+)日")


def rows_in_table(table):
    """Expand row spans without treating embedded formatting tables as vacancies."""
    rows = [r for r in table.find_all("tr") if r.find_parent("table") is table]
    if not rows or "採用機関" not in rows[0].get_text() or "応募受付期間" not in rows[0].get_text():
        return
    carried = {}
    for tr in rows[1:]:
        cells = iter(tr.find_all(["th", "td"], recursive=False))
        slots = []
        for index in range(5):
            if index in carried:
                remaining, cell = carried.pop(index)
            else:
                cell = next(cells, None)
                # Some publishers put the final cell only in the second row
                # of a two-row notice. The preceding four cells carry forward.
                if cell is None and index == 4 and len(carried) == 4:
                    break
                if cell is None or int(cell.get("colspan", 1)) != 1:
                    raise ValueError("Changed NPA vacancy table layout")
                remaining = int(cell.get("rowspan", 1))
            if remaining > 1:
                carried[index] = (remaining - 1, cell)
            slots.append(cell)
        if next(cells, None) is not None:
            raise ValueError("Unexpected NPA vacancy column")
        if len(slots) == 5:
            yield slots
    if carried:
        raise ValueError("Incomplete NPA vacancy table")


def application_window(text, now):
    """Respect stated Japanese times. Retain the source wording for rolling calls."""
    value = unicodedata.normalize("NFKC", text)
    years = ERA_DATE.findall(value)
    if not years:
        return True, None
    # Some agencies publish multiple recruitment rounds in the same cell.
    # Do not advertise a closed round during the gap before the next one.
    if "から" in value:
        value = re.sub(r"(令和(?:元|\d+)年)(\d+月\d+日[^年]{0,18}?から)\s*(\d+月)", r"\1\2\1\3", value)
    windows = []
    start = None
    for match in ERA_DATE.finditer(value):
        y, m, d = match.groups()
        day = date(2018 + (1 if y == "元" else int(y)), int(m), int(d))
        suffix = value[match.end():]
        suffix = re.sub(r"^\s*\([^)]*\)\s*", "", suffix)
        if suffix.startswith("から"):
            start = day
        elif re.match(r"(?:\s*\d+時(?:\d+分)?)?\s*まで", suffix):
            hour = re.match(r"\s*(\d+)時(?:(\d+)分)?", suffix)
            stop = end_of_day(day, "Asia/Tokyo")
            if hour:
                stop = int(datetime(day.year, day.month, day.day, int(hour[1]), int(hour[2] or 0), tzinfo=ZONE).timestamp())
            windows.append((start, stop))
            start = None
    if windows:
        active = any((begin is None or begin <= now.date()) and now.timestamp() < stop for begin, stop in windows)
        # Use the active round's deadline so a gap stays hidden until reimport.
        ends = [stop for begin, stop in windows if (begin is None or begin <= now.date()) and now.timestamp() < stop]
        return active, min(ends) if ends else None
    return True, None


def parse_notices(html, now):
    soup = BeautifulSoup(html, "html.parser")
    count = 0
    for table in soup.select("table"):
        for agency, workplace, role, level, period in rows_in_table(table):
            count += 1
            link = role.select_one("a[href]")
            url = public_url(urljoin(URL, link["href"])) if link else None
            title = role.get_text(" ", strip=True).split("※")[0].strip()
            company, area = agency.get_text(" ", strip=True), workplace.get_text(" ", strip=True)
            if not title or not company:
                raise ValueError("Missing NPA vacancy title or agency")
            dates = period.get_text(" ", strip=True)
            active, stop = application_window(dates, now)
            if not active:
                continue
            regions = [PREFECTURES[f"JP-{i:02}"] for i, name in enumerate(PREF_NAMES, 1) if name in area]
            ref = hashlib.sha256("\n".join([url or "", company, title, area, level.get_text(" ", strip=True)]).encode()).hexdigest()
            yield {"id": ref, "title": title, "company": company, "country": "Japan",
                   "region": regions[0] if regions else "", "locations": [("Japan", r) for r in regions[1:]],
                   "apply_url": url, "expires_at": stop,
                   "description": "\n".join([area, level.get_text(" ", strip=True), dates])}
    if not count:
        raise ValueError("No recognized NPA vacancy tables")


# Reparse unchanged pages for Japanese application windows that open between editions.
_page_cache = None


def fetch_jinji():
    global _page_cache
    robots = RobotFileParser()
    with fetch_response("https://www.jinji.go.jp/robots.txt") as response:
        robots.parse(response.text.splitlines())
    if not robots.can_fetch(AGENT, URL):
        raise ValueError("NPA robots policy disallows this listing page")
    headers = {"User-Agent": AGENT}
    cached = _page_cache
    if cached and cached[0]:
        headers["If-None-Match"] = cached[0]
    with requests.get(URL, headers=headers, timeout=(12, 60), allow_redirects=False) as response:
        if response.status_code == 304 and cached:
            html = cached[1]
        elif response.status_code == 200:
            html = response.content
        else:
            raise ValueError(f"The Japan vacancy page returned HTTP {response.status_code}")
        yield from parse_notices(html, datetime.now(ZONE))
        if response.status_code == 200:
            _page_cache = response.headers.get("ETag"), html
