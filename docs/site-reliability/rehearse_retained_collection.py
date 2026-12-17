"""Offline Linux rehearsal of collection admission across process restarts.

Only the fixture publisher may advance the retained head. Separate directories
simulate different restore sets on ONE host. This is not a distributed lock.
"""
import json
import os
import resource
import shutil
import sqlite3
import sys
import tempfile
from contextlib import closing, contextmanager
from multiprocessing import get_context
from pathlib import Path

from rehearse_cached_collection_gate import make, result, sha, snapshot

MIB = 1024 * 1024
MAX_IMAGE = 16 * MIB
HEAD = "SELECT generation, digest FROM retained WHERE id = 1"


def connect(anchor, mode):
    # Never infer or recreate the retained head from restored local objects.
    return sqlite3.connect(anchor.as_uri() + "?mode=" + mode, uri=True, timeout=0)


def provision(anchor, first):
    # One-time fixture initialization only.
    anchor.touch(exist_ok=False)
    with closing(connect(anchor, "rw")) as db:
        assert db.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",)
        db.execute("PRAGMA synchronous=FULL")
        db.execute("CREATE TABLE retained(id INTEGER PRIMARY KEY CHECK(id=1), "
                   "generation INTEGER NOT NULL, digest TEXT NOT NULL)")
        db.execute("INSERT INTO retained VALUES (1, ?, ?)", first)
        db.commit()


def advance(anchor, previous, wanted, stop=None):
    """Compare both prior fields. No silent same-generation replacement."""
    if wanted[0] != previous[0] + 1:
        return False
    with closing(connect(anchor, "rw")) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("BEGIN IMMEDIATE")
        assert db.execute("PRAGMA journal_mode").fetchone() == ("delete",)
        changed = db.execute("UPDATE retained SET generation=?, digest=? "
                             "WHERE id=1 AND generation=? AND digest=?",
                             wanted + previous).rowcount
        if not changed:
            return False
        if stop == "before":
            os._exit(81)  # Deliberately terminate this disposable publisher only.
        try:
            db.commit()
        except sqlite3.OperationalError as exc:
            if stop == "contend" and exc.sqlite_errorcode == sqlite3.SQLITE_BUSY:
                return "busy"
            raise
        if stop == "after":
            os._exit(82)
        return True


def capture(path, limit):
    with path.open("rb") as f:
        size = os.fstat(f.fileno()).st_size
        if not 0 < size <= limit:
            raise ValueError("outside fixture size limit")
        data = f.read(size)
        if len(data) != size or f.read(1):
            raise ValueError("length changed")
        return data


class Reader:
    """One caller per process. Hold a shared rollback-journal lock through query."""
    def __init__(self, anchor, local):
        self.anchor, self.local = anchor, local
        self.db = self.accepted = None
        self.loads = 0
        self.failure = None

    def close(self):
        if self.db is not None:
            self.db.close()
            self.db = None

    @contextmanager
    def admission(self):
        with closing(connect(self.anchor, "ro")) as db:
            db.execute("BEGIN")
            head = db.execute(HEAD).fetchone()
            if not head or db.execute("PRAGMA journal_mode").fetchone() != ("delete",):
                raise ValueError("unavailable lock or retained head")
            for name in ("pointer", "journal"):
                if capture(self.local / name, 256) != json.dumps(head).encode():
                    raise ValueError("incomplete local restore")
            yield head

    def read(self, during_query=lambda: None, after_capture=lambda: None):
        self.failure = None
        candidate = None
        try:
            with self.admission() as wanted:
                if self.accepted and wanted != self.accepted and wanted[0] <= self.accepted[0]:
                    return None
                if self.db is not None and self.accepted == wanted:
                    during_query()
                    return result(self.db)
            # No shared lock during capture, hashing or deserialization. A writer
            # can advance here, so validate again before answering or caching.
            data = capture(self.local / "replica", MAX_IMAGE)
            if sha(data) != wanted[1]:
                return None
            after_capture()
            candidate = snapshot(data)
            del data
            with self.admission() as current:
                if current != wanted:
                    return None
                during_query()
                answer = result(candidate)
                self.close()
                self.db, self.accepted = candidate, wanted
                candidate = None
                self.loads += 1
                return answer
        except (OSError, ValueError, MemoryError, sqlite3.Error) as exc:
            self.failure = type(exc).__name__
            return None  # An older cached generation is never a fallback.
        finally:
            if candidate is not None:
                candidate.close()


def stage(local, image, version):
    shutil.copyfile(image, local / "replica")
    for name in ("pointer", "journal"):
        (local / name).write_bytes(json.dumps(version).encode())


def run_child(target, *args, expected=0):
    # Spawn a fresh interpreter with no inherited SQLite handles or cache.
    with closing(get_context("spawn").Process(target=target, args=args)) as child:
        child.start()
        child.join(20)
        if child.is_alive():
            child.kill()
            child.join()
            raise TimeoutError(target.__name__)
        assert child.exitcode == expected, (target.__name__, child.exitcode, expected)


def cold_read(anchor, local, expected):
    with closing(Reader(anchor, local)) as reader:
        assert reader.read() == expected


def competing_writer(anchor, previous, wanted):
    assert advance(anchor, previous, wanted, "contend") == "busy"


def publish(anchor, local, previous, wanted, image):
    assert advance(anchor, previous, wanted)
    stage(local, image, wanted)


def memory_test(root, previous, wanted):
    anchor, local = root / "pressure.sqlite", root / "scratch"
    local.mkdir()
    provision(anchor, previous)
    stage(local, root / "2", previous)
    cap = 128 * MIB
    hard = resource.getrlimit(resource.RLIMIT_AS)[1]
    resource.setrlimit(resource.RLIMIT_AS, (cap, hard))
    with closing(Reader(anchor, local)) as reader:
        assert reader.read() == (23999, 2)
        stage(local, root / "3", wanted)
        assert advance(anchor, previous, wanted)
        # Leave too little virtual space for the captured 14 MB image.
        size = int(Path("/proc/self/statm").read_text().split()[0]) * os.sysconf("SC_PAGE_SIZE")
        tight = size + 4 * MIB
        assert tight < cap
        try:
            resource.setrlimit(resource.RLIMIT_AS, (tight, hard))
            assert reader.read() is None and reader.failure == "MemoryError", reader.failure
            assert reader.loads == 1
        finally:
            resource.setrlimit(resource.RLIMIT_AS, (cap, hard))
        assert reader.read() == (23998, 3) and reader.loads == 2
        assert reader.read() == (23998, 3) and reader.loads == 2
        peak = next(s for s in Path("/proc/self/status").read_text().splitlines()
                    if s.startswith("VmHWM:"))
        print("PASS rejected allocation failure and recovered", {"cap_MiB": 128,
              "tight_bytes": tight, "process_peak_KiB": int(peak.split()[1])})


def rehearse(root):
    local, anchor = root / "restored", root / "retained.sqlite"
    local.mkdir()
    first, second, third = [make(root / str(i), i) for i in (1, 2, 3)]
    print(sys.version.split()[0], sqlite3.sqlite_version, (root / "3").stat().st_size)
    provision(anchor, first)
    backup = root / "old-anchor"
    shutil.copyfile(anchor, backup)  # Only copy closed, idle fixtures.
    stage(local, root / "1", first)
    run_child(cold_read, anchor, local, (24000, 1))
    run_child(advance, anchor, first, second, "before", expected=81)
    run_child(cold_read, anchor, local, (24000, 1))
    run_child(advance, anchor, first, second, "after", expected=82)
    run_child(cold_read, anchor, local, None)
    assert not advance(anchor, first, second)
    assert not advance(anchor, second, (2, first[1]))
    assert not advance(anchor, second, (4, third[1]))
    assert not advance(anchor, (2, first[1]), third)
    stage(local, root / "2", second)
    run_child(cold_read, anchor, local, (23999, 2))
    stage(local, root / "1", first)
    run_child(cold_read, anchor, local, None)
    stage(local, root / "1", (2, first[1]))
    run_child(cold_read, anchor, local, None)
    stage(local, root / "1", second)
    run_child(cold_read, anchor, local, None)
    print("PASS pre/post-commit exit, stale writer, skipped generation, cold rollback and digest")

    stage(local, root / "2", second)
    with closing(Reader(anchor, local)) as reader:
        def compete():
            run_child(competing_writer, anchor, second, third)

        assert reader.read(compete) == (23999, 2)
        assert reader.read(compete) == (23999, 2) and reader.loads == 1
        saved = root / "held"
        anchor.rename(saved)
        assert reader.read() is None and not anchor.exists()
        run_child(cold_read, anchor, local, None)
        assert not anchor.exists()
        anchor.write_bytes(b"damaged")
        assert reader.read() is None
        saved.replace(anchor)
        assert reader.read() == (23999, 2)
        assert advance(anchor, second, third)
        assert reader.read() is None  # Nothing local is current yet.
        (local / "pointer").write_bytes(json.dumps(third).encode())
        assert reader.read() is None  # Interrupted local staging.
        (local / "journal").write_bytes(json.dumps(third).encode())
        assert reader.read() is None  # Current metadata, old bytes.
        with (local / "replica").open("wb") as f:
            f.truncate(MAX_IMAGE + 1)
        assert reader.read() is None and reader.failure == "ValueError"
        stage(local, root / "3", third)
        assert reader.read() == (23998, 3) and reader.loads == 2
        shutil.copyfile(root / "1", local / "replica")
        assert reader.read() == (23998, 3)
        run_child(cold_read, anchor, local, None)
    print("PASS cold/warm commit contention, missing and damaged head, torn staging and size limit")
    # The publisher must be able to finish during expensive cold capture.
    # Its replacement leaves consistent markers, so comparing only the two
    # local files or returning the first verified bytes would be wrong.
    other = root / "concurrent.sqlite"
    provision(other, second)
    stage(local, root / "2", second)
    with closing(Reader(other, local)) as reader:
        def publish_during_capture():
            run_child(publish, other, local, second, third, root / "3")

        assert reader.read(after_capture=publish_during_capture) is None
        assert reader.loads == 0 and reader.db is None
        assert reader.read() == (23998, 3)
        with closing(connect(other, "rw")) as db:
            assert db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
        assert reader.read() is None
    print("PASS publisher advanced during capture, superseded bytes and WAL admission refused")
    run_child(memory_test, root, second, third)

    stage(local, root / "1", first)
    run_child(cold_read, anchor, local, None)
    backup.replace(anchor)
    run_child(cold_read, anchor, local, (24000, 1))
    print("CONTROL restoring every store including the retained head admits withdrawn row 1")


if __name__ == "__main__":
    if not __debug__ or not sys.platform.startswith("linux"):
        raise SystemExit("Use Linux with Python assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="ijb-retained-") as folder:
        rehearse(Path(folder).resolve())
