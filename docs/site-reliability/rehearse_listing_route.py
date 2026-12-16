"""Exercise the real paged route against a disposable Linux fixture.

From the repository root, with the backend dependencies installed:
PYTHONPATH=backend:backend/tests python3 -B docs/site-reliability/rehearse_listing_route.py
"""
import hashlib
import os
import sqlite3
import sys
import tempfile
import time
from contextlib import closing, nullcontext
from pathlib import Path
from statistics import median
from unittest.mock import patch

from sqlalchemy import event

from agreed_client import agreed_client
from app import create_app
from extensions import db
from rehearse_country_reads import populate, read_bytes
from routes.job_routes import _LARGE_MARKET_ROWS


def read(client, url):
    before = read_bytes()
    start = time.perf_counter()
    response = client.get(url)
    data = response.get_data()
    elapsed = (time.perf_counter() - start) * 1000
    disk = read_bytes() - before
    if response.status_code != 200:
        raise RuntimeError(f"HTTP {response.status_code} in fixture")
    return data, response.json["total"], elapsed, disk


def compare(app, client, path, market, extra, optimized):
    url = f"/api/jobs?country={market}&page=1&page_size=20{extra}"
    reference = None
    runs = {"original": [], "candidate": []}
    traced = []
    with app.app_context():
        engine = db.engine

    def trace(conn, cursor, sql, params, context, many):
        if "page_ids AS MATERIALIZED" in sql or "count(job.id)" in sql:
            traced.append((sql, params))

    # Alternate order. Request eviction only for our own closed fixture file.
    for branch in ("original", "candidate", "candidate", "original"):
        with app.app_context():
            db.session.remove()
            for bind in db.engines.values():
                bind.dispose()
        with path.open("rb") as fixture:
            os.fsync(fixture.fileno())
            os.posix_fadvise(fixture.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
        traced.clear()
        event.listen(engine, "before_cursor_execute", trace)
        mode = patch("routes.job_routes._large_market", return_value=False) if branch == "original" else nullcontext()
        try:
            with mode:
                first, repeat = read(client, url), read(client, url)
        finally:
            event.remove(engine, "before_cursor_execute", trace)
        if reference is None:
            reference = first[0]
        if reference != first[0] or reference != repeat[0]:
            raise ValueError(f"Response mismatch for {market}{extra}")
        pages = sum("page_ids AS MATERIALIZED" in sql for sql, _ in traced)
        if pages != (2 if optimized and branch == "candidate" else 0):
            raise ValueError(f"Unexpected plan for {market}{extra} {branch}, got {pages} ID queries")
        if pages and not runs[branch]:
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as dbfile:
                for statement, args in traced[:2]:
                    details = [r[3] for r in dbfile.execute("EXPLAIN QUERY PLAN " + statement, args)]
                    print("Plan", market, [s for s in details if "ix_job_country_region" in s or
                          s.startswith(("MATERIALIZE", "SEARCH job USING", "SCAN job "))], flush=True)
        runs[branch].append((first[2], repeat[2], first[3]))
    for branch, values in runs.items():
        print("Fixture", market + extra, branch, "total", first[1], "body", hashlib.sha256(reference).hexdigest()[:12],
              "median first ms / repeat ms / read bytes", [round(median(col), 2) for col in zip(*values)],
              "raw", [(round(a, 2), round(b, 2), c) for a, b, c in values], flush=True)


def repeat_visits(client, label, market):
    # Most requests use the web page's 25 cards. Include first and later
    # pages, the API default and a small sample. This is a test mix only.
    visits = [(1, 25), (1, 25), (2, 25), (3, 25), (1, 5),
              (1, 25), (1, 100), (2, 25), (3, 25), (1, 25)]
    reference = {}
    for page, size in dict.fromkeys(visits):
        url = f"/api/jobs?country={market}&page={page}&page_size={size}&lang=en"
        with patch("routes.job_routes._large_market", return_value=False):
            reference[page, size] = url, read(client, url)[0]
        if read(client, url)[0] != reference[page, size][1]:
            raise ValueError(f"Warmup mismatch for {label}")
    timings = {"original": [], "candidate": []}
    for branch in ("original", "candidate", "candidate", "original"):
        mode = patch("routes.job_routes._large_market", return_value=False) if branch == "original" else nullcontext()
        with mode:
            for key in visits:
                url, expected = reference[key]
                data, _, elapsed, _ = read(client, url)
                if data != expected:
                    raise ValueError(f"Repeat mismatch for {label} {key}")
                timings[branch].append(elapsed)
    for branch, times in timings.items():
        print("Repeat mix", label, branch, "count / total ms / median ms / second slowest ms",
              len(times), round(sum(times), 2), round(median(times), 2), round(sorted(times)[-2], 2),
              "samples", [round(t, 2) for t in times], flush=True)


def rehearse(root, *, repeats=False):
    path = root / "catalog.sqlite"
    app = create_app(dict(TESTING=True, JOBBOARD_ENV="production", PUBLIC_PREVIEW=False, TRANSLATOR_KEY="",
                          SQLALCHEMY_DATABASE_URI="sqlite:///" + str(path), LOCAL_TRANSLATION_ENABLED=False))
    populate(path)
    client = agreed_client(app)
    print("Fixture SQLite", sqlite3.sqlite_version, "catalog bytes", path.stat().st_size, flush=True)
    if repeats:
        for market in ("SE", "US"):
            repeat_visits(client, market, market)
    else:
        for market, extra, optimized in (("SE", "", True), ("US", "", False),
                                         ("NC", "", False), ("SE", "&visa=sponsored", False)):
            compare(app, client, path, market, extra, optimized)
    # Vary the primary row count by one at the cutover. No secondary
    # workplace in this fixture names Finland. Keep the catalog size fixed.
    for size in sorted({4096, _LARGE_MARKET_ROWS - 1, _LARGE_MARKET_ROWS, 24576, 32768}):
        with closing(sqlite3.connect(path)) as catalog, catalog:
            catalog.execute("UPDATE job SET country='Finland' WHERE id BETWEEN 60001 AND ?", (60000 + size,))
        print("Finland primary rows", size, flush=True)
        if repeats:
            repeat_visits(client, "FI-" + str(size), "FI")
        else:
            compare(app, client, path, "FI", "", size >= _LARGE_MARKET_ROWS)
    # Temporary test for the isolated Growth and Reliability backend.
    if repeats:
        with closing(sqlite3.connect(path)) as catalog, catalog:
            catalog.execute("INSERT INTO job(id,title,country,region) VALUES (120001,'Sample','Germany','West')")
            catalog.execute("INSERT INTO job_place(job_id,country,region) VALUES (120001,'SE','North')")
        cards = client.get("/api/jobs?country=SE&page=1&page_size=25&lang=en").json["jobs"]
        assert cards[0]["id"] == 120001 and cards[0]["country"] == "Sweden"
        link = "/api/jobs/120001"
        assert app.test_client().get(link + "?country=SE").status_code == 428
        for suffix, code, name in (("", "DE", "Germany"), ("?country=DE", "DE", "Germany"),
                                   ("?country=SE", "SE", "Sweden"), ("?country=Sweden", "SE", "Sweden")):
            data = client.get(link + suffix).json
            assert (data["country_code"], data["country"]) == (code, name)
        assert client.get(link + "?country=US").status_code == 404
        assert client.get("/api/jobs/120002?country=SE").status_code == 404
        print("Growth integration passed secondary card, agreement gate, four detail cases and two 404s", flush=True)
    with app.app_context():
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="ijb-pages-", dir=Path.cwd()) as directory:
        rehearse(Path(directory), repeats="--repeats" in sys.argv)
