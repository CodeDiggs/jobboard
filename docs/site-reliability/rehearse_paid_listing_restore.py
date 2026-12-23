"""Rehearse restored paid listings on synthetic data with the application's own tests.

PYTHONPATH=backend:backend/tests python3 -B docs/site-reliability/rehearse_paid_listing_restore.py
No database arguments. All accounts, agreements, purchases and links are fixtures.
"""
from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
from unittest.mock import patch

from agreed_client import agreed_client
from app import create_app
from extensions import db
from scripts.check_marketplace_restore import RECORDS, compare_restore
from test_marketplace import MarketplaceTests


def backup(source, destination):
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as reader:
        with closing(sqlite3.connect(destination)) as writer:
            reader.backup(writer)


def views(snapshot, folder, config, job, owner, other, label):
    # App startup and guest acceptance can write. Open only a throwaway copy.
    path = folder / (label + "-app.db")
    backup(snapshot, path)
    app = create_app(dict(config, SQLALCHEMY_DATABASE_URI="sqlite:///" + str(path)))
    client = agreed_client(app)

    def read(route, headers=None, detail=False):
        result = client.get(route, headers=headers or {})
        if result.status_code != 200 and not (detail and result.status_code == 404):
            raise RuntimeError(f"{label}: unexpected HTTP {result.status_code}")
        if result.status_code == 404:
            return None
        return result.get_json()

    try:
        return {
            "cards": read("/api/jobs?country=US&page=1&page_size=25"),
            "detail": read(f"/api/jobs/{job}?country=US", detail=True),
            "banners": read("/api/banners?country=US"),
            "owner": read("/api/placements", owner),
            "other": read("/api/placements", other),
        }
    finally:
        with app.app_context():
            db.session.remove()
            for engine in db.engines.values():
                engine.dispose()


def rehearse(case):
    folder = Path(case.temp.name)
    source = folder / "test.db"
    reference = folder / "reference.db"
    other = case.register("another-owner", "employer")
    listing = case.draft("spotlight")
    for order in (listing, case.draft("sponsor", "")):
        case.event("checkout.session.completed", case.checkout(order))
    job = next(b["job_id"] for b in case.client.get("/api/banners").json if b["job_id"])
    # Reach the Reliability query threshold without relying on a public feed.
    with closing(sqlite3.connect(source)) as conn, conn:
        conn.execute("""WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM n WHERE i<16384)
            INSERT INTO job(id,title,country,region) SELECT -i,'Sample '||i,'US','West' FROM n""")
    backup(source, reference)
    config = {k: case.app.config[k] for k in (
        "TESTING", "JWT_SECRET_KEY", "RESUME_ENCRYPTION_KEY", "PUBLIC_APP_URL", "JOBBOARD_ENV",
        "STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET", "STRIPE_BILLING_PORTAL_CONFIGURATION")}
    config.update(PUBLIC_PREVIEW=False, LOCAL_TRANSLATION_ENABLED=False, TRANSLATOR_KEY="")
    args = folder, config, job, case.employer, other
    expected = views(reference, *args, "reference")
    case.assertEqual(expected["cards"]["total"], 16386)
    case.assertEqual(expected["cards"]["jobs"][0]["id"], job)
    case.assertEqual(expected["detail"]["title"], listing["title"])
    case.assertEqual([len(expected[k]) for k in ("banners", "owner", "other")], [2, 2, 0])
    has_paid = "paid_placements" in RECORDS
    print("Purchase comparison available", has_paid)
    cases = [
        ("equal", "", set(), False),
        ("title", "UPDATE job SET title='Changed' WHERE id=?", {"cards", "detail"}, False),
        ("description", "UPDATE job SET description='Changed' WHERE id=?", {"detail"}, False),
        ("region", "UPDATE job SET region='Elsewhere' WHERE id=?", {"cards", "detail"}, False),
        ("country", "UPDATE job SET country='Germany' WHERE id=?", {"cards", "detail"}, False),
        ("salary", "UPDATE placement SET salary_text='Changed' WHERE job_id=?", {"cards", "detail", "owner"}, False),
        ("order-title", "UPDATE placement SET title='Changed' WHERE job_id=?", {"banners", "owner"}, False),
        ("banner", "UPDATE placement SET description='Changed' WHERE plan='sponsor'", {"banners", "owner"}, False),
        ("hidden", "INSERT INTO job_origin(job_id,source,external_id,active) VALUES (?,'platsbanken','fixture',0)",
         {"cards", "detail"}, False),
        ("deadline", "UPDATE job_deadline SET expires_at=1 WHERE job_id=?", {"cards", "detail"}, True),
        ("owner", "UPDATE placement SET owner_id=(SELECT max(id) FROM user) WHERE job_id=?",
         {"owner", "other"}, True),
        ("marker", "DELETE FROM placement_payment WHERE payment_intent IN "
         "(SELECT payment_intent FROM placement WHERE job_id=?)", set(), True),
    ]
    for label, change, affected, financial in cases:
        candidate = folder / (label + ".db")
        backup(reference, candidate)
        if change:
            with closing(sqlite3.connect(candidate)) as conn, conn:
                case.assertEqual(conn.execute(change, (job,) if "?" in change else ()).rowcount, 1)
        snapshots = (reference, candidate)
        before = [hashlib.sha256(p.read_bytes()).digest() for p in snapshots]
        changed = any(compare_restore(*snapshots).values())
        observed = views(candidate, *args, label)
        surfaces = {key for key in observed if observed[key] != expected[key]}
        case.assertEqual(surfaces, affected, label)
        if has_paid:
            case.assertEqual(changed, financial, label)
        case.assertEqual(before, [hashlib.sha256(p.read_bytes()).digest() for p in snapshots])
        print(label, "record difference", changed, "view differences", ",".join(sorted(surfaces)) or "none")
    print("PASS", len(cases), "synthetic restore comparisons")


if __name__ == "__main__":
    test = MarketplaceTests()
    with patch.dict("os.environ", {"JOBBOARD_ENV": "development", "JOBBOARD_PUBLIC_PREVIEW": "false",
                                   "AZURE_TRANSLATOR_KEY": ""}), \
            patch("requests.sessions.Session.send", side_effect=AssertionError("unexpected external request")):
        try:
            test.setUp()
            rehearse(test)
        finally:
            test.doCleanups()
