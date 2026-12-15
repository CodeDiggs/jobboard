"""Synthetic Le Forem handoff. Test a manifest gate, never production readiness or storage."""
import hashlib
import os
import shutil
import sqlite3
import subprocess
import tempfile
from contextlib import closing
from pathlib import Path

from sqlalchemy.engine import URL

from rehearse_forem import PAGE, agreed_client, build, cluster, create_app, db, open_collection, verify
from rehearse_postgres_state import connect


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def current(conn, lock=False):
    sql = "SELECT generation, sha, stamp FROM handoff WHERE id=1"
    return conn.execute(sql + (" FOR SHARE" if lock else "")).fetchone()


def publish(conn, expected, fixture):
    # Only the builder supplies this digest. Never accept a hash from a replica.
    result = conn.execute("""UPDATE handoff SET generation=generation+1, sha=%s, stamp=%s
        WHERE id=1 AND generation=%s AND stamp<%s RETURNING generation, sha, stamp""",
        (digest(fixture), fixture.stat().st_mtime_ns, expected, fixture.stat().st_mtime_ns))
    return result.fetchone()


def matches(path, manifest):
    return (path.is_file() and path.stat().st_mtime_ns == manifest[2]
            and digest(path) == manifest[1])


def ready(conn, path, floor):
    # Point-in-time check. A restored manifest needs a separate lower bound.
    with conn.transaction():
        head = current(conn, lock=True)
        return bool(head and head[0] >= floor and matches(path, head))


def acknowledge(journal, manifest):
    # Model a builder-owned journal outside the database and replica restore
    # set. Never seed it from a recovering database or a replica.
    with closing(sqlite3.connect(journal.as_uri() + "?mode=rw", uri=True)) as log:
        log.execute("BEGIN IMMEDIATE")
        last = log.execute("SELECT generation, sha, stamp FROM accepted ORDER BY generation DESC LIMIT 1").fetchone()
        if last == manifest:
            return True
        generation, stamp = (last[0], last[2]) if last else (0, 0)
        if manifest[0] != generation + 1 or manifest[2] <= stamp:
            return False
        log.execute("INSERT INTO accepted VALUES (?, ?, ?)", manifest)
        log.commit()
        return True


def confirmed(conn, target, journal):
    # A point-in-time check. No authorization to keep serving after the file
    # disappears or to trust a journal restored with the other two stores.
    try:
        with conn.transaction(), closing(sqlite3.connect(journal.as_uri() + "?mode=ro", uri=True)) as log:
            head = current(conn, lock=True)
            accepted = log.execute(
                "SELECT generation, sha, stamp FROM accepted ORDER BY generation DESC LIMIT 1").fetchone()
            return bool(head and head == accepted and matches(target, head))
    except (sqlite3.Error, OSError):
        return False


def promote(conn, target, source, floor, after_copy=lambda: None):
    head = current(conn)
    if not head or head[0] < floor:
        return False
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "candidate"
        shutil.copyfile(source, staged)
        os.utime(staged, ns=(head[2], head[2]))
        if not matches(staged, head):
            return False
        after_copy()
        # Never hold a database lock during the transfer. A changed pointer
        # invalidates even a copy whose bytes matched when copying started.
        with conn.transaction():
            if current(conn, lock=True) != head:
                return False
            os.replace(staged, target)
    return ready(conn, target, floor)


def rehearse(root, settings):
    assert settings["host"] == "127.0.0.1"
    uri = URL.create("postgresql+psycopg", username=settings["user"], password=settings["password"],
                     host=settings["host"], port=settings["port"], database=settings["dbname"])
    target = root / "replica.sqlite"
    journal = root / "builder.sqlite"
    with closing(sqlite3.connect(journal)) as log:
        log.execute("CREATE TABLE accepted (generation INTEGER PRIMARY KEY, sha TEXT NOT NULL, stamp INTEGER NOT NULL)")
    app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI=uri, LOCAL_TRANSLATION_ENABLED=False,
                          FOREM_COLLECTION_PATH=target))
    client = agreed_client(app)
    a, b, c = (root / f"fixture-{i}.sqlite" for i in range(3))
    stamp = 1_800_000_000_000_000_000
    first = build(a, [1, 3], stamp)
    build(b, [1, 2, 3], stamp + 1_000_000_000)
    build(c, [2, 3], stamp + 2_000_000_000)
    try:
        with connect(settings) as writer, connect(settings) as replica:
            writer.execute("""CREATE TABLE handoff (id int PRIMARY KEY CHECK(id=1),
                generation bigint NOT NULL, sha text NOT NULL, stamp bigint NOT NULL)""")
            writer.execute("INSERT INTO handoff VALUES (1,0,'',0)")
            old = publish(writer, 0, a)
            assert old[0] == 1 and client.get("/health").status_code == 200
            assert client.get(PAGE).status_code == 503 and not ready(replica, target, 1)
            assert promote(replica, target, a, 1)
            assert not confirmed(replica, target, journal)
            assert acknowledge(journal, old) and confirmed(replica, target, journal)
            verify(client, 1)
            print("Healthy app with missing file blocked. Generation 1 served only vacancy 1.")

            second = publish(writer, 1, b)
            assert second[0] == 2 and acknowledge(journal, second)
            checkpoint = root / "rollback.sqlite"
            shutil.copy2(journal, checkpoint)
            assert not ready(replica, target, 1)
            third = None

            def withdraw():
                nonlocal third
                third = publish(writer, 2, c)
                assert third[0] == 3

            assert not promote(replica, target, b, 2, after_copy=withdraw)
            assert matches(target, old) and not ready(replica, target, 3)
            assert not publish(writer, 2, b)
            head = current(writer)
            assert head[0] == 3
            short = root / "partial"
            short.write_bytes(c.read_bytes()[:80])
            assert not promote(replica, target, short, 3)
            assert not promote(replica, target, a, 3)
            assert matches(target, old)
            os.utime(target, ns=(head[2], head[2]))
            assert not ready(replica, target, 3)
            print("Withdrawal during copy, stale writer, truncation and matching-time stale replica rejected.")

            with app.app_context(), open_collection() as reader:
                assert reader.execute("SELECT digest FROM publication").fetchone()[0] == first
                assert promote(replica, target, c, 3)
                assert reader.execute("SELECT digest FROM publication").fetchone()[0] == first
            verify(client, 2)
            print("Open reader kept its snapshot. New reads and licensed download excluded withdrawn and expired rows.")
            # Stop after installing the new file but before acknowledging it.
            assert ready(replica, target, 3) and not confirmed(replica, target, journal)
            assert acknowledge(journal, third) and acknowledge(journal, third)
            assert not acknowledge(journal, second) and confirmed(replica, target, journal)
            assert not confirmed(replica, target, root / "missing.sqlite")
            assert not confirmed(replica, target, short)
            target.unlink()
            assert client.get("/health").status_code == 200 and not confirmed(replica, target, journal)
            assert promote(replica, target, c, 3) and confirmed(replica, target, journal)
            verify(client, 2)
            print("Unacknowledged publication, missing or corrupt journal and live file loss blocked. Fresh copy passed.")

            # Intentional negative control. Simulate coordinated rollback in
            # this temporary database only. A digest by itself cannot see it.
            writer.execute("UPDATE handoff SET generation=%s, sha=%s, stamp=%s WHERE id=1", old)
            shutil.copy2(a, target)
            assert ready(replica, target, 0)
            assert not ready(replica, target, 3) and not promote(replica, target, a, 3)
            assert not confirmed(replica, target, journal)
            print("Joint rollback fooled hash-only readiness. Independent generation floor rejected it.")

            # Reuse the correct generation and timestamp with the wrong bytes.
            forged = (third[0], old[1], third[2])
            writer.execute("UPDATE handoff SET generation=%s, sha=%s, stamp=%s WHERE id=1", forged)
            os.utime(target, ns=(third[2], third[2]))
            assert ready(replica, target, 3) and not acknowledge(journal, forged)
            assert not confirmed(replica, target, journal)
            print("Same-number substitution fooled the generation floor. Complete journal entry rejected it.")

            # Negative control. Restore all three copies to the same prior
            # version. A journal in the same failure domain cannot detect this.
            writer.execute("UPDATE handoff SET generation=%s, sha=%s, stamp=%s WHERE id=1", second)
            shutil.copy2(b, target)
            assert not confirmed(replica, target, journal) and confirmed(replica, target, checkpoint)
            assert client.get(PAGE + "/1").status_code == 200
            print("Rolling back the journal too admitted a withdrawn vacancy. Independent retention is required.")
            writer.execute("UPDATE handoff SET generation=%s, sha=%s, stamp=%s WHERE id=1", third)
            assert promote(replica, target, c, 3) and confirmed(replica, target, journal)
            verify(client, 2)
            print("Restored generation 3. Detail, licensed download and totals rechecked.")
    finally:
        with app.app_context():
            db.engine.dispose()


if __name__ == "__main__":
    if not __debug__ or os.geteuid() == 0:
        raise SystemExit("Run with assertions enabled as a non-root user.")
    binary = shutil.which("initdb")
    binaries = (Path(binary).parent if binary else
                Path(subprocess.check_output(["pg_config", "--bindir"], text=True).strip()))
    with tempfile.TemporaryDirectory(prefix="ijb-forem-handoff-") as tmp:
        root = Path(tmp)
        with cluster(root, binaries) as settings:
            rehearse(root, settings)
