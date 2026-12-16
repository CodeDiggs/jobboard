"""Linux SQLite model of paged market reads. No app, network or production data.

Compare a wide-row count/order with selecting eligible IDs from location
indexes first. Simplified eligibility rules, one large market and a small control.
"""
import hashlib
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from itertools import permutations
from pathlib import Path
from random import Random
from statistics import median

SIZE = 20
N = 120000
LARGE = 4096  # Probe parameter for this fixture, not a deployment threshold.
# Keep the secondary-workplace index non-covering, as in backend/models.py.
SCHEMA = """
CREATE TABLE job(id INTEGER PRIMARY KEY, title TEXT, country TEXT, region TEXT,
                 description TEXT, apply_url TEXT);
CREATE INDEX ix_job_country_region ON job(country,region);
CREATE TABLE job_place(job_id INTEGER, country TEXT, region TEXT,
                       PRIMARY KEY(job_id,country,region));
CREATE INDEX ix_job_place_country_region ON job_place(country,region);
CREATE TABLE job_origin(job_id INTEGER PRIMARY KEY, source TEXT, active INT);
CREATE TABLE job_deadline(job_id INTEGER PRIMARY KEY, expires_at INTEGER);
CREATE TABLE job_support_fact(job_id INTEGER, kind TEXT, PRIMARY KEY(job_id,kind));
CREATE INDEX ix_job_support_kind_job ON job_support_fact(kind,job_id);
CREATE TABLE placement(job_id INTEGER UNIQUE, plan TEXT);
"""


def populate(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(SCHEMA)
        db.executescript(f"""
        WITH RECURSIVE t(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM t WHERE i<{N})
        INSERT INTO job SELECT i, 'Role '||i,
          CASE WHEN i<=41951 THEN 'Sweden' WHEN i<=54006 THEN 'USA' ELSE 'Germany' END,
          'Region '||(i%37), hex(zeroblob(1200)), 'https://fixture.invalid/'||i FROM t;
        INSERT INTO job_origin SELECT id,
          CASE WHEN id%43=0 THEN 'unapproved' WHEN id%47=0 THEN 'stale'
          ELSE 'permitted' END, id%37<>0 FROM job;
        INSERT INTO job_deadline SELECT id, CASE WHEN id%13=0 THEN 1 ELSE 2000000000 END
          FROM job WHERE id%3<>0;
        INSERT INTO job_place SELECT id, CASE WHEN id%7=0 THEN 'US' ELSE 'SE' END,
          'Also '||(id%11) FROM job WHERE id%4=0;
        INSERT INTO job_support_fact SELECT id,'sponsored' FROM job WHERE id%10=0;
        INSERT INTO placement VALUES (2,'featured'),(30,'spotlight'),(9,'standard'),
          (37,'featured'),(13,'spotlight'),(43,'featured'),(47,'featured');
        INSERT INTO job VALUES
          ({N+1},'Software Engineer','Japan','Tokyo','','https://example.com/apply'),
          ({N+2},'Local','SE','North','',NULL),
          ({N+3},'Software Engineer','Japan','Tokyo','','https://example.com/apply');
        INSERT INTO job_origin VALUES ({N+3},'permitted',1);
        INSERT INTO job_place VALUES ({N+1},'SE','Other'),({N+2},'Sweden','South'),
          ({N+3},'SE','Other'),({N+3},'SE','North'),
          ({N+4},'SE','Missing parent');
        INSERT INTO job_support_fact VALUES ({N+4},'sponsored');
        """)


def expected(sponsored):
    ids = [] if sponsored else [N+3, N+2]
    for i in range(N, 0, -1):
        if i > 41951 and (i % 4 or not i % 7):
            continue
        if not i % 37 or not i % 43 or not i % 47 or (i % 3 and not i % 13):
            continue
        if not sponsored or not i % 10:
            ids.append(i)
    return sorted(ids, key=lambda i: (i in {2, 30}, i), reverse=True)


DEMO = """title='Software Engineer' AND country='Japan' AND region='Tokyo'
          AND apply_url IS 'https://example.com/apply'"""
RULES = """
 LEFT JOIN job_origin o ON o.job_id=j.id
 WHERE (o.job_id IS NULL OR (o.active=1 AND o.source IN ('permitted','stale')))
 AND (o.source IS NULL OR o.source!='stale')
 AND NOT EXISTS(SELECT 1 FROM job_deadline d WHERE d.job_id=j.id AND expires_at<=1800000000)
"""
SPONSOR = " AND j.id IN (SELECT job_id FROM job_support_fact WHERE kind='sponsored')"
RANK = """ ORDER BY CASE WHEN EXISTS(SELECT 1 FROM placement p
          WHERE p.job_id=j.id AND plan IN ('featured','spotlight')) THEN 1 ELSE 0 END DESC,
          j.id DESC"""
PAGINATE = " LIMIT ? OFFSET ?"
COLUMNS = "j.id,j.title,j.country,j.region,o.source"


def statements(narrow, sponsored, small=False):
    countries = "('New Caledonia','NC')" if small else "('Sweden','SE')"
    primary = f"SELECT id FROM job WHERE country IN {countries}"
    additional = f"SELECT job_id FROM job_place WHERE country IN {countries}"
    if not narrow:
        pool = f""" FROM job j {RULES} AND NOT (({DEMO}) AND o.job_id IS NULL)
                     AND j.id IN ({primary} UNION ALL {additional})"""
    else:
        # Driving from real jobs excludes dangling secondary locations and
        # deduplicates multiple workplaces. This model requires the index.
        market = ("SELECT id FROM job INDEXED BY ix_job_country_region "
                  f"WHERE country IN {countries} OR id IN ({additional})")
        pool = f""" FROM ({market}) j {RULES}
                     AND NOT (j.id IN (SELECT id FROM job WHERE {DEMO}) AND o.job_id IS NULL)"""
    if sponsored:
        pool += SPONSOR
    count = "SELECT count(j.id)" + pool
    if not narrow:
        return count, "SELECT " + COLUMNS + pool + RANK + PAGINATE
    page = f"""WITH chosen AS MATERIALIZED (SELECT j.id {pool} {RANK}{PAGINATE})
               SELECT {COLUMNS} FROM chosen c JOIN job j ON j.id=c.id
               LEFT JOIN job_origin o ON o.job_id=j.id {RANK}"""
    return count, page


def read_bytes():
    return int(next(line.split()[1] for line in Path("/proc/self/io").read_text().splitlines()
                    if line.startswith("read_bytes:")))


def use_index_scan(db, small):
    # Test for a lower bound using only the index. This is a cost hint,
    # never a source of eligibility, count or publication policy.
    aliases = ("NC", "New Caledonia") if small else ("SE", "Sweden")
    return db.execute("SELECT 1 FROM job WHERE country IN (?,?) LIMIT 1 OFFSET ?",
                      (*aliases, LARGE - 1)).fetchone() is not None


def sample(path, queries, variant, offset, cold, small):
    if cold:
        with path.open("rb") as f:
            os.fsync(f.fileno())
            os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        before = read_bytes()
        start = time.perf_counter()
        selected = use_index_scan(db, small) if variant == 2 else variant
        if variant == 2:
            assert selected == (not small)
        sql = queries[selected]
        total = db.execute(sql[0]).fetchone()[0]
        rows = db.execute(sql[1], (SIZE, offset)).fetchall()
        ms = (time.perf_counter() - start) * 1000
        return (total, rows), (ms, read_bytes() - before)


def compare_small_fixtures():
    # Compare all pages in mixed fixtures, including unreferenced places.
    pages = 0
    for seed in range(50):
        rng = Random(seed)
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript(SCHEMA)
            for i in range(1, 161):
                demo = i % 11 == 0
                country = rng.choice(["SE", "Sweden", "Other", "NC", "New Caledonia"])
                if i % 17:
                    db.execute("INSERT INTO job VALUES (?,?,?,?,?,?)",
                               (i, "Software Engineer" if demo else "Title",
                                "Japan" if demo else country, "Tokyo", "",
                                "https://example.com/apply" if demo else None))
                if rng.random() < .7:
                    source = rng.choice(["permitted", "permitted", "stale", "unapproved"])
                    db.execute("INSERT INTO job_origin VALUES (?,?,?)", (i, source, rng.random() < .83))
                if rng.random() < .5:
                    plan = rng.choice(["standard", "featured", "spotlight"])
                    db.execute("INSERT INTO placement VALUES (?,?)", (i, plan))
                if rng.random() < .5:
                    db.execute("INSERT INTO job_support_fact VALUES (?,'sponsored')", (i,))
                if rng.random() < .4:
                    expiry = rng.choice([1, 1800000000, 2000000000])
                    db.execute("INSERT INTO job_deadline VALUES (?,?)", (i, expiry))
                for j in range(rng.randint(0, 3)):
                    name = rng.choice(["SE", "Sweden", "Other", "NC", "New Caledonia"])
                    db.execute("INSERT INTO job_place VALUES (?,?,?)", (i, name, str(j)))
            for small in (True, False):
                for sponsored in (True, False):
                    a, b = [statements(v, sponsored, small) for v in (False, True)]
                    count = db.execute(a[0]).fetchone()[0]
                    assert count == db.execute(b[0]).fetchone()[0]
                    all_ids = []
                    for offset in range(0, count + SIZE, SIZE):
                        x, y = [db.execute(q[1], (SIZE, offset)).fetchall() for q in (a, b)]
                        assert x == y, (seed, offset, count)
                        pages += 1
                        all_ids.extend(row[0] for row in x)
                    assert count == len(all_ids) == len(set(all_ids))
    print("PASS 200 mixed cases,", pages, "page pairs including past-end controls")


def rehearse(path):
    populate(path)
    print("SQLite", sqlite3.sqlite_version, "bytes", path.stat().st_size, flush=True)
    for sponsored, small in ((False, False), (True, False), (False, True)):
        if small:
            # Additional workplace only. Check the cost of scanning an entire
            # location index for six eligible jobs before generalizing results.
            with closing(sqlite3.connect(path)) as db, db:
                db.executemany("INSERT INTO job_place VALUES (?,'NC','Test')",
                               [(i,) for i in range(1, 7)])
        oracle = [2, 6, 5, 4, 3, 1] if small else expected(sponsored)
        queries = [statements(kind, sponsored, small) for kind in (False, True)]
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
            for i, sql in enumerate(queries[1]):
                plan = [row[3] for row in db.execute("EXPLAIN QUERY PLAN " + sql,
                                                     (SIZE, 0) if i else ())]
                print(("count", "page")[i], "covering index",
                      any("COVERING INDEX ix_job_country_region" in step for step in plan),
                      "materialized page", "MATERIALIZE chosen" in plan)
        measurements = {(v, c): [] for v in range(3) for c in (True, False)}
        reference = None
        for order in permutations(range(3)):
            for v in order:
                for cold in (True, False):
                    value, metrics = sample(path, queries, v, 0, cold, small)
                    if reference is None:
                        reference = value
                    assert value == reference and value[0] == len(oracle)
                    assert [r[0] for r in value[1]] == oracle[:SIZE]
                    measurements[v, cold].append(metrics)
        for offset in sorted({SIZE, len(oracle)//2, (len(oracle)-1)//SIZE*SIZE}):
            baseline, candidate, adaptive = [sample(path, queries, v, offset, False, small)[0]
                                             for v in range(3)]
            assert baseline == candidate == adaptive and baseline[0] == len(oracle)
            assert [r[0] for r in candidate[1]] == oracle[offset:offset+SIZE]
        label = "small" if small else ("sponsored" if sponsored else "all")
        print("PASS", label, len(oracle), "first-page",
              hashlib.sha256(repr(reference).encode()).hexdigest()[:16], flush=True)
        for (v, cold), values in measurements.items():
            ms, sizes = zip(*values)
            print(("wide", "IDs first", "bounded probe")[v], "advised" if cold else "repeat",
                  "median ms", round(median(ms), 2), "median bytes", median(sizes),
                  "samples", [(round(t, 1), b) for t, b in values], flush=True)
            if cold and not min(sizes):
                print("No physical reads in at least one advised sample. Do not infer cold I/O.")


if __name__ == "__main__":
    if not __debug__ or sqlite3.sqlite_version_info < (3, 35, 0):
        raise SystemExit("Requires SQLite 3.35+ and Python assertions.")
    compare_small_fixtures()
    with tempfile.TemporaryDirectory(prefix="ijb-market-", dir=Path.cwd()) as folder:
        rehearse(Path(folder) / "market.sqlite")
