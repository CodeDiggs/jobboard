"""Use disposable stores and an intercepted payment transport. No external service is needed."""
import argparse
import os
import shutil
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from unittest.mock import patch

import requests
from sqlalchemy import event
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "docs/visa-research"), str(ROOT / "backend"), str(ROOT / "backend/tests")]
import test_marketplace as fixtures
from agreed_client import agreed_client
from extensions import db
from models import EmployerBillingCustomer, Job, Placement, PlacementPayment
from rehearse_postgres_state import cluster
from render_app import create_web_app
from utils import import_jobs


def trial(url, size, timeout=False):
    engine = "postgres" if url else "sqlite"
    case = fixtures.MarketplaceTests()
    create = fixtures.create_app

    def setup(config):
        if url:
            config["SQLALCHEMY_DATABASE_URI"] = url
        config["STRIPE_SECRET_KEY"] = "sk_live_fixture"
        return create(config)

    try:
        with patch.object(fixtures, "create_app", setup):
            case.setUp()
        order = case.draft("standard")
        checkout = "/api/placements/" + order["id"] + "/checkout"
        app = case.hosted_app()
        employer, reader = agreed_client(app), agreed_client(app)
        old = dict(id="old", title="Previous", country="Sweden", region="Old")
        first, claiming, release = Event(), Event(), Event()
        calls, attempts = [], []
        session = dict(object="checkout.session", id="cs_live_fixture", livemode=True, mode="payment",
                       status="open", payment_status="unpaid", currency="usd", amount_total=order["amount"],
                       url="https://checkout.stripe.com/c/pay/fixture",
                       client_reference_id=order["id"], metadata={"placement": order["id"], "attempt": "1"})

        def provider(req, **kwargs):
            assert req.method == "POST"
            if req.url == "https://api.stripe.com/v1/customers":
                calls.append("customer")
                return fixtures.provider_response(200, {"object": "customer", "id": "cus_fixture"})
            assert req.url == "https://api.stripe.com/v1/checkout/sessions"
            calls.append("session")
            attempts.append((req.headers["Idempotency-Key"], req.body))
            if len(attempts) == 1:
                raise requests.ReadTimeout("Saved by fixture, response lost")
            assert attempts[0] == attempts[1]
            return fixtures.provider_response(200, session)

        with app.app_context():
            assert import_jobs.publish_snapshot("platsbanken", [old], 1)

            @event.listens_for(db.engine, "before_cursor_execute")
            def reservation(conn, cursor, sql, params, context, many):
                if sql.lower().startswith("update placement set"):
                    claiming.set()

        write = import_jobs.write_batch

        def hold(source, batch):
            changed = write(source, batch)
            if not first.is_set():
                first.set()
                assert release.wait(60)
            return changed

        def publish():
            rows = (dict(id=str(i), title="Role", country="Sweden", region="Area " + str(i % 37),
                         locations=[("SE", "Additional")] if i % 4 == 0 else [],
                         description="a" * 1200) for i in range(size))
            with app.app_context():
                start = time.perf_counter()
                assert import_jobs.publish_snapshot("platsbanken", rows, 2)
                return time.perf_counter() - start

        def click(client):
            start = time.perf_counter()
            response = client.post(checkout, json={"checkout_mode": "live"}, headers=case.employer)
            return response.status_code, time.perf_counter() - start, response.headers.get("Retry-After")

        def snapshot(client, total, regions):
            assert set(client.get("/api/regions?country=SE").json) == regions
            directory = client.get("/api/countries?view=directory").json
            assert next(c["count"] for c in directory if c["code"] == "SE") == total
            assert client.get("/api/jobs?country=SE&page=1&page_size=1").json["total"] == total

        with patch.object(requests.adapters.HTTPAdapter, "send", side_effect=provider), \
                patch.object(import_jobs, "write_batch", hold), ThreadPoolExecutor(2) as pool:
            writer = pool.submit(publish)
            try:
                if not first.wait(10):
                    writer.result()
                    raise AssertionError("No publication")
                pending = pool.submit(click, employer)
                assert claiming.wait(5)
                snapshot(reader, 1, {"Old"})
                assert reader.get("/api/plans").json["checkout_ready"]
                if url:
                    assert pending.result(5)[0] == 503 and calls == ["customer", "session"]
                elif timeout:
                    # Use the real production reservation budget, never a shortened test override.
                    status, elapsed, retry = pending.result(45)
                    assert (status, retry, calls) == (503, "10", [])
                    print(engine, f"reservation timed out in {elapsed:.3f}s, zero provider calls")
                    with app.app_context():
                        saved = db.session.get(Placement, order["id"])
                        assert (saved.status, saved.attempt, saved.session_id) == ("draft", 1, None)
                        assert EmployerBillingCustomer.query.count() == PlacementPayment.query.count() == 0
                        assert db.session.execute(db.text("PRAGMA busy_timeout")).scalar_one() == 10000
                else:
                    assert not pending.done() and not calls
            finally:
                release.set()
            elapsed = writer.result(120)
            if timeout:
                assert not calls
                status, wait, _ = click(employer)  # A second, deliberate action after lock release.
            else:
                status, wait, _ = pending.result(45)
            print(engine, size, f"publication {elapsed:.3f}s, lost response {status} in {wait:.3f}s", calls)
            assert status == 503 and calls == ["customer", "session"]
            with app.app_context():
                saved = db.session.get(Placement, order["id"])
                assert (saved.status, saved.attempt, saved.session_id) == ("pending", 1, None)
                assert PlacementPayment.query.count() == 0
                for connection in db.engines.values():
                    connection.dispose()

            replacement = create_web_app()
            fresh = agreed_client(replacement)
            snapshot(fresh, size, {"Area " + str(i) for i in range(37)} | {"Additional"})
            assert calls == ["customer", "session"]
            assert click(fresh)[0] == 200 and calls == ["customer", "session", "session"]
            paid = dict(session, status="complete", payment_status="paid", amount_total=order["amount"],
                        currency="usd", payment_intent="pi_fixture")

            def notify(client, kind, obj):
                body = fixtures.signed_test_event(kind, obj)
                assert client.post("/api/billing/webhook", **body).status_code == 200

            notify(fresh, "checkout.session.completed", paid)
            notify(reader, "checkout.session.completed", paid)
            with replacement.app_context():
                saved = db.session.get(Placement, order["id"])
                assert saved.status == "active" and saved.session_id == session["id"]
                assert (EmployerBillingCustomer.query.count(), PlacementPayment.query.count()) == (1, 1)
                assert Job.query.filter_by(title=order["title"]).count() == 1
                job = "/api/jobs/" + str(saved.job_id)
            assert reader.get(job).status_code == 200
            notify(fresh, "charge.refunded", dict(refunded=True, payment_intent="pi_fixture", livemode=True))
            notify(reader, "checkout.session.completed", paid)
            assert reader.get(job).status_code == fresh.get(job).status_code == 404
            with replacement.app_context():
                assert PlacementPayment.query.one().reversed
                assert db.session.get(Placement, order["id"]).status == "reversed"
            assert calls == ["customer", "session", "session"]
            print(engine, "PASS snapshots, replacement app, same session key and payload, one payment and job, reversal")
    finally:
        case.doCleanups()


if __name__ == "__main__":
    if not __debug__ or os.geteuid() == 0:
        raise SystemExit("Run with assertions enabled as a non-root user.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=41951)
    parser.add_argument("--store", choices=["sqlite", "postgres", "both"], default="both")
    parser.add_argument("--hold-through-timeout", action="store_true",
                        help="Keep the SQLite transaction open until the first reservation expires.")
    args = parser.parse_args()
    if args.size < 250 or (args.hold_through_timeout and args.store == "postgres"):
        parser.error("Use at least 250 rows. The optional lock timeout applies to SQLite only.")
    if args.store != "postgres":
        trial(None, args.size, args.hold_through_timeout)
    if args.store != "sqlite":
        if not shutil.which("initdb"):
            raise SystemExit("Add the local PostgreSQL bin directory to PATH.")
        with tempfile.TemporaryDirectory(prefix="ijb-checkout-") as tmp:
            with cluster(Path(tmp), Path(shutil.which("initdb")).parent) as cfg:
                uri = URL.create("postgresql+psycopg", username=cfg["user"], password=cfg["password"],
                                 host=cfg["host"], port=cfg["port"], database=cfg["dbname"])
                trial(uri.render_as_string(hide_password=False), args.size)
