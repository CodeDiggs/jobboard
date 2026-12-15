"""Offline reference model: bind a collection read to independently accepted bytes.

No application, production data, external network, or PostgreSQL required.
Not a production implementation or a distributed locking protocol.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path
from statistics import median


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build(path, generation, first_id, size=24000):
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE ads (id INTEGER PRIMARY KEY, title TEXT NOT NULL)")
        db.executemany("INSERT INTO ads VALUES (?, ?)",
                       ((i, f"Synthetic {i:06d} " + "x" * 512)
                        for i in range(first_id, size + 1)))
        db.commit()
    return {"generation": generation, "sha256": digest(path.read_bytes())}


def record(path, manifest):
    staged = path.with_suffix(".new")
    staged.write_text(json.dumps(manifest), encoding="utf-8")
    os.replace(staged, path)


def install(source, target):
    staged = target.with_suffix(".new")
    shutil.copyfile(source, staged)
    os.replace(staged, target)


def manifest(path):
    return json.loads(path.read_text(encoding="utf-8"))


def point_ready(pointer, journal, replica):
    try:
        accepted = manifest(journal)
        return manifest(pointer) == accepted and digest(replica.read_bytes()) == accepted["sha256"]
    except (OSError, ValueError, KeyError):
        return False


def result(db):
    return db.execute("SELECT count(*), min(id) FROM ads").fetchone()


def path_read(replica):
    with closing(sqlite3.connect(replica.as_uri() + "?mode=ro", uri=True)) as db:
        return result(db)


def pinned_read(pointer, journal, replica, after_capture=lambda: None):
    # Capture exact bytes, not a path that can later refer to different bytes.
    # A second manifest read is a bounded reference check, not a distributed
    # transaction; a later publication cannot revoke an already admitted read.
    try:
        accepted = manifest(journal)
        if manifest(pointer) != accepted:
            return None
        data = replica.read_bytes()
        if digest(data) != accepted["sha256"]:
            return None
        after_capture()
        if manifest(journal) != accepted or manifest(pointer) != accepted:
            return None
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(data)
            db.execute("PRAGMA query_only=ON")
            return result(db)
    except (OSError, ValueError, KeyError, sqlite3.Error):
        return None


def rehearse(root):
    old, current = root / "old.sqlite", root / "current.sqlite"
    next_file, replica = root / "next.sqlite", root / "replica.sqlite"
    pointer, journal = root / "pointer.json", root / "independent-journal.json"
    one, two, three = (build(old, 1, 1), build(current, 2, 2), build(next_file, 3, 3))

    def promote(source, state):
        install(source, replica)
        record(pointer, state)
        record(journal, state)

    promote(current, two)
    assert point_ready(pointer, journal, replica)
    install(old, replica)
    assert path_read(replica) == (24000, 1)
    assert pinned_read(pointer, journal, replica) is None
    print("CONTROL: earlier readiness did not protect a later path read; stale vacancy 1 reappeared.")

    promote(current, two)
    assert pinned_read(pointer, journal, replica, lambda: install(old, replica)) == (23999, 2)
    assert pinned_read(pointer, journal, replica) is None
    print("PASS: pinned bytes excluded withdrawn vacancy; next read rejected replaced file.")

    promote(current, two)
    assert pinned_read(pointer, journal, replica, lambda: promote(next_file, three)) is None
    assert pinned_read(pointer, journal, replica) == (23998, 3)
    print("PASS: publication changed during capture; stale read rejected; fresh read passed.")

    install(old, replica)
    record(pointer, one)
    assert pinned_read(pointer, journal, replica) is None
    promote(next_file, three)
    replica.unlink()
    assert pinned_read(pointer, journal, replica) is None
    install(next_file, replica)
    journal.unlink()
    assert pinned_read(pointer, journal, replica) is None
    record(journal, three)
    assert pinned_read(pointer, journal, replica) == (23998, 3)
    print("PASS: joint pointer/file rollback, missing file and missing journal rejected; restored current bytes passed.")

    # Negative control: restoring the supposedly independent authority too
    # defeats the model. The journal must survive the other restore set.
    promote(old, one)
    assert pinned_read(pointer, journal, replica) == (24000, 1)
    promote(next_file, three)
    print("CONTROL: rollback of all three stores defeated the gate; independent retention required.")

    def timing(fn):
        values = []
        for _ in range(5):
            start = time.perf_counter()
            assert fn() == (23998, 3)
            values.append((time.perf_counter() - start) * 1000)
        return round(median(values), 3)

    print(json.dumps({"fixture_bytes": replica.stat().st_size, "rows": 23998,
                      "path_read_median_ms": timing(lambda: path_read(replica)),
                      "pinned_read_median_ms": timing(lambda: pinned_read(pointer, journal, replica)),
                      "samples_per_case": 5, "sqlite": sqlite3.sqlite_version}))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    with tempfile.TemporaryDirectory(prefix="ijb-read-gate-") as folder:
        rehearse(Path(folder))
