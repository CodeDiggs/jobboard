"""Disposable PostgreSQL visa-state model; never reads production DB settings."""
import multiprocessing as mp
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager

KEY = (1246315094, 1)
BASE = {"sources": {"fixture": {"baseline": "a"}}, "updates": {},
        "overrides": {}, "verified": {}}
AFTER = {"sources": {"fixture": {"baseline": "b"}},
         "updates": {"fixture-event": {"summary": "synthetic only"}},
         "overrides": {"fixture-claim": [{"event": "fixture-event"}]},
         "verified": {"fixture-claim": "fixture"}}


@contextmanager
def cluster(folder, binaries):
    data = folder / "pgdata"
    pw = secrets.token_urlsafe(32)
    pwfile = folder / "password"
    pwfile.write_text(pw + "\n")
    pwfile.chmod(0o600)
    try:
        subprocess.run([binaries / "initdb", "-D", data, "-U", "postgres",
                        "--auth=scram-sha-256", "--pwfile", pwfile,
                        "--encoding=UTF8", "--locale=C"], check=True, timeout=30,
                       stdout=subprocess.DEVNULL)
    finally:
        pwfile.unlink()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    ctl = [binaries / "pg_ctl", "-D", data, "-w", "-t", "30"]
    subprocess.run([*ctl, "-l", folder / "pg.log", "-o",
                    f"-h 127.0.0.1 -p {port} -c unix_socket_directories=''", "start"],
                   check=True, timeout=40, stdout=subprocess.DEVNULL)
    try:
        yield dict(host="127.0.0.1", port=port, dbname="postgres", user="postgres",
                   password=pw, connect_timeout=5, options="-c statement_timeout=5000")
    finally:
        subprocess.run([*ctl, "-m", "immediate", "stop"], check=True, timeout=40,
                       stdout=subprocess.DEVNULL)


def connect(settings):
    import psycopg
    return psycopg.connect(**settings, autocommit=True)


def acquire(c):
    if not c.execute("SELECT pg_try_advisory_lock(%s,%s)", KEY).fetchone()[0]:
        return None
    return c.execute("UPDATE visa_fixture SET fence=fence+1 WHERE id=1 "
                     "RETURNING fence, revision").fetchone()


def read(c):
    return c.execute("SELECT revision, document FROM visa_fixture WHERE id=1").fetchone()


def publish(c, fence, revision, doc):
    from psycopg.types.json import Jsonb
    # Two-int advisory lock ownership is checked on the very connection doing the CAS.
    return c.execute("""UPDATE visa_fixture SET revision=revision+1, document=%s
        WHERE id=1 AND fence=%s AND revision=%s AND EXISTS (
          SELECT 1 FROM pg_locks WHERE locktype='advisory' AND granted
            AND pid=pg_backend_pid() AND classid=%s::oid AND objid=%s::oid AND objsubid=2
        )""", (Jsonb(doc), fence, revision, *KEY)).rowcount == 1


def writer(settings, pipe):
    with connect(settings) as c:
        fence, revision = acquire(c)
        pipe.send((fence, revision))
        assert pipe.recv() == "commit"
        assert publish(c, fence, revision, AFTER)
        pipe.send("committed")
        assert pipe.recv() == "begin"
        c.execute("BEGIN")
        assert publish(c, fence, revision + 1, BASE)
        pipe.send("uncommitted")
        pipe.recv()  # Parent terminates this process before commit.


def receive(pipe):
    if not pipe.poll(10):
        raise RuntimeError("writer did not report within 10 seconds")
    return pipe.recv()


def run(settings):
    from psycopg.types.json import Jsonb
    with connect(settings) as reader, connect(settings) as replacement:
        reader.execute("CREATE TABLE visa_fixture(id int PRIMARY KEY CHECK(id=1), "
                       "revision bigint NOT NULL, fence bigint NOT NULL, document jsonb NOT NULL)")
        reader.execute("INSERT INTO visa_fixture VALUES(1,0,0,%s)", (Jsonb(BASE),))
        print("PostgreSQL", reader.execute("SHOW server_version").fetchone()[0], flush=True)
        ctx = mp.get_context("spawn")
        parent, child = ctx.Pipe()
        process = ctx.Process(target=writer, args=(settings, child))
        process.start()
        child.close()
        try:
            fence, revision = receive(parent)
            assert revision == 0 and acquire(replacement) is None
            assert read(reader) == (0, BASE)
            assert not publish(reader, fence, revision, AFTER)
            print("PASS second writer excluded; unlocked reader cannot write", flush=True)
            parent.send("commit")
            assert receive(parent) == "committed" and read(reader) == (1, AFTER)
            print("PASS baseline, notice and override committed together", flush=True)
            parent.send("begin")
            assert receive(parent) == "uncommitted" and read(reader) == (1, AFTER)
            assert acquire(replacement) is None
            process.kill()
            process.join(10)
            assert process.exitcode is not None and process.exitcode != 0
            for _ in range(100):
                owned = acquire(replacement)
                if owned is not None:
                    break
                time.sleep(0.1)
            else:
                raise AssertionError("abandoned session lock not released")
            new_fence, new_revision = owned
            assert new_fence > fence and new_revision == 1 and read(reader) == (1, AFTER)
            print("PASS crash releases session lock and rolls back uncommitted state", flush=True)
            assert not publish(replacement, fence, new_revision, BASE)
            assert not publish(replacement, new_fence, 0, BASE)
            assert not publish(reader, new_fence, new_revision, BASE)
            assert read(reader) == (1, AFTER)
            print("PASS stale fence/revision and non-owner writes rejected", flush=True)
        finally:
            if process.is_alive():
                process.kill()
            process.join(10)
            parent.close()
    with connect(settings) as fresh:
        assert read(fresh) == (1, AFTER)
        assert acquire(fresh) is not None
        print("PASS clean disconnect releases lock; committed state survives", flush=True)


def main():
    binaries = Path(subprocess.check_output(["pg_config", "--bindir"], text=True).strip())
    if not all((binaries / name).is_file() for name in ("initdb", "pg_ctl", "postgres")):
        raise SystemExit("BLOCKED: disposable PostgreSQL server binaries unavailable")
    if os.geteuid() == 0:
        raise SystemExit("BLOCKED: PostgreSQL initdb requires a non-root test user")
    with tempfile.TemporaryDirectory(prefix="visa-pg-fixture-") as tmp:
        with cluster(Path(tmp), binaries) as settings:
            run(settings)


if __name__ == "__main__":
    main()
