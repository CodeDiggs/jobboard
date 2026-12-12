"""Compare local refresh locks and a shared scheduling model on disposable PostgreSQL."""
import multiprocessing as mp
import os
from contextlib import chdir, contextmanager
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "docs/visa-research"), str(ROOT / "backend")]
from rehearse_postgres_state import cluster, connect

SOURCE = "platsbanken"
BULK = (1246315095, 1)
FREQUENT = (1246315095, 2)


def receive(pipe):
    if not pipe.poll(45):
        raise TimeoutError("Local refresh worker did not respond")
    return pipe.recv()


@contextmanager
def worker(target, *args):
    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe()
    process = ctx.Process(target=target, args=(*args, child))
    process.start()
    child.close()
    try:
        yield process, parent
    finally:
        if process.is_alive():
            process.kill()
        process.join(10)
        parent.close()


def local_attempt(settings, directory, pipe=None):
    """Run the existing scheduler with one synthetic rate-limited source and a private working directory."""
    from app import create_app
    from utils import hosted_refresh, import_jobs
    from utils.feed_common import PublisherRateLimit

    uri = URL.create("postgresql+psycopg", username=settings["user"], password=settings["password"],
                     host=settings["host"], port=settings["port"], database=settings["dbname"])
    app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI=uri, LOCAL_TRANSLATION_ENABLED=False))

    def limited(source):
        assert source == SOURCE
        if pipe is not None:
            pipe.send("collecting")
            if receive(pipe) != "release":
                raise RuntimeError("Missing release signal")
        raise PublisherRateLimit("fixture.invalid", "7200")

    with chdir(directory), patch.object(hosted_refresh, "CATALOG", {SOURCE: import_jobs.CATALOG[SOURCE]}), \
            patch.object(import_jobs, "source_rows", side_effect=limited) as fetch:
        hosted_refresh.refresh_due(app, group="bulk", retry_after={})
        if pipe is not None:
            pipe.send(fetch.call_count)
        return fetch.call_count


def control(settings, root):
    first, second, fresh = (root / d for d in ("first", "second", "fresh"))
    for folder in (first, second, fresh):
        folder.mkdir()
    with worker(local_attempt, settings, first) as (process, pipe):
        assert receive(pipe) == "collecting"
        assert local_attempt(settings, first) == 0
        assert local_attempt(settings, second) == 1
        pipe.send("release")
        assert receive(pipe) == 1
        process.join(10)
        assert process.exitcode == 0
    assert local_attempt(settings, first) == 0
    assert local_attempt(settings, fresh) == 1
    print("Observed a duplicate fetch in the second directory and a missed two-hour delay in the third.")


def lock(conn, key=BULK):
    return conn.execute("SELECT pg_try_advisory_lock(%s, %s)", key).fetchone()[0]


# As in the Visa state rehearsal, require the lock on the connection that updates the row.
OWNS_BULK = """EXISTS (SELECT FROM pg_locks WHERE locktype='advisory' AND granted
    AND pid=pg_backend_pid() AND classid=%s::oid AND objid=%s::oid AND objsubid=2)"""


def claim(conn):
    return conn.execute(f"""UPDATE schedule_fixture
        SET generation=generation+1, due_at=clock_timestamp()+interval '60 seconds'
        WHERE source=%s AND greatest(due_at, retry_at)<=clock_timestamp()
        AND {OWNS_BULK} RETURNING generation""", (SOURCE, *BULK)).fetchone()


def delay(conn, generation, seconds):
    return conn.execute(f"""UPDATE schedule_fixture
        SET retry_at=greatest(retry_at,clock_timestamp()+make_interval(secs => %s))
        WHERE source=%s AND generation=%s AND {OWNS_BULK}
        RETURNING retry_at""", (seconds, SOURCE, generation, *BULK)).fetchone()


def collector(settings, pipe):
    with connect(settings) as conn:
        assert lock(conn)
        generation, = claim(conn)
        deadline, = delay(conn, generation, 7200)
        assert delay(conn, generation, 10) == (deadline,)
        conn.execute("BEGIN")
        assert delay(conn, generation, 14400)[0] > deadline
        pipe.send((generation, deadline))
        pipe.recv()  # Parent terminates only this disposable process with the transaction open.


def backup(settings, binaries, path):
    env = {**os.environ, "PGPASSWORD": settings["password"]}
    subprocess.run([binaries / "pg_dump", "-h", settings["host"], "-p", str(settings["port"]),
                    "-U", settings["user"], "-Fc", "-t", "schedule_fixture", "-f", path,
                    settings["dbname"]], check=True, env=env, timeout=30)


def restore(settings, binaries, path, expected):
    from psycopg import sql

    with connect(settings) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(path.stem)))
    env = {**os.environ, "PGPASSWORD": settings["password"]}
    subprocess.run([binaries / "pg_restore", "-h", settings["host"], "-p", str(settings["port"]),
                    "-U", settings["user"], "--exit-on-error", "--no-owner", "--no-acl",
                    "-d", path.stem, path], check=True, env=env, timeout=30)
    with connect(dict(settings, dbname=path.stem)) as conn:
        assert lock(conn)
        if expected is None:
            assert claim(conn) == (1,)
            print("Observed the older backup permitting a poll before the later publisher deadline.")
        else:
            assert conn.execute("SELECT retry_at FROM schedule_fixture").fetchone() == (expected,)
            conn.execute("UPDATE schedule_fixture SET due_at=now()")
            assert claim(conn) is None
            print("The backup taken during the open transaction preserved the committed limit only.")


def shared(settings, root, binaries):
    before, during = root / "earlier.dump", root / "during.dump"
    with connect(settings) as conn:
        conn.execute("""CREATE TABLE schedule_fixture(
            source text PRIMARY KEY, generation bigint NOT NULL DEFAULT 0,
            due_at timestamptz NOT NULL DEFAULT now(), retry_at timestamptz NOT NULL DEFAULT now())""")
        conn.execute("INSERT INTO schedule_fixture(source) VALUES (%s)", (SOURCE,))
        assert claim(conn) is None
        backup(settings, binaries, before)
        with worker(collector, settings) as (process, pipe):
            generation, deadline = receive(pipe)
            assert generation == 1 and not lock(conn)
            assert lock(conn, FREQUENT)
            assert delay(conn, generation, 28800) is None
            assert conn.execute("SELECT retry_at FROM schedule_fixture").fetchone() == (deadline,)
            backup(settings, binaries, during)
            process.kill()
            process.join(10)
            assert process.exitcode is not None and process.exitcode != 0
        for _ in range(100):
            if lock(conn):
                break
            time.sleep(0.1)
        else:
            raise RuntimeError("The replacement could not acquire the abandoned group lock")
        assert conn.execute("SELECT retry_at FROM schedule_fixture").fetchone() == (deadline,)
        # Advance the fixture's due time only. The longer publisher limit still applies.
        conn.execute("UPDATE schedule_fixture SET due_at=now()")
        assert claim(conn) is None
        print("The replacement acquired the lock and respected the committed deadline after a crash.")
    with connect(settings) as conn:
        assert lock(conn) and claim(conn) is None
        conn.execute("UPDATE schedule_fixture SET retry_at=now()")
        assert claim(conn) == (2,)
        assert delay(conn, generation, 7200) is None
    with connect(settings) as conn:
        assert lock(conn) and claim(conn) is None
        print("One claim after expiry. Prior generation rejected. Next poll survived a clean disconnect.")
    restore(settings, binaries, before, None)
    restore(settings, binaries, during, deadline)


if __name__ == "__main__":
    if not __debug__ or os.geteuid() == 0:
        raise SystemExit("Run with assertions enabled as a non-root user.")
    binary = shutil.which("initdb")
    binaries = (Path(binary).parent if binary else
                Path(subprocess.check_output(["pg_config", "--bindir"], text=True).strip()))
    with tempfile.TemporaryDirectory(prefix="ijb-schedule-") as tmp:
        root = Path(tmp)
        with cluster(root, binaries) as settings:
            control(settings, root)
            shared(settings, root, binaries)
