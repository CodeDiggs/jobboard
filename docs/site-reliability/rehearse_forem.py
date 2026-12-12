"""Test Belgian collection handoff between two app instances on one disposable PostgreSQL."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path

from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "docs/visa-research"), str(ROOT / "backend"), str(ROOT / "backend/tests")]
from rehearse_postgres_state import cluster
from agreed_client import agreed_client
from app import create_app
from extensions import db
from utils.forem import CREDIT, LICENSE, LINK, ZONE, open_collection, store_collection

PAGE = "/api/collections/leforem"
EDITION = "2026-12-12T10:00:00+00:00"


def build(path, ids, stamp):
    day = datetime.now(ZONE).date()
    rows = [dict(numerooffreforem=str(i), titreoffre=f"Vacancy {i}", nomemployeur="Fixture",
                 datedebutdiffusion=(day - timedelta(days=1)).isoformat(),
                 datefindiffusion=(day + timedelta(days=int(i != 3))).isoformat(),
                 lieuxtravailregionnuts=["BE", "BE3"], url=LINK + str(i)) for i in ids]
    data = json.dumps(rows).encode()
    digest = hashlib.sha256(data).hexdigest()
    store_collection(path, BytesIO(data), EDITION, digest)
    os.utime(path, ns=(stamp, stamp))
    return digest


def revision(client):
    return client.get("/api/listing-version").json["revision"]


def verify(client, current):
    assert client.get("/health").json["status"] == "ok"
    page = client.get(PAGE).json
    assert (page["edition"], page["total"], page["credit"], page["license"]) == (EDITION, 1, CREDIT, LICENSE)
    assert client.get(f"{PAGE}/{current}").json["apply_url"] == LINK + str(current)
    for i in {1, 2, 3} - {current}:
        assert client.get(f"{PAGE}/{i}").status_code == 404
    download = client.get(PAGE + "/download")
    assert 'rel="license"' in download.headers["Link"]
    items = [json.loads(line) for line in download.data.splitlines()]
    assert len(items) == 1 and items[0]["terms_url"] == LICENSE and items[0]["apply_url"] == LINK + str(current)
    jobs = client.get("/api/jobs?country=BE&page=1").json
    assert (jobs["total"], jobs["total_with_collections"]) == (0, 1)


def install(source, target, expected_hash, stamp):
    # The caller supplies the current hash independently of the candidate file.
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as out:
        staged = Path(out.name)
    try:
        shutil.copyfile(source, staged)
        if hashlib.sha256(staged.read_bytes()).hexdigest() != expected_hash:
            return False
        os.utime(staged, ns=(stamp, stamp))
        assert staged.stat().st_mtime_ns == stamp
        os.replace(staged, target)
        return True
    finally:
        staged.unlink(missing_ok=True)


def rehearse(root, settings):
    uri = URL.create("postgresql+psycopg", username=settings["user"], password=settings["password"],
                     host=settings["host"], port=settings["port"], database=settings["dbname"])
    a, b = root / "blue.sqlite", root / "green.sqlite"

    def instance(path):
        app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI=uri,
                              LOCAL_TRANSLATION_ENABLED=False, FOREM_COLLECTION_PATH=path))
        return app, agreed_client(app)

    blue, old = instance(a)
    green, new = instance(b)
    base = 1_800_000_000_000_000_000
    previous = build(a, [1, 3], base)
    verify(old, 1)
    assert new.get("/health").json["status"] == "ok" and new.get(PAGE).status_code == 503
    print("Empty second collection returned 503 despite a healthy shared database.")
    shutil.copyfile(a, b)
    os.utime(b, ns=(base + 1_000_000_000, base + 1_000_000_000))
    verify(new, 1)
    assert a.read_bytes() == b.read_bytes() and revision(old) != revision(new)
    print("Identical bytes with distinct file times reported different listing revisions.")
    stale = root / "old.sqlite"
    shutil.copy2(a, stale)
    stamp = base + 2_000_000_000
    assert build(a, [2, 3], stamp) != previous
    verify(old, 2)
    verify(new, 1)
    os.utime(b, ns=(stamp, stamp))
    assert revision(new) == revision(old) and b.read_bytes() != a.read_bytes()
    print("Equal edition, file time and revision hid a withdrawn vacancy on the second app.")
    expected = hashlib.sha256(a.read_bytes()).hexdigest()
    corrupt = root / "truncated"
    corrupt.write_bytes(a.read_bytes()[:80])
    assert not install(corrupt, b, expected, stamp)
    verify(new, 1)
    with green.app_context(), open_collection() as reader:
        assert reader.execute("SELECT digest FROM publication").fetchone()[0] == previous
        assert install(a, b, expected, stamp)
        assert reader.execute("SELECT digest FROM publication").fetchone()[0] == previous
    verify(new, 2)
    assert revision(old) == revision(new)
    assert not install(stale, b, expected, stamp)
    verify(new, 2)
    print("Verified replacement preserved the open reader. Incomplete and stale copies rejected.")
    for app in (blue, green):
        with app.app_context():
            db.engine.dispose()


if __name__ == "__main__":
    if not __debug__ or os.geteuid() == 0:
        raise SystemExit("Run with assertions enabled as a non-root user.")
    binary = shutil.which("initdb")
    binaries = (Path(binary).parent if binary else
                Path(subprocess.check_output(["pg_config", "--bindir"], text=True).strip()))
    with tempfile.TemporaryDirectory(prefix="ijb-forem-") as tmp:
        root = Path(tmp)
        with cluster(root, binaries) as settings:
            rehearse(root, settings)
