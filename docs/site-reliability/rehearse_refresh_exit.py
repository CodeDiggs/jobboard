"""Exercise an unclean importer exit with only a disposable database and an intercepted first click."""
import multiprocessing
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from unittest.mock import patch

from sqlalchemy import event

from rehearse_checkout_refresh import SOURCE, MarketplaceTests, agreed_client, db, import_jobs, rows
from app import create_app
from models import Job, JobOrigin, ListingRevision, Placement, PlacementPayment, SourceRefresh
from render_app import create_web_app

SIZE = 3000


def edits():
    for index, row in enumerate(rows(SIZE, 0)):
        if index % 2:
            row["title"] = "Edited"
        yield row


def importer(directory, held, stop):
    # Only the spawned child may exit without running SQLAlchemy cleanups.
    assert __name__ == "__mp_main__" and multiprocessing.parent_process() is not None
    path = Path(directory) / "test.db"
    assert path.is_file() and path.parent.joinpath("fixture-only").is_file()
    app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite:///" + str(path)))
    write = import_jobs.write_batch

    def interrupt(source, changes):
        changed = write(source, changes)
        if str(SIZE - 1) in changes:
            assert Job.query.filter_by(title="Edited").count() == SIZE // 2
            print("Uncommitted changed titles", SIZE // 2, "WAL bytes", Path(str(path) + "-wal").stat().st_size,
                  flush=True)
            held.set()
            assert stop.wait(15)
            os._exit(42)
        return changed

    with app.app_context(), patch.object(import_jobs, "write_batch", interrupt), \
            patch("requests.adapters.HTTPAdapter.send", side_effect=AssertionError("Unexpected network request")):
        @event.listens_for(db.engine, "begin")
        def small_cache(conn):
            conn.exec_driver_sql("PRAGMA cache_size=48")

        import_jobs.publish_snapshot(SOURCE, edits(), 2)
        raise AssertionError("Expected to interrupt the import before commit")


def check(case):
    order = case.draft("standard")
    app = case.hosted_app()
    buyer, guest = agreed_client(app), agreed_client(app)
    ctx = multiprocessing.get_context("spawn")
    held, stop, waiting = ctx.Event(), ctx.Event(), Event()
    with app.app_context():
        assert import_jobs.publish_snapshot(SOURCE, rows(SIZE, 0), 1)
        version = db.session.get(ListingRevision, 1).version

        @event.listens_for(db.engine, "before_cursor_execute")
        def reserve(conn, cursor, sql, params, context, many):
            if sql.lower().startswith("update placement set"):
                waiting.set()

    def visible(client, title):
        page = client.get("/api/jobs?country=SE&page=1&page_size=1").json
        assert page["total"] == SIZE and page["jobs"][0]["title"] == title
        assert client.get("/api/plans").json["checkout_ready"]

    Path(case.temp.name, "fixture-only").touch()
    child = ctx.Process(target=importer, args=(case.temp.name, held, stop))
    with patch("utils.placement_billing.stripe_client") as stripe, ThreadPoolExecutor(1) as pool:
        api = stripe.return_value.v1
        api.customers.create.return_value.id = "cus_test_fixture"
        api.checkout.sessions.create.return_value.to_dict.return_value = dict(
            mode="payment", payment_status="unpaid", currency="usd", amount_total=order["amount"],
            client_reference_id=order["id"], metadata={"placement": order["id"], "attempt": "1"},
            id="cs_test_fixture", livemode=False, status="open", url="https://checkout.stripe.com/c/pay/fixture")
        child.start()
        try:
            assert held.wait(25)
            purchase = pool.submit(buyer.post, f"/api/placements/{order['id']}/checkout", headers=case.employer,
                                   json={"checkout_mode": "test"})
            assert waiting.wait(5)
            visible(guest, f"Role {SIZE - 1}")
            assert not purchase.done() and not api.mock_calls
        finally:
            begin = time.perf_counter()
            stop.set()
            child.join(10)
        assert child.exitcode == 42
        response = purchase.result(timeout=10)
        assert response.status_code == 200 and response.json["url"].endswith("/fixture")
        print("Child exit 42. Pending checkout returned 200 after release in", round(time.perf_counter() - begin, 3), "s")
        with app.app_context():
            db.engine.dispose()

        fresh = create_web_app()
        reader = agreed_client(fresh)
        visible(reader, f"Role {SIZE - 1}")
        with fresh.app_context():
            assert db.session.execute(db.text("PRAGMA integrity_check")).scalar_one() == "ok"
            assert not db.session.execute(db.text("PRAGMA foreign_key_check")).all()
            assert db.session.get(SourceRefresh, SOURCE).started_ns == 1
            assert db.session.get(ListingRevision, 1).version == version
            assert not Job.query.filter_by(title="Edited").count()
            assert JobOrigin.query.filter_by(source=SOURCE, active=True).count() == SIZE
            saved = db.session.get(Placement, order["id"])
            assert (saved.status, saved.attempt, saved.session_id) == ("pending", 1, "cs_test_fixture")
            assert not PlacementPayment.query.count()
        with fresh.app_context():
            assert import_jobs.publish_snapshot(SOURCE, edits(), 3)
            assert db.session.get(ListingRevision, 1).version == version + 1
            assert Job.query.filter_by(title="Edited").count() == SIZE // 2
        visible(reader, "Edited")
        api.customers.create.assert_called_once()
        api.checkout.sessions.create.assert_called_once()
        assert api.checkout.sessions.create.call_args.kwargs["options"]["idempotency_key"] == (
            f"placement-{order['id']}-1")
        print("Integrity and old version passed. Replacement published once. One customer and session, no payment.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    case = MarketplaceTests()
    try:
        with patch("requests.adapters.HTTPAdapter.send", side_effect=AssertionError("Unexpected network request")):
            case.setUp()
            check(case)
    finally:
        case.doCleanups()
