"""Offline, disposable state-model rehearsal. No live DB or external requests.
SQLite demonstrates atomic revision/fencing semantics only; not cross-host locks.
"""
import json
import multiprocessing as mp
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory


def connect(path):
    return sqlite3.connect(path, timeout=5, isolation_level=None)


def claim(path, token):
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        ok = c.execute('UPDATE state SET owner=?, fence=fence+1 WHERE id=1 AND owner IS NULL', (token,)).rowcount
        row = c.execute('SELECT fence, revision, document FROM state WHERE id=1').fetchone()
        c.commit()
        return row if ok else None


def read(path):
    with connect(path) as c:
        revision, document = c.execute('SELECT revision, document FROM state WHERE id=1').fetchone()
        return revision, json.loads(document)


def publish(path, token, fence, revision, document, fail=False):
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        changed = c.execute('UPDATE state SET revision=revision+1, document=? WHERE id=1 AND owner=? AND fence=? AND revision=?',
                            (json.dumps(document, sort_keys=True), token, fence, revision)).rowcount
        if fail:
            c.rollback()
            return False
        c.commit()
        return changed == 1


def release(path, token, fence):
    with connect(path) as c:
        return c.execute('UPDATE state SET owner=NULL WHERE id=1 AND owner=? AND fence=?', (token, fence)).rowcount == 1


def contender(path, ready, proceed, queue):
    ready.set()
    proceed.wait(10)
    queue.put((claim(path, 'b'), read(path)))


def run():
    with TemporaryDirectory(prefix='visa-state-fixture-') as tmp:
        path = str(Path(tmp) / 'synthetic.sqlite3')
        before = {'sources': {'fixture': {'baseline': 'a'}}, 'updates': {}, 'overrides': {}, 'verified': {}}
        after = {'sources': {'fixture': {'baseline': 'b'}}, 'updates': {'fixture-event': {'summary': 'fixture only'}},
                 'overrides': {'fixture-claim': [{'event': 'fixture-event'}]}, 'verified': {'fixture-claim': 'fixture'}}
        with connect(path) as c:
            c.execute('PRAGMA journal_mode=WAL')
            c.execute('CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL, fence INTEGER NOT NULL, owner TEXT, document TEXT NOT NULL)')
            c.execute('INSERT INTO state VALUES (1,0,0,NULL,?)', (json.dumps(before),))
        fence, rev, _ = claim(path, 'a')
        ready, go, q = mp.Event(), mp.Event(), mp.Queue()
        p = mp.Process(target=contender, args=(path, ready, go, q))
        p.start()
        assert ready.wait(5)
        go.set()
        other_claim, other_read = q.get(timeout=10)
        p.join(10)
        assert p.exitcode == 0 and other_claim is None and other_read == (0, before)
        print('PASS concurrent independent process denied ownership and read prior committed state')
        assert not publish(path, 'a', fence, rev, after, fail=True) and read(path) == (0, before)
        print('PASS interrupted atomic write preserves baseline, notices and overrides')
        assert publish(path, 'a', fence, rev, after) and read(path) == (1, after)
        assert not publish(path, 'a', fence, rev, before)
        print('PASS committed notice, baseline and overrides visible together; stale revision rejected')
        assert release(path, 'a', fence)
        next_fence, next_rev, _ = claim(path, 'b')
        assert next_fence > fence and next_rev == 1
        assert not publish(path, 'a', fence, next_rev, before) and not release(path, 'a', fence)
        assert release(path, 'b', next_fence) and read(path) == (1, after)
        print('PASS ownership fencing rejects late write/release and restart reads durable state')
        # Crash recovery is not established: a persisted owner cannot safely be stolen merely by age.
        assert claim(path, 'crashed') is not None and claim(path, 'replacement') is None
        print('LIMIT abandoned owner blocks reacquisition; require database-session lock or explicit fenced recovery')


if __name__ == '__main__':
    run()
