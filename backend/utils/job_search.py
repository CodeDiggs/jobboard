"""Search jobs by title and employer, including our reviewed title wording.

An SQLite FTS5 index sits beside the job table. It holds each job's original title, its employer and the
reviewed title in every reading language, so "nurse" also finds a Czech posting where we have checked
wording. Nothing a visitor types is stored. Triggers mark changed jobs; sync() indexes them in batches
after an import, so a request never waits for indexing.
"""
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from extensions import db
from utils import translation_progress
from utils.site_language import LANGUAGES

MAX_QUERY = 100
MAX_TERMS = 6
# Small joining words people type in questions ("nurse and midwife", "jobs for cooks"). Every word
# must match, so these would hide good results. Kept short on purpose: no job title is only these.
CONNECTORS = frozenset("and or the of for in at to with job jobs a an "
                       "el la los las de del en para con empleo empleos "
                       "et ou le les des du pour avec emploi "
                       "und oder der die das für mit im stelle stellen job "
                       "nebo pro na ve práce "
                       "dan atau untuk di kerja jawatan "
                       "hoac cua cho tai".split())
BATCH = 200
CACHE_LIMIT = 20000
# The web process must keep this much headroom; indexing waits otherwise.
MIN_FREE_MB = 96
# Searchable on their own country's page only (Publisher, Dec 24: no reuse terms beyond the site's widget).
SINGLE_COUNTRY = ("carieremd",)
_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]+")
_WORD = re.compile(r"\w+")
_VIETNAMESE = re.compile("[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I)

SCHEMA = (
    "CREATE VIRTUAL TABLE IF NOT EXISTS job_search USING fts5(title, company, reviewed, pairs, occupations, "
    "tokenize = 'unicode61 remove_diacritics 2')",
    "CREATE TABLE IF NOT EXISTS job_search_dirty (job_id INTEGER PRIMARY KEY)",
    "CREATE TABLE IF NOT EXISTS job_search_meta (id INTEGER PRIMARY KEY CHECK (id = 1), wording TEXT NOT NULL, cursor INTEGER)",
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
        columns = [row[1] for row in connection.exec_driver_sql("PRAGMA table_info(job_search)")]
        if columns and "occupations" not in columns:
            # An index from before the occupations column: rebuild it from scratch.
            for table in ("job_search", "job_search_dirty", "job_search_meta"):
                connection.exec_driver_sql(f"DROP TABLE IF EXISTS {table}")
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


# Occupation names that change meaning with a modifier ("Software Architect", "Database administrator"),
# and roles that mean different jobs in our data (Translation, Dec 24: 1 wrong in 100 hand checks with these out).
_GENERIC_HEADS = frozenset("architect administrator analyst engineer specialist officer manager assistant "
                           "intern stagiair referent".split())
_AMBIGUOUS = ("osetrovatel", "prufer")
_LEADING = re.compile(r"(?:\bkoordin\w*|\bcoordinat\w*|leitung|\bvedouc\w*|\bchef|\bhead of)\W*$")


@lru_cache(maxsize=2)
def _occupation_spellings(wording):
    """Folded spelling -> the occupation's names in every language, for unambiguous reviewed occupations."""
    from utils.translation_text import occupation_terms
    out = {}
    for spelling, senses in occupation_terms().items():
        meanings = {tuple(sorted(terms.items())) for found in senses.values() for terms in found}
        if len(meanings) != 1:
            continue
        terms = dict(next(iter(meanings)))
        folded = " ".join(_WORD.findall(fold(spelling))) if not _CJK.search(spelling) else fold(spelling)
        english = fold(terms.get("en", "")).split()
        if len(folded) < 2 or (english and english[-1] in _GENERIC_HEADS) or folded.startswith(_AMBIGUOUS):
            continue
        out[folded] = " ".join(sorted(set(terms.values())))
    return out


def occupations(title):
    """Every language's name of the longest unambiguous reviewed occupation inside a longer title.

    Search only: it makes "nurse" find "Zdravotní sestra – noční směny". Nothing here is shown to readers,
    and these jobs keep their original title and label.
    """
    spellings = _occupation_spellings(translation_progress.revision())
    text = fold(title or "")
    words = [(m.group(), m.start(), m.end()) for m in _WORD.finditer(text)]
    best = None
    for i in range(len(words)):
        for n in range(min(6, len(words) - i), 0, -1):
            phrase = " ".join(w for w, _, _ in words[i:i + n])
            if phrase not in spellings or (best and len(phrase) <= len(best[0])):
                continue
            after = words[i + n][0] if i + n < len(words) else ""
            if after == "s" or _LEADING.search(text[:words[i][1]]):
                continue  # "Headteacher’s PA", "Koordination Hausmeister"
            best = (phrase, spellings[phrase])
    for run in _CJK.findall(text):
        for size in range(len(run), 1, -1):
            for start in range(len(run) - size + 1):
                piece = run[start:start + size]
                if piece in spellings and (not best or len(piece) > len(best[0])):
                    best = (piece, spellings[piece])
    return best[1] if best else ""


def documents(rows, cache=None):
    """(id, title, company, reviewed, pairs, occupations) per job summary, with reviewed titles in all languages.

    Many jobs share a title, so one cache entry per (title, source, country) serves all of them.
    """
    from utils.listing_translation import translate_listings
    cache = {} if cache is None else cache
    key = lambda row: (row["title"], row.get("source"), row.get("country_code") or row.get("country"))
    todo = list({key(row): row for row in rows if key(row) not in cache}.values())
    found = {key(row): set() for row in todo}
    keys = [key(row) for row in todo]
    for language in LANGUAGES:
        copies = [dict(row) for row in todo]
        translate_listings(copies, language, summary=True)
        for k, row in zip(keys, copies):
            title = ((row.get("translation") or {}).get("fields") or {}).get("title")
            if title:
                found[k].add(title)
    if len(cache) > CACHE_LIMIT:
        cache.clear()
    for k, v in found.items():
        reviewed = " ".join(sorted(v))
        # A title with whole-title reviewed wording needs no occupation terms.
        cache[k] = (reviewed, "" if reviewed else occupations(k[0]))
    for row in rows:
        words, inside = cache[key(row)]
        yield (row["id"], row["title"], row.get("company") or "", words,
               pairs(" ".join((row["title"], row.get("company") or "", words, inside))), inside)


def free_memory_mb(roots=(Path("/sys/fs/cgroup"), Path("/sys/fs/cgroup/memory"))):
    """Memory left under the instance limit, counting reclaimable file cache; None when unknown."""
    for base, used, maximum, inactive in (
        (roots[0], "memory.current", "memory.max", "inactive_file"),
        (roots[1], "memory.usage_in_bytes", "memory.limit_in_bytes", "total_inactive_file"),
    ):
        try:
            limit = (base / maximum).read_text().strip()
            if limit == "max":
                return None
            usage = int((base / used).read_text())
            stats = dict(line.split() for line in (base / "memory.stat").read_text().splitlines())
            return (int(limit) - usage + int(stats.get(inactive, 0))) // 2**20
        except (OSError, ValueError):
            continue
    return None


def _room():
    free = free_memory_mb()
    return free is None or free >= MIN_FREE_MB


def _write(rows, cache, compare=False):
    """Index the given job summaries. With compare, rewrite only rows whose reviewed wording changed."""
    docs = list(documents(rows, cache))
    if compare and docs:
        marks = ",".join(str(int(doc[0])) for doc in docs)
        stored = {row[0]: tuple(row[1:]) for row in db.session.execute(
            db.text(f"SELECT rowid, reviewed, occupations FROM job_search WHERE rowid IN ({marks})")).all()}
        docs = [doc for doc in docs if stored.get(doc[0]) != (doc[3], doc[5])]
    if docs:
        marks = ",".join(str(int(doc[0])) for doc in docs)
        db.session.execute(db.text(f"DELETE FROM job_search WHERE rowid IN ({marks})"))
        db.session.execute(db.text("INSERT INTO job_search (rowid, title, company, reviewed, pairs, occupations) "
                                   "VALUES (:id, :title, :company, :reviewed, :pairs, :occupations)"),
                           [dict(zip(("id", "title", "company", "reviewed", "pairs", "occupations"), doc)) for doc in docs])
    return len(docs)


def _summaries(ids):
    from models import Job
    jobs = db.session.scalars(db.select(Job).where(Job.id.in_(ids))).all()
    rows = [job.to_dict(summary=True) for job in jobs]
    db.session.expunge_all()  # Keep the session from holding every job it has seen.
    return rows


def sync(limit=None):
    """Index changed jobs, then recheck old entries in slices when reviewed wording changed.

    Returns how many index rows were written. Stops early when memory is low; the next run continues.
    """
    if not available():
        return 0
    cache, written, seen = {}, 0, 0
    while (limit is None or seen < limit) and _room():
        ids = db.session.scalars(db.text("SELECT job_id FROM job_search_dirty LIMIT :n"), {"n": BATCH}).all()
        if not ids:
            break
        written += _write(_summaries(ids), cache)
        marks = ",".join(str(int(i)) for i in ids)
        db.session.execute(db.text(f"DELETE FROM job_search_dirty WHERE job_id IN ({marks})"))
        db.session.commit()
        seen += len(ids)
    wording = translation_progress.revision()
    meta = db.session.execute(db.text("SELECT wording, cursor FROM job_search_meta WHERE id = 1")).first()
    if meta is None:
        db.session.execute(db.text("INSERT INTO job_search_meta (id, wording, cursor) VALUES (1, :w, NULL)"), {"w": wording})
        db.session.commit()
        return written
    stored, cursor = meta
    if stored != wording and cursor is None:
        cursor = 0  # New reviewed wording: recheck every entry, rewriting only those that change.
    while cursor is not None and (limit is None or seen < limit) and _room():
        ids = db.session.scalars(db.text("SELECT rowid FROM job_search WHERE rowid > :c ORDER BY rowid LIMIT :n"),
                                 {"c": cursor, "n": BATCH}).all()
        if not ids:
            cursor, stored = None, wording
        else:
            written += _write(_summaries(ids), cache, compare=True)
            cursor = ids[-1]
            seen += len(ids)
        db.session.execute(db.text("UPDATE job_search_meta SET wording = :w, cursor = :c WHERE id = 1"),
                           {"w": stored if cursor is not None else wording, "c": cursor})
        db.session.commit()
    return written


def fold(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in text if not unicodedata.combining(c)).replace("đ", "d").replace("ß", "ss")


def match_expression(query):
    """An FTS5 query: every word must appear, as a word or the start of one. None if nothing to search."""
    # Invisible format characters (zero-width spaces, direction marks) would split or hide words.
    query = "".join(c for c in (query or "")[:MAX_QUERY] if unicodedata.category(c) != "Cf")
    query = " ".join(query.split())
    terms = []
    for run in _CJK.findall(query):
        terms.extend(f'pairs:"{pair}"' for pair in pairs(run).split())
    words = _WORD.findall(_CJK.sub(" ", fold(query)))
    if _VIETNAMESE.search(query):
        while words[:2] == ["viec", "lam"]:
            words = words[2:]  # "việc làm …" = "jobs …"
    else:
        words = [w for w in words if w not in CONNECTORS]
    if _VIETNAMESE.search(query) and len(words) > 1:
        # Vietnamese words are syllables, often one or two letters ("y tá"): match them side by side.
        terms.append('"' + " ".join(words[:MAX_TERMS]) + '"')
        words = []
    for word in words:
        if len(word) >= 2:
            terms.append(f'"{word}"*' if len(word) >= 3 else f'"{word}"')
    terms = list(dict.fromkeys(terms))[:MAX_TERMS * 3]  # CJK pairs count separately from words
    return " AND ".join(terms) or None


def matching_ids(query):
    """A select of job IDs matching the query, for use inside the listing query."""
    if not (query or "").strip() or not available():
        return None
    expression = match_expression(query)
    if expression is None:
        # Typed, but nothing searchable (one letter, only symbols or emoji): show no jobs rather than all.
        return db.select(db.literal_column("rowid")).select_from(db.text("job_search")).where(db.false())
    return db.select(db.literal_column("rowid")).select_from(db.text("job_search")).where(
        db.text("job_search MATCH :expression").bindparams(expression=expression))


def import_running(database):
    """True while a source import holds its lock. Read from /proc/locks so the import is never disturbed."""
    inodes = set()
    for suffix in (".refresh.lock", ".frequent-refresh.lock"):
        try:
            inodes.add(Path(database).with_suffix(suffix).stat().st_ino)
        except OSError:
            pass
    try:
        locks = Path("/proc/locks").read_text()
    except OSError:
        return False
    for line in locks.splitlines():
        parts = line.split()
        device = next((part for part in parts if part.count(":") == 2), None)
        if device and int(device.rsplit(":", 1)[1]) in inodes:
            return True
    return False


def run_loop(app, pause=60):
    """Keep the index current. One web worker generation at a time does the work."""
    import fcntl
    import os
    import threading
    import time
    try:
        # Web requests come first: the indexing thread runs at a lower CPU priority.
        os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 10)
    except (AttributeError, OSError):
        pass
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
                        # Index work waits for imports to finish (Reliability, Dec 24: never during an import).
                        if not import_running(db.engine.url.database):
                            sync(limit=5000)
        except Exception:
            app.logger.exception("Could not update the job search index")
        time.sleep(pause)
