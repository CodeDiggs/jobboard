"""Linux, disposable 120k jobs. Run this file with each revision's backend on PYTHONPATH."""
import hashlib
import os
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path

from app import create_app
from extensions import db
from routes.job_routes import stored_country_names, visible_places
from utils.countries import location_country


def populate(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.executescript("""
            WITH RECURSIVE temp(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM temp WHERE n<120000)
            INSERT INTO job(id,title,country,region,description,apply_url)
            SELECT n,'Role '||n,CASE WHEN n<=41951 THEN 'Sweden' WHEN n<=54006 THEN 'USA'
              WHEN n<=59494 THEN 'United Kingdom' WHEN n<=59500 THEN 'New Caledonia' ELSE 'Germany' END,
              'Region '||(n%37),replace(hex(zeroblob(1200)),'0','a'),'https://fixture.invalid/'||n FROM temp;
            INSERT INTO job_origin(job_id,source,external_id,company,active) SELECT id,
              CASE WHEN id<=41951 THEN 'platsbanken' WHEN id<=54006 THEN 'usajobs'
              WHEN id<=59494 THEN 'dfevacancies' WHEN id<=59500 THEN 'drhfpnc' ELSE 'karrierenrw' END,
              id,'Organization '||id,id%37<>0 FROM job;
            INSERT INTO job_deadline SELECT id, CASE WHEN id%13=0 THEN 1 ELSE 2000000000 END
              FROM job WHERE id%3<>0;
            INSERT INTO job_place SELECT id,CASE WHEN id%7=0 THEN 'US' ELSE 'SE' END,
              'Additional '||(id%11) FROM job WHERE id%4=0;
            INSERT INTO job_support_fact SELECT id,'sponsored' FROM job WHERE id%10=0;
        """)
        conn.execute("INSERT INTO source_refresh(source,started_ns) VALUES ('drhfpnc',?)", (time.time_ns(),))


def statement(facts):
    places = visible_places(facts)
    aliases = {raw: location_country(raw) for raw in stored_country_names() if raw != location_country(raw)}
    name = db.case(aliases, value=places.c.country, else_=places.c.country)
    query = db.select(name, db.func.count(db.distinct(places.c.id))).group_by(name).order_by(name)
    sql = query.compile(db.engine, compile_kwargs={"render_postcompile": True})
    return str(sql), tuple(sql.params[k] for k in sql.positiontup)


def read_bytes():
    for line in Path("/proc/self/io").read_text().splitlines():
        if line.startswith("read_bytes:"):
            return int(line.split()[1])
    raise RuntimeError("Linux process read accounting required")


def measure(path, query):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
        before = read_bytes()
        start = time.perf_counter()
        rows = sorted(conn.execute(*query).fetchall())
        elapsed = time.perf_counter() - start
        delta = read_bytes() - before
        return round(elapsed * 1000), round(delta / 1e6, 2), hashlib.sha256(str(rows).encode()).hexdigest()[:12]


def rehearse(root):
    path = root / "representative.sqlite"
    app = create_app(dict(TESTING=True, JOBBOARD_ENV="production",
                          SQLALCHEMY_DATABASE_URI="sqlite:///" + str(path),
                          LOCAL_TRANSLATION_ENABLED=False))
    populate(path)
    with app.app_context():
        queries = {facts: statement(facts) for facts in ((), ("sponsored",))}
        db.session.remove()
        for engine in db.engines.values():
            engine.dispose()
    print("SQLite", sqlite3.sqlite_version, "bytes", path.stat().st_size)
    for facts, query in queries.items():
        # File-specific advice only. The kernel may keep pages resident.
        with path.open("rb") as fixture:
            os.fsync(fixture.fileno())
            os.posix_fadvise(fixture.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
        cold, warm = measure(path, query), measure(path, query)
        if cold[2] != warm[2]:
            raise ValueError("Inconsistent synthetic result")
        if cold[1] == 0:
            print("No measured disk reads. Check the filesystem before interpreting this as a cold run.")
        print(facts or "all", "cold/warm (ms, MB, digest)", cold, warm)


if __name__ == "__main__":
    # Use the working directory because /tmp is often memory-backed.
    with tempfile.TemporaryDirectory(prefix="ijb-counts-", dir=Path.cwd()) as folder:
        rehearse(Path(folder))
