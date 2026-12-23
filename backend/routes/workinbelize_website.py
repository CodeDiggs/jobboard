"""Website-only selection of current, Belize-based Work in Belize vacancies."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import re
from threading import Lock
import time

from bs4 import BeautifulSoup
from flask import Blueprint, abort, current_app, request
import requests

from utils.feed_common import AGENT
from utils.reader_pages import embedded_color_scheme
from utils.site_language import LANGUAGE_VARY, reading_language, ui_text

workinbelize = Blueprint("workinbelize", __name__)
ORIGIN = "https://www.workinbelize.com"
INDEX = ORIGIN + "/jobs"
DETAIL = re.compile(r"/jobs/[a-z0-9]+(?:-[a-z0-9]+)+")
CLOSED_NOTICE = re.compile(r"^(?:this listing is closed|applications are closed)\b", re.I)
REFRESH_SECONDS = 15 * 60
_lock = Lock()

PAGE = """<!doctype html>
<html lang="{{ language }}"{% if theme %} data-theme="{{ theme }}"{% endif %}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <link rel="stylesheet" href="/theme/palette.css">
  <link rel="stylesheet" href="/theme/publisher.css">
  <script src="/theme/appearance.js"></script>
  <title>Work in Belize</title>
</head>
<body>
<main>
  <p>{{ t("Source") }} · <a href="{{ index }}" target="_blank" rel="noopener">Work in Belize</a> · {{ t("Original text") }}</p>
  {% for job in jobs %}
  <article>
    <p class="company">{{ job.company }} · {{ job.location }}</p>
    <h2><a href="{{ job.url }}" target="_blank" rel="noopener">{{ job.title }}</a></h2>
    <a href="{{ job.url }}#how-to-apply" target="_blank" rel="noopener">{{ t("Apply on original site") }} · Work in Belize</a>
  </article>
  {% else %}<p>{{ t("No current listings") }}</p>{% endfor %}
</main>
</body>
</html>
"""


def fetch(path):
    with requests.get(ORIGIN + path, headers={"User-Agent": AGENT}, timeout=(6, 5),
                      allow_redirects=False) as response:
        if response.status_code != 200:
            return None
        return BeautifulSoup(response.content, "html.parser")


def open_job(page, path, now):
    if page is None or not page.select_one("main #how-to-apply"):
        return None
    if page.find("meta", attrs={"name": re.compile(r"^robots$", re.I), "content": re.compile(r"\bnoindex\b", re.I)}):
        return None
    if any(CLOSED_NOTICE.match(notice.get_text(" ", strip=True)) for notice in page.select("main .notice")):
        return None
    for script in page.find_all("script", type="application/ld+json"):
        try:
            job = json.loads(script.get_text())
            if job.get("@type") != "JobPosting" or job.get("url") != ORIGIN + path:
                continue
            address = job["jobLocation"]["address"]
            deadline = datetime.fromisoformat(job["validThrough"])
            title = job["title"].strip()
            company = job["hiringOrganization"]["name"].strip()
            location = address["addressLocality"].strip()
            if (address.get("addressCountry") == "BZ" and job.get("jobLocationType") != "TELECOMMUTE"
                    and deadline > now and all((title, company, location))):
                return dict(title=title, company=company, location=location, expires=deadline, url=job["url"])
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return None


def collect():
    def check(path):
        try:
            return open_job(fetch(path), path, datetime.now(timezone.utc))
        except requests.RequestException:
            return None

    page = fetch("/jobs")
    if page is None:
        return []
    paths = dict.fromkeys(link["href"] for link in page.select('main a[href^="/jobs/"]')
                          if DETAIL.fullmatch(link["href"]))
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = [job for job in pool.map(check, list(paths)[:8]) if job]
    return jobs


def current_jobs():
    with _lock:
        checked, jobs = current_app.extensions.get("workinbelize", (None, []))
        if checked is None or time.monotonic() - checked >= REFRESH_SECONDS:
            try:
                jobs = collect()
            except requests.RequestException:
                jobs = []
            current_app.extensions["workinbelize"] = time.monotonic(), jobs
    now = datetime.now(timezone.utc)
    return [job for job in jobs if job["expires"] > now]


def has_current_jobs(app):
    checked, jobs = app.extensions.get("workinbelize", (None, []))
    now = datetime.now(timezone.utc)
    return (checked is not None and time.monotonic() - checked < REFRESH_SECONDS
            and any(job["expires"] > now for job in jobs))


def run_loop(app):
    with app.app_context():
        while True:
            current_jobs()
            time.sleep(REFRESH_SECONDS)


@workinbelize.get("/boards/work-in-belize")
def vacancies():
    if current_app.config.get("PUBLIC_PREVIEW"):
        abort(404)
    language = reading_language(request.args.get("lang")).effective
    return current_app.jinja_env.from_string(PAGE).render(
        jobs=current_jobs(), language=language, index=INDEX,
        theme=embedded_color_scheme(),
        t=lambda key: ui_text(language, key),
    ), {
        "Cache-Control": "no-store", "Vary": LANGUAGE_VARY,
        "Content-Security-Policy": "frame-ancestors 'self'", "X-Robots-Tag": "noindex, noarchive",
    }
