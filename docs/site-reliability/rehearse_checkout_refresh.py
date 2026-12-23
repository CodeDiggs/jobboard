"""Measure the first explicit checkout during repeat SQLite publications on disposable data."""
import argparse
import json
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from unittest.mock import patch

from sqlalchemy import event

# Prefer explicit PYTHONPATH for comparison with an archived baseline.
ROOT = Path(__file__).resolve().parents[2]
sys.path.extend([str(ROOT / "backend"), str(ROOT / "backend/tests")])
from agreed_client import agreed_client
from extensions import db
from models import Job, JobOrigin, ListingRevision, Placement, PlacementPayment, SourceRefresh
from test_marketplace import MarketplaceTests
from utils import import_jobs

SOURCE = "platsbanken"


def rows(size, changed):
    for i in range(size):
        yield dict(id=str(i), title=("Changed " if i * changed % size < changed else "Role ") + str(i),
                   country="Sweden", region="Area " + str(i % 37), company="Employer " + str(i % 101),
                   description="a" * 1200, expires_at=2_000_000_000, apply_url="https://fixture.invalid/" + str(i),
                   locations=[["SE", "Additional"]] if i % 4 == 0 else [])


def compare(case, app, size, changed, step):
    # Use a new employer and a single first click for each change fraction.
    case.employer = case.register("fixture" + str(step), "employer")
    order = case.draft("standard")
    employer, guest = agreed_client(app), agreed_client(app)
    claiming, held, release = Event(), Event(), Event()
    claim = import_jobs._claim_refresh

    writer = import_jobs.write_batch
    comparator = getattr(import_jobs, "snapshot_changes", None)
    counted = dict(checked=0, written_by_orm=0, check_seconds=0.0)

    def write(source, current):
        counted["written_by_orm"] += len(current)
        return writer(source, current)

    def check(source, current):
        counted["checked"] += len(current)
        start = time.perf_counter()
        result = comparator(source, current)
        counted["check_seconds"] += time.perf_counter() - start
        return result

    def lock(source, started_ns):
        assert claim(source, started_ns)
        held.set()
        assert release.wait(10)
        return True

    def observe(conn, cursor, sql, params, context, many):
        if sql.lower().startswith("update placement set"):
            claiming.set()

    def publish(file):
        with app.app_context():
            assert import_jobs.publish_snapshot(SOURCE, map(json.loads, file), step)
            return time.perf_counter()

    def checkout():
        start = time.perf_counter()
        response = employer.post(f"/api/placements/{order['id']}/checkout", headers=case.employer,
                                 json={"checkout_mode": "test"})
        return response, time.perf_counter() - start

    with app.app_context():
        engine = db.engine
        revision = db.session.get(ListingRevision, 1).version
    event.listen(engine, "before_cursor_execute", observe)
    try:
        with tempfile.TemporaryFile(mode="w+") as staged, patch.object(import_jobs, "_claim_refresh", lock), \
                patch.object(import_jobs, "write_batch", write), \
                patch.object(import_jobs, "snapshot_changes", check, create=True), \
                patch("utils.placement_billing.stripe_client") as stripe, ThreadPoolExecutor(2) as pool:
            for row in rows(size, changed):
                staged.write(json.dumps(row) + "\n")
            staged.seek(0)
            api = stripe.return_value.v1
            api.customers.create.return_value.id = f"cus_fixture_{step}"
            api.checkout.sessions.create.return_value.to_dict.return_value = dict(
                id=f"cs_test_fixture_{step}", livemode=False, status="open",
                mode="payment", payment_status="unpaid", currency="usd", amount_total=order["amount"],
                client_reference_id=order["id"], metadata={"placement": order["id"], "attempt": "1"},
                url="https://checkout.stripe.com/c/pay/fixture")
            publishing = pool.submit(publish, staged)
            try:
                assert held.wait(5)
                purchase = pool.submit(checkout)
                assert claiming.wait(5)
                assert guest.get("/api/plans").json["checkout_ready"]
                assert not purchase.done() and not api.mock_calls
            finally:
                resumed = time.perf_counter()
                release.set()
            elapsed = publishing.result(timeout=90) - resumed
            response, latency = purchase.result(timeout=45)
            counted["check_seconds"] = round(counted["check_seconds"], 3)
            print(size, "changed", changed, "publish-after-release", round(elapsed, 3),
                  "checkout", response.status_code, round(latency, 3), counted, flush=True)
            assert response.status_code == 200 and response.json["url"].endswith("/fixture")
            api.customers.create.assert_called_once()
            api.checkout.sessions.create.assert_called_once()
            assert api.checkout.sessions.create.call_args.kwargs["options"]["idempotency_key"] == (
                f"placement-{order['id']}-1")
    finally:
        event.remove(engine, "before_cursor_execute", observe)
    with app.app_context():
        assert db.session.get(Placement, order["id"]).status == "pending"
        assert not PlacementPayment.query.count()
        assert db.session.get(SourceRefresh, SOURCE).started_ns == step
        assert db.session.get(ListingRevision, 1).version == revision + int(changed > 0)
        jobs = Job.query.join(JobOrigin).filter(JobOrigin.source == SOURCE, JobOrigin.active.is_(True))
        assert jobs.count() == size and jobs.filter(Job.title.startswith("Changed ")).count() == changed


def run(size):
    case = MarketplaceTests()
    try:
        case.setUp()
        app = case.hosted_app()
        with app.app_context():
            assert import_jobs.publish_snapshot(SOURCE, rows(size, 0), 1)
        # Restore the same initial state before the all-changed comparison.
        compare(case, app, size, 0, 2)
        compare(case, app, size, size // 100, 3)
        with app.app_context():
            assert import_jobs.publish_snapshot(SOURCE, rows(size, 0), 4)
        compare(case, app, size, size, 5)
    finally:
        case.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=40624)
    args = parser.parse_args()
    if not __debug__ or args.size < 250:
        parser.error("Run with assertions enabled and at least 250 synthetic vacancies.")
    with patch("requests.adapters.HTTPAdapter.send", side_effect=AssertionError("Unexpected network request")):
        run(args.size)
