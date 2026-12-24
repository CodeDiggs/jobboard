"""Search jobs by title and employer, including our reviewed title wording.

An SQLite FTS5 index sits beside the job table. It holds each job's original title, its employer and the
reviewed title in every reading language, so "nurse" also finds a Czech posting where we have checked
wording. Nothing a visitor types is stored. Triggers mark changed jobs; sync() indexes them in batches
after an import, so a request never waits for indexing.
"""
import re
import unicodedata

from extensions import db
from utils import translation_progress
from utils.site_language import LANGUAGES

MAX_QUERY = 100
MAX_TERMS = 6
BATCH = 500
# Searchable on their own country's page only (Publisher, Dec 24: no reuse terms beyond the site's widget).
SINGLE_COUNTRY = ("carieremd",)
_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]+")
_WORD = re.compile(r"\w+")

SCHEMA = (
    "CREATE VIRTUAL TABLE IF NOT EXISTS job_search USING fts5(title, company, reviewed, pairs, "
    "tokenize = 'unicode61 remove_diacritics 2')",
    "CREATE TABLE IF NOT EXISTS job_search_dirty (job_id INTEGER PRIMARY KEY)",
    "CREATE TABLE IF NOT EXISTS job_search_meta (id INTEGER PRIMARY KEY CHECK (id = 1), wording TEXT NOT NULL)",
    "CREATE TRIGGER IF NOT EXISTS job_search_added AFTER INSERT ON job "
    "BEGIN INSERT OR IGNORE INTO job_search_dirty VALUES (new.id); END",
    "CREATE TRIGGER IF NOT EXISTS job_search_retitled AFTER UPDATE OF title, country ON job "
    "BEGIN INSERT OR IGNORE INTO job_search_dirty VALUES (new.id); END",
    "CREATE TRIGGER IF NOT EXISTS job_search_removed AFTER DELETE ON job "
    "BEGIN DELETE FROM job_search WHERE rowid = old.id; DELETE FROM job_search_dirty WHERE job_id = old.id; END",
    "CREATE TRIGGER IF NOT EXISTS job_search_origin AFTER INSERT ON job_origin "
    "BEGIN INSERT OR IGNORE INTO job_search_dirty VALUES (new.job_id); END",
    "CREATE TRIGGER IF NOT EXISTS job_search_origin_company AFTER UPDATE OF company ON job_origin "
    "BEGIN INSERT OR IGNORE INTO job_search_dirty VALUES (new.job_id); END",
    "CREATE TRIGGER IF NOT EXISTS job_search_placement AFTER INSERT ON placement "
    "BEGIN INSERT OR IGNORE INTO job_search_dirty VALUES (new.job_id); END",
    "CREATE TRIGGER IF NOT EXISTS job_search_placement_company AFTER UPDATE OF company ON placement "
    "BEGIN INSERT OR IGNORE INTO job_search_dirty VALUES (new.job_id); END",
)


def available():
    return db.engine.dialect.name == "sqlite"


def install():
    """Create the index and triggers. Jobs that existed before are indexed by the next sync()."""
    if not available():
        return
    with db.engine.begin() as connection:
        fresh = not connection.exec_driver_sql(
            "SELECT 1 FROM sqlite_master WHERE name = 'job_search_dirty'").first()
        for statement in SCHEMA:
            connection.exec_driver_sql(statement)
        if fresh:
            connection.exec_driver_sql("INSERT OR IGNORE INTO job_search_dirty SELECT id FROM job")


def pairs(text):
    """Japanese and Chinese have no spaces, so index overlapping character pairs."""
    out = []
    for run in _CJK.findall(text or ""):
        out.extend(run[i:i + 2] for i in range(max(1, len(run) - 1)))
    return " ".join(out)


def documents(rows):
    """(id, title, company, reviewed, pairs) for each job summary, with reviewed titles in all languages."""
    from utils.listing_translation import translate_listings
    reviewed = {row["id"]: set() for row in rows}
    for language in LANGUAGES:
        copies = [dict(row) for row in rows]
        translate_listings(copies, language, summary=True)
        for row in copies:
            title = ((row.get("translation") or {}).get("fields") or {}).get("title")
            if title:
                reviewed[row["id"]].add(title)
    for row in rows:
        words = " ".join(sorted(reviewed[row["id"]]))
        yield (row["id"], row["title"], row.get("company") or "", words,
               pairs(" ".join((row["title"], row.get("company") or "", words))))


def sync(limit=None):
    """Index jobs marked as changed. Returns how many were indexed."""
    if not available():
        return 0
    from models import Job
    wording = translation_progress.revision()
    stored = db.session.execute(db.text("SELECT wording FROM job_search_meta WHERE id = 1")).scalar()
    if stored != wording:
        # New reviewed wording changes what a search can find, so reindex everything once.
        db.session.execute(db.text("INSERT OR IGNORE INTO job_search_dirty SELECT id FROM job"))
        db.session.execute(db.text("INSERT INTO job_search_meta (id, wording) VALUES (1, :w) "
                                   "ON CONFLICT (id) DO UPDATE SET wording = excluded.wording"), {"w": wording})
        db.session.commit()
    done = 0
    while limit is None or done < limit:
        ids = db.session.scalars(db.text("SELECT job_id FROM job_search_dirty LIMIT :n"), {"n": BATCH}).all()
        if not ids:
            break
        jobs = db.session.scalars(db.select(Job).where(Job.id.in_(ids))).all()
        rows = [job.to_dict(summary=True) for job in jobs]
        marks = ",".join(str(int(i)) for i in ids)
        db.session.execute(db.text(f"DELETE FROM job_search WHERE rowid IN ({marks})"))
        db.session.execute(db.text("INSERT INTO job_search (rowid, title, company, reviewed, pairs) "
                                   "VALUES (:id, :title, :company, :reviewed, :pairs)"),
                           [dict(zip(("id", "title", "company", "reviewed", "pairs"), doc)) for doc in documents(rows)])
        db.session.execute(db.text(f"DELETE FROM job_search_dirty WHERE job_id IN ({marks})"))
        db.session.commit()
        done += len(ids)
    return done


def fold(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("đ", "d").replace("ß", "ss")


def match_expression(query):
    """An FTS5 query: every word must appear, as a word or the start of one. None if nothing to search."""
    query = " ".join((query or "")[:MAX_QUERY].split())
    terms = []
    for run in _CJK.findall(query):
        terms.extend(f'pairs:"{pair}"' for pair in pairs(run).split())
    for word in _WORD.findall(_CJK.sub(" ", fold(query))):
        if len(word) >= 2:
            terms.append(f'"{word}"*' if len(word) >= 3 else f'"{word}"')
    terms = list(dict.fromkeys(terms))[:MAX_TERMS * 3]
    return " AND ".join(terms) or None


def matching_ids(query):
    """A select of job IDs matching the query, for use inside the listing query."""
    expression = match_expression(query)
    if expression is None or not available():
        return None
    return db.select(db.literal_column("rowid")).select_from(db.text("job_search")).where(
        db.text("job_search MATCH :expression").bindparams(expression=expression))


def run_loop(app, pause=60):
    """Keep the index current. One web worker generation at a time does the work."""
    import fcntl
    import time
    from pathlib import Path
    while True:
        try:
            with app.app_context():
                lock_path = Path(db.engine.url.database).with_suffix(".search.lock")
                with lock_path.open("a") as lock:
                    try:
                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    except BlockingIOError:
                        pass
                    else:
                        sync(limit=5000)
        except Exception:
            app.logger.exception("Could not update the job search index")
        time.sleep(pause)
