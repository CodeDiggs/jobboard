"""Offline one-generation verified SQLite cache; no live data or network.

The lock models local admission only, not distributed publication authority.
"""
import hashlib
import json
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path
from statistics import median
from threading import RLock


def sha(data):
    return hashlib.sha256(data).hexdigest()


def make(path, generation):
    with closing(sqlite3.connect(path)) as db:
        db.execute('CREATE TABLE ads (id INTEGER PRIMARY KEY, title TEXT)')
        db.executemany('INSERT INTO ads VALUES (?, ?)',
                       ((i, 'Synthetic ' + 'x' * 512) for i in range(generation, 24001)))
        db.commit()
    return (generation, sha(path.read_bytes()))


def read_manifest(path):
    return tuple(json.loads(path.read_text()))


def result(db):
    return db.execute('SELECT count(*), min(id) FROM ads').fetchone()


def snapshot(data):
    db = sqlite3.connect(':memory:', check_same_thread=False)
    try:
        db.deserialize(data)
        db.execute('PRAGMA query_only=ON')
        return db
    except Exception:
        db.close()
        raise


class Gate:
    def __init__(self, pointer, journal, replica):
        self.pointer, self.journal, self.replica = pointer, journal, replica
        self.lock = RLock()
        self.accepted = None
        self.db = None
        self.loads = 0

    def close(self):
        with self.lock:
            if self.db is not None:
                self.db.close()
                self.db = None

    def read(self, after_capture=lambda: None):
        with self.lock:
            try:
                wanted = read_manifest(self.journal)
                if read_manifest(self.pointer) != wanted:
                    return None
                if self.accepted and (wanted[0] < self.accepted[0] or
                        (wanted[0] == self.accepted[0] and wanted != self.accepted)):
                    return None
                if self.db is not None and wanted == self.accepted:
                    return result(self.db)
                data = self.replica.read_bytes()
                if sha(data) != wanted[1]:
                    return None
                after_capture()
                if read_manifest(self.pointer) != wanted or read_manifest(self.journal) != wanted:
                    return None
                candidate = snapshot(data)
                try:
                    answer = result(candidate)
                except Exception:
                    candidate.close()
                    raise
                self.close()
                self.db, self.accepted = candidate, wanted
                self.loads += 1
                return answer
            except (OSError, ValueError, TypeError, IndexError, sqlite3.Error):
                return None


def rehearse(root):
    files = [root / f'g{i}.sqlite' for i in (1, 2, 3)]
    states = [make(p, i) for i, p in enumerate(files, 1)]
    pointer, journal, replica = (root / p for p in ('pointer', 'journal', 'replica.sqlite'))

    def promote(i):
        replica.write_bytes(files[i-1].read_bytes())
        for p in (pointer, journal):
            p.write_text(json.dumps(states[i-1]))

    def expect(i):
        return (24001-i, i)

    promote(2)
    gate = Gate(pointer, journal, replica)
    try:
        assert gate.read() == expect(2) and gate.loads == 1
        replica.write_bytes(files[0].read_bytes())
        assert gate.read() == expect(2) and gate.loads == 1
        cold = Gate(pointer, journal, replica)
        try:
            assert cold.read() is None
        finally:
            cold.close()
        print('PASS cached accepted bytes survive path substitution; cold reader rejects stale bytes')
        journal.unlink()
        assert gate.read() is None
        promote(2)
        assert gate.read() == expect(2)
        promote(1)
        assert gate.read() is None
        cold = Gate(pointer, journal, replica)
        try:
            assert cold.read() == expect(1)
        finally:
            cold.close()
        print('CONTROL joint rollback rejected by running generation floor, admitted after cold restart')
        promote(3)
        replica.write_bytes(files[1].read_bytes())
        assert gate.read() is None
        promote(3)
        assert gate.read(lambda: promote(2)) is None
        promote(3)
        assert gate.read() == expect(3) and gate.loads == 2
        forged = (3, states[0][1])
        for p in (pointer, journal):
            p.write_text(json.dumps(forged))
        assert gate.read() is None
        promote(3)
        assert gate.read() == expect(3)
        print('PASS corrupt new generation, changed capture authority, same-generation digest substitution rejected')
        def baseline():
            data = replica.read_bytes()
            assert sha(data) == states[2][1]
            with closing(snapshot(data)) as db:
                return result(db)
        def timing(fn):
            values = []
            for _ in range(15):
                start = time.perf_counter()
                assert fn() == expect(3)
                values.append((time.perf_counter()-start)*1000)
            return round(median(values), 3)
        print(json.dumps({'fixture_bytes': replica.stat().st_size,
                          'full_copy_ms': timing(baseline),
                          'cached_ms': timing(gate.read), 'samples': 15,
                          'verified_loads': gate.loads, 'sqlite': sqlite3.sqlite_version}))
    finally:
        gate.close()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    with tempfile.TemporaryDirectory(prefix='ijb-cached-gate-') as folder:
        rehearse(Path(folder))
