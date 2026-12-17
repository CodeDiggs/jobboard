"""Original-language ACER staff vacancies for the Slovenia website collection."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import re
from threading import Lock
import time
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

from babel.dates import format_datetime
from bs4 import BeautifulSoup
from flask import Blueprint, abort, current_app, request
import requests

from utils.feed_common import AGENT, public_url
from utils.notice_documents import plain
from utils.reader_pages import embedded_color_scheme
from utils.site_language import LANGUAGE_VARY, formatting_locale, reading_language, ui_text

acer = Blueprint("acer", __name__)
INDEX = "https://www.acer.europa.eu/the-agency/careers/vacancies"
TENANT = "iaaltu.fa.ocs.oraclecloud.eu"
REST = f"https://{TENANT}/hcmRestApi/resources/latest/"
CAREERS = "https://careers.acer.europa.eu/en/sites/CX_1/job/"
LOCAL_ZONE = ZoneInfo("Europe/Ljubljana")
INTERVAL = 15 * 60
RETRY = 60
_lock = Lock()


def get(url, **params):
    response = requests.get(url, headers={"User-Agent": AGENT}, params=params,
                            allow_redirects=False, timeout=(10, 18))
    if response.status_code != 200:
        response.close()
        raise ValueError(f"ACER returned HTTP {response.status_code}")
    return response


def posted_in_ljubljana():
    """An individual Oracle requisition can survive removal from the current search."""
    posted = set()
    offset = 0
    while True:
        with get(REST + "recruitingCEJobRequisitions",
                 finder=f"findReqs;siteNumber=CX_1,limit=25,offset={offset}",
                 expand="requisitionList", onlyData="true") as response:
            search = response.json()["items"][0]
        rows = search["requisitionList"]
        if search["SiteNumber"] != "CX_1" or search["Offset"] != offset:
            raise ValueError("Incomplete ACER recruitment search")
        posted.update(row["Id"] for row in rows if row.get("PrimaryLocationCountry") == "SI"
                      and row.get("PrimaryLocation") == "Ljubljana, Slovenia")
        offset += len(rows)
        if offset >= search["TotalJobsCount"]:
            return posted
        if not rows:
            raise ValueError("Incomplete ACER recruitment page")


def notices(page, posted):
    for block in page.select("main .paragraph--type--two-columns-block"):
        title = block.select_one(".field--name-ftb-html-text h2")
        content = plain(block)
        ref = re.search(r"\bReference:\s*(ACER/20\d\d/\d+)\b", content, re.I)
        closes = re.search(r"\bDeadline:\s*(\d{1,2} [A-Za-z]+ 20\d\d, \d\d?:\d\d) Ljubljana time\b", content, re.I)
        if not title or not ref or not closes or re.search(r"\b(?:withdrawn|cancelled|applications (?:are )?closed)\b", content, re.I):
            continue
        reference = ref[1].upper()
        job_id = reference.replace("/", "-")
        if job_id not in posted:
            continue
        links = {plain(a).lower(): urljoin(INDEX, a["href"]) for a in block.select("a[href]")}
        notice = public_url(links.get("selection notice"), {"acer.europa.eu", "www.acer.europa.eu"})
        apply = links.get("apply here")
        employer_url = CAREERS + job_id
        tenant_url = f"https://{TENANT}/hcmUI/CandidateExperience/en/sites/CX_1/jobs/preview/{job_id}"
        if not notice or not urlsplit(notice).path.lower().endswith(".pdf") or apply not in (employer_url, tenant_url):
            continue
        try:
            deadline = datetime.strptime(closes[1], "%d %B %Y, %H:%M").replace(tzinfo=LOCAL_ZONE)
        except ValueError:
            continue
        yield {"id": job_id, "reference": reference, "title": plain(title), "notice": notice,
               "apply": employer_url, "deadline": deadline}


def confirmed(job):
    with get(REST + "recruitingCEJobRequisitionDetails",
             finder=f"ById;Id={job['id']},siteNumber=CX_1", onlyData="true") as response:
        items = response.json()["items"]
    try:
        row, = items
        if (row["Id"] != job["id"] or row["RequisitionType"] != "Staff" or row["PrimaryLocationCountry"] != "SI"
                or row["PrimaryLocation"] != "Ljubljana, Slovenia"):
            return None
        deadline = datetime.fromisoformat(row["ExternalPostedEndDate"])
        if deadline.tzinfo is None:
            return None
        return {**job, "location": row["PrimaryLocation"], "deadline": min(job["deadline"], deadline)}
    except (ValueError, KeyError, TypeError):
        return None


def collect():
    with get(INDEX) as response:
        page = BeautifulSoup(response.content, "html.parser")
    if plain(page.select_one("main h1")).casefold() != "vacancies":
        raise ValueError("ACER vacancy directory unavailable")
    posted = posted_in_ljubljana()
    jobs = []
    incomplete = False
    with ThreadPoolExecutor(max_workers=3) as pool:
        checks = [pool.submit(confirmed, item) for item in notices(page, posted)]
        for check in checks:
            try:
                job = check.result()
            except (requests.RequestException, ValueError, KeyError, TypeError):
                incomplete = True
                continue
            if job:
                jobs.append(job)
    if incomplete and not jobs:
        raise ValueError("ACER staff requisitions unavailable")
    return sorted(jobs, key=lambda job: job["deadline"])


def snapshot(app):
    stamp, retry_at, jobs = app.extensions.get("acer_vacancies", (None, 0, None))
    if time.monotonic() < retry_at:
        return stamp, jobs
    if not _lock.acquire(blocking=False):
        return None, None
    try:
        stamp, retry_at, jobs = app.extensions.get("acer_vacancies", (None, 0, None))
        if time.monotonic() >= retry_at:
            try:
                jobs = collect()
                stamp = datetime.now(timezone.utc)
            except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
                app.logger.warning("ACER current vacancy list unavailable")
                stamp, jobs = None, None
            retry_at = time.monotonic() + (RETRY if jobs is None else INTERVAL)
            app.extensions["acer_vacancies"] = stamp, retry_at, jobs
        return stamp, jobs
    finally:
        _lock.release()


def has_current_jobs(app):
    _, valid_until, jobs = app.extensions.get("acer_vacancies", (None, 0, None))
    now = datetime.now(timezone.utc)
    return time.monotonic() < valid_until and any(job["deadline"] > now for job in jobs or ())


def run_loop(app):
    app.extensions["acer_background_refresh"] = True
    while True:
        snapshot(app)
        time.sleep(RETRY)


@acer.get("/boards/acer")
def vacancies():
    if current_app.config.get("PUBLIC_PREVIEW"):
        abort(404)
    if current_app.extensions.get("acer_background_refresh"):
        stamp, valid_until, jobs = current_app.extensions.get("acer_vacancies", (None, 0, None))
        if time.monotonic() >= valid_until:
            stamp, jobs = None, None
    else:
        stamp, jobs = snapshot(current_app)
    now = datetime.now(timezone.utc)
    language = reading_language(request.args.get("lang")).effective
    return current_app.jinja_env.get_template("acer.html").render(
        index=INDEX, accessed=stamp.strftime("%Y-%m") if stamp else "",
        jobs=[job for job in jobs or () if job["deadline"] > now], available=jobs is not None,
        language=language, theme=embedded_color_scheme(),
        format_deadline=lambda d: format_datetime(d, format="long", tzinfo=LOCAL_ZONE, locale=formatting_locale(language)),
        t=lambda key, **values: ui_text(language, key, **values),
    ), {"Cache-Control": "no-store", "Vary": LANGUAGE_VARY, "Content-Security-Policy": "frame-ancestors 'self'",
        "X-Robots-Tag": "noindex, noarchive"}
