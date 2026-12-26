"""Warm the in-memory listing translation cache soon after the service starts.

Right after a restart the web process is small, so there is room for the local
translation child (see listing_translation.memory_available). Later, imports
raise the baseline and fresh local translation is mostly skipped. This loop uses
that early window to translate page 1 of the largest countries, one small batch
at a time, through the same path /api/jobs uses, so readers hit the cache.

Nothing is written to disk: the in-memory cache is per process and LRU-bounded.
The loop gives way to readers, pauses between batches and stops as soon as
memory is short. It retries hourly.
"""
import time

from extensions import db
from models import Job
from utils.countries import country_code, location_country
from utils.listing_translation import WARMING, memory_available

# Order of reading languages to warm. English is last: most listings are already
# in English or have English as the pivot. Change the order here.
WARMUP_LANGUAGES = ("vi", "es", "fr", "de", "ja", "zh-Hans", "zh-Hant", "ms", "cs", "en")
WARMUP_COUNTRIES = 20       # Largest countries by vacancies, page 1 each.
WARMUP_PAGE_SIZE = 25       # The site's own page size (App.tsx).
START_DELAY = 60            # Let the process finish starting first.
BATCH_PAUSE = 8             # Seconds between batches (one 8-title batch takes about 2.5 s at half a CPU).
RETRY_AFTER = 3600          # After memory is short, try again an hour later.
MAX_BATCHES_PER_PAGE = 4    # 4 x 8 titles covers a 25-card page.


def largest_countries(limit=WARMUP_COUNTRIES):
    rows = db.session.execute(db.select(Job.country, db.func.count(Job.id)).group_by(Job.country)
                              .order_by(db.func.count(Job.id).desc()).limit(limit * 2)).all()
    codes = []
    for name, _ in rows:
        code = country_code(location_country(name))
        if code and code not in codes:
            codes.append(code)
    return codes[:limit]


def warm_page(app, view, code, language, *, pause, sleep):
    """Translate one page in small batches. Returns False when memory is short."""
    for _ in range(MAX_BATCHES_PER_PAGE):
        if not memory_available():
            return False
        before = translated_count(app, language)
        with app.test_request_context(f"/api/jobs?country={code}&page=1&page_size={WARMUP_PAGE_SIZE}&lang={language}"):
            token = WARMING.set(True)
            try:
                view()
            finally:
                WARMING.reset(token)
                db.session.remove()
        sleep(pause)
        if translated_count(app, language) == before:
            break  # Page complete, nothing left to do, or a reader took the turn.
    return True


def translated_count(app, language):
    cache = app.extensions.get("local_listing_translations", {}).get(language)
    return len(cache.entries) if cache else 0


def warm_once(app, *, pause=BATCH_PAUSE, sleep=time.sleep):
    view = app.view_functions["job.get_jobs"]
    with app.app_context():
        codes = largest_countries()
    for code in codes:
        for language in app.config.get("TRANSLATION_WARMUP_LANGUAGES", WARMUP_LANGUAGES):
            if not warm_page(app, view, code, language, pause=pause, sleep=sleep):
                return False
    return True


def run_loop(app):
    if not app.config.get("LOCAL_TRANSLATION_ENABLED"):
        return
    time.sleep(START_DELAY)
    while True:
        try:
            warm_once(app)
        except Exception as error:  # Warm-up is optional; never take the worker down.
            app.logger.warning("Translation warm-up stopped (%s)", type(error).__name__)
        time.sleep(RETRY_AFTER)
