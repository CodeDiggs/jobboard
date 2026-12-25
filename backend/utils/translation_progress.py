"""Small restart-safe cache for accepted, public CC0 listing fragments only.

The cache is not a catalogue and cannot retrieve or expose a job by ID.
Keys bind the complete original field, source/context, language and current
translation policy. No original text or contact-bearing output is written.
"""
from contextlib import closing
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from time import time

from utils.site_language import CATALOGS
from utils.source_policy import CATALOG

MAX_ROWS = 2048
MAX_VALUE_BYTES = 4096
MAX_QUERY_FIELDS = 512
TTL = 24 * 60 * 60
CONTACT = re.compile(r"https?://|[\w.+%-]+@[\w.-]+\.\w+|(?<!\w)\+?\d(?:[ .()\-]*\d){6,}(?!\w)", re.I)
BACKEND = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def revision():
    # Hash policy inputs, not the whole repository or a deployment timestamp.
    # An unrelated publisher-list update does not discard accepted translations.
    files = [
        *sorted((BACKEND / "utils").glob("*translation*.py")),
        *[BACKEND / "utils" / name for name in (
            "employment_terms.py", "published_fields.py", "qualification_terms.py",
            "specialist_terms.py", "swedish_assignments.py", "swedish_schedules.py",
            "taiwan_pay.py", "source_policy.py", "school_titles.py", "title_qualifiers.py", "title_tails.py", "phrase_titles.py",
        )],
        Path(__file__),
        *sorted((BACKEND / "data").glob("reviewed_*.json")),
        *[BACKEND / "data" / name for name in (
            "description_headings.json", "occupation_terms.json", "translation_models.json",
        )],
        *sorted(CATALOGS.glob("*.json")),
        *sorted((CATALOGS / "messages").glob("*.json")),
    ]
    digest = sha256(b"public-translation-progress-v1")
    try:
        for path in files:
            digest.update(path.name.encode())
            digest.update(path.read_bytes())
    except OSError:
        return None
    return digest.hexdigest()


def eligible(field):
    policy = CATALOG.get(field.source, {})
    # Deliberately limited to the already-authorized CC0 Swedish feed.
    # Website-only collections, grant-based sources and direct listings
    # must not acquire additional retention via this cache.
    return (field.source == "platsbanken" and policy.get("access") == "open"
            and "CC0" in policy.get("credit", "") and len(field.text) <= 12000
            and not CONTACT.search(field.text))


def keys_for(fields, target):
    version = revision()
    if not version:
        return {}
    result = {}
    for field in fields:
        if eligible(field):
            key = sha256(json.dumps([version, target, field], ensure_ascii=False).encode()).hexdigest()
            result[key] = field
            if len(result) >= MAX_QUERY_FIELDS:
                break
    return result


def load(path, fields, target):
    if not path or not Path(path).is_file():
        return {}
    keys = keys_for(fields, target)
    if not keys:
        return {}
    try:
        with closing(sqlite3.connect(path, timeout=0.20)) as connection:
            result = {}
            ids = list(keys)
            for start in range(0, len(ids), 200):
                batch = ids[start:start + 200]
                placeholders = ",".join("?" for _ in batch)
                rows = connection.execute(
                    "SELECT cache_key, value FROM translations WHERE expires_at > ? AND cache_key IN (" +
                    placeholders + ")", (int(time()), *batch))
                result.update({keys[key]: value for key, value in rows if isinstance(value, str)})
            return result
    except (sqlite3.Error, OSError, ValueError):
        # A missing, busy, corrupt or full optional cache never prevents browsing.
        return {}


def save(path, accepted, target):
    if not path or not accepted:
        return
    keys = keys_for(accepted, target)
    if not keys:
        return
    now = int(time())
    rows = [(key, accepted[field], now, now + TTL) for key, field in keys.items()
            if isinstance(accepted[field], str) and 0 < len(accepted[field].encode()) <= MAX_VALUE_BYTES
            and not CONTACT.search(accepted[field])]
    if not rows:
        return
    try:
        with closing(sqlite3.connect(path, timeout=0.20)) as connection:
            connection.execute("PRAGMA max_page_count=4096")
            with connection:
                connection.execute("""CREATE TABLE IF NOT EXISTS translations (
                    cache_key TEXT PRIMARY KEY, value TEXT NOT NULL,
                    saved_at INTEGER NOT NULL, expires_at INTEGER NOT NULL)""")
                connection.execute("DELETE FROM translations WHERE expires_at <= ?", (now,))
                connection.executemany("""INSERT OR REPLACE INTO translations
                    (cache_key,value,saved_at,expires_at) VALUES (?,?,?,?)""", rows)
                connection.execute("""DELETE FROM translations WHERE cache_key IN (
                    SELECT cache_key FROM translations ORDER BY saved_at DESC, cache_key DESC
                    LIMIT -1 OFFSET ?)""", (MAX_ROWS,))
    except (sqlite3.Error, OSError, ValueError):
        return
