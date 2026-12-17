"""Replay the first customer and session writes on disposable Marketplace databases.

Run with PYTHONPATH=backend:backend/tests on a checkout of the revision under test.
Uses application fixtures and simulated provider events only. No input database.
"""
from contextlib import closing, contextmanager
import hashlib
import inspect
import io
import os
from pathlib import Path
import sqlite3
import time
from types import SimpleNamespace
from unittest.mock import patch

from agreed_client import agreed_client
from app import create_app
from extensions import db
from scripts.check_marketplace_restore import compare_restore
from test_marketplace import MarketplaceTests, pdf, signed_test_event
from check_billing_customers import compare_customers


def snapshot(source, copy):
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as reader:
        with closing(sqlite3.connect(copy)) as writer:
            reader.backup(writer)


@contextmanager
def restored(case, path):
    # Only paths created by the fixture are opened by the application.
    app = create_app({**case.app.config, "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(path)})
    try:
        yield agreed_client(app)
    finally:
        with app.app_context():
            db.session.remove()
            for engine in db.engines.values():
                engine.dispose()


def portal(case, client, linked):
    with patch("utils.employer_billing.stripe_client") as provider:
        create = provider.return_value.v1.billing_portal.sessions.create
        create.return_value.url = "https://billing.stripe.com/p/session/fixture"
        response = client.post("/api/billing/portal", headers=case.employer)
        case.assertEqual(response.status_code, 200 if linked else 409)
        if linked:
            create.assert_called_once()
            case.assertEqual(create.call_args.args[0]["customer"], "cus_fixture")
        else:
            create.assert_not_called()
        case.assertEqual(client.post("/api/billing/portal", headers=case.seeker).status_code, 403)
        return response.status_code


def fixture_key(mode):
    return "sk_" + mode + "_fixture"


def documents(case, client, other, paid, phase, linked):
    """Document lookup and portal access use independent evidence."""
    path = "/api/placements/" + paid["client_reference_id"] + "/payment-document"
    code = portal(case, client, linked)
    with patch("utils.employer_billing.stripe_client") as provider:
        case.assertEqual(client.post("/api/billing/portal", headers=other).status_code, 409)
        case.assertEqual(client.get(path, headers=other).status_code, 404)
        case.assertEqual(client.get(path, headers=case.seeker).status_code, 403)
        # This employer has a customer only in the original fixture mode.
        opposite = "test" if paid["livemode"] else "live"
        with patch.dict(client.application.config, STRIPE_SECRET_KEY=fixture_key(opposite)):
            case.assertEqual(client.get(path, headers=case.employer).status_code, 404)
            case.assertEqual(client.post("/api/billing/portal", headers=case.employer).status_code, 409)
        provider.assert_not_called()
        if phase == "pending":
            case.assertEqual(client.get(path, headers=case.employer).status_code, 404)
            provider.assert_not_called()
        else:
            invoice = {"status": "paid", "hosted_invoice_url": "https://invoice.stripe.com/i/fixture"}
            charge = {"receipt_url": "https://pay.stripe.com/receipts/fixture"}
            intent = {"id": paid["payment_intent"], "latest_charge": charge}
            retrieve = provider.return_value.v1.checkout.sessions.retrieve
            for document, url in ((invoice, invoice["hosted_invoice_url"]), (None, charge["receipt_url"])):
                retrieve.return_value.to_dict.return_value = {
                    **paid, "invoice": document, "payment_intent": intent}
                result = client.get(path, headers=case.employer)
                case.assertEqual(result.status_code, 200)
                case.assertEqual(result.json, {"url": url})
                case.assertEqual(retrieve.call_args.args[0], paid["id"])
                provider.assert_called_with(read_only=True)
            case.assertEqual(retrieve.call_count, 2)
            provider.return_value.v1.billing_portal.sessions.create.assert_not_called()
    # Neither invoice nor receipt retrieval should create a customer link.
    case.assertEqual(portal(case, client, linked), code)
    return code


def withdraw_fixture(case, client, other, order_id, job_id):
    """Check a real fixture upload, employer grant and withdrawal before refund."""
    content = pdf()
    response = client.put("/api/me/resume", headers=case.seeker,
                          data={"resume": (io.BytesIO(content), "fixture.pdf")})
    case.assertEqual(response.status_code, 200)
    original = client.get("/api/me/resume/download", headers=case.seeker)
    case.assertEqual(original.status_code, 200)
    case.assertTrue(original.data.startswith(b"%PDF-"))
    sent = client.post(f"/api/jobs/{job_id}/applications", headers=case.seeker, json={
        "name": "Fixture", "consent": True, "resume_version": response.json["resume"]["version"]})
    case.assertEqual(sent.status_code, 201)
    app_id = sent.json["id"]
    link = f"/api/placements/{order_id}/applications/{app_id}/resume"
    document = client.get(link, headers=case.employer)
    case.assertEqual(document.status_code, 200)
    case.assertEqual(document.data, original.data)
    case.assertEqual(document.headers["Cache-Control"], "private, no-store")
    case.assertEqual(client.get(link, headers=other).status_code, 404)
    case.assertEqual(client.get(link, headers=case.seeker).status_code, 403)
    case.assertEqual(client.delete("/api/me/applications/" + app_id, headers=case.seeker).status_code, 200)
    case.assertEqual(client.get(link, headers=case.employer).status_code, 404)
    case.assertEqual(client.get("/api/me/resume/download", headers=case.seeker).data, original.data)
    return link


def first_checkout(case, order, early, later, mode):
    source = Path(case.temp.name) / "test.db"
    opened = dict(id=f"cs_{mode}_fixture", status="open", mode="payment", livemode=(mode == "live"),
                  client_reference_id=order["id"], metadata={"placement": order["id"], "attempt": "1"},
                  payment_status="unpaid", amount_total=order["amount"], currency="usd",
                  customer="cus_fixture", url="https://checkout.stripe.com/c/pay/fixture")

    def customer(params, *, options):
        snapshot(source, early)  # Reservation and customer reference committed, no customer ID.
        case.assertEqual(options["idempotency_key"], "jobboard-customer-" + params["metadata"]["jobboard_billing_id"])
        return SimpleNamespace(id=opened["customer"])

    def session(params, *, options):
        snapshot(source, later)  # Customer committed, no session ID.
        case.assertEqual(params["customer"], opened["customer"])
        case.assertEqual(options["idempotency_key"], "placement-" + order["id"] + "-1")
        return SimpleNamespace(to_dict=lambda: opened.copy())

    with patch("utils.placement_billing.stripe_client") as provider:
        api = provider.return_value.v1
        api.customers.create.side_effect = customer
        api.checkout.sessions.create.side_effect = session
        response = case.client.post(f"/api/placements/{order['id']}/checkout", headers=case.employer,
                                    json={"checkout_mode": mode})
        case.assertEqual(response.status_code, 200)
        api.customers.create.assert_called_once()
        api.checkout.sessions.create.assert_called_once()
    return {**opened, "status": "complete", "payment_intent": "pi_fixture"}


def compare(case, reference, candidate, linked, extended):
    def digests():
        return [hashlib.sha256(p.read_bytes()).digest() for p in (reference, candidate)]

    before = digests()
    options = {"include_listing_content": True, "include_pending_checkouts": True} if extended else {}
    legacy = compare_restore(reference, candidate, **options)
    case.assertFalse(any(legacy.values()), "Unexpected order, content, grant or reversal differences")
    flags = compare_customers(reference, candidate)
    case.assertEqual({k: v for k, v in flags.items() if v}, {} if linked else {
        "reference_only_links": 1, "candidate_only_links": 1,
        "candidate_links_for_review": 1, "candidate_orders_without_link": 1})
    case.assertEqual(before, digests())


def rehearse(case, plan, mode):
    case.app.config["STRIPE_SECRET_KEY"] = fixture_key(mode)
    other = case.register("unrelated", "employer")
    withdrawals = {}
    root = Path(case.temp.name)
    early, later = root / "early.db", root / "later.db"
    order = case.draft(plan, "" if plan == "sponsor" else "US")
    waiting = first_checkout(case, order, early, later, mode)
    paid = {**waiting, "payment_status": "paid"}
    extended = "include_pending_checkouts" in inspect.signature(compare_restore).parameters
    # Keep entitlement timestamps equal. This fixture isolates the customer link.
    now = int(time.time())

    def deliver(client, kind, payload):
        with patch("utils.placement_billing.time.time", return_value=now):
            response = client.post("/api/billing/webhook", **signed_test_event(kind, payload))
        case.assertEqual(response.status_code, 200)

    with restored(case, early) as first, restored(case, later) as second:
        copies = [(case.client, root / "test.db"), (first, early), (second, later)]
        for phase, events in (
            ("pending", [("checkout.session.completed", waiting)] * 2),
            ("paid", [("checkout.session.async_payment_succeeded", paid)] * 2 +
                     [("checkout.session.async_payment_failed", waiting)]),
            ("reversed", [("charge.refunded", {"refunded": True, "payment_intent": "pi_fixture", "livemode": paid["livemode"]})] * 2 +
                         [("checkout.session.async_payment_succeeded", paid)]),
        ):
            files, codes = [], []
            for index, (client, path) in enumerate(copies):
                for kind, obj in events:
                    deliver(client, kind, obj)
                copy = root / f"{phase}-{index}.db"
                snapshot(path, copy)
                files.append(copy)
                codes.append(documents(case, client, other, paid, phase, index != 1))
                with closing(sqlite3.connect(copy)) as store:
                    status, session_id, job_id = store.execute("SELECT status, session_id, job_id FROM placement").fetchone()
                    markers = store.execute("SELECT reversed FROM placement_payment").fetchall()
                    case.assertEqual(status, "active" if phase == "paid" else phase)
                    case.assertEqual(markers, [] if phase == "pending" else [(int(phase == "reversed"),)])
                    if phase != "pending":
                        case.assertEqual(session_id, waiting["id"])
                active = phase == "paid"
                banners = client.get("/api/banners?country=US").get_json()
                case.assertEqual(len(banners), int(active and plan in ("spotlight", "sponsor")))
                cards = client.get("/api/jobs?country=US&page=1&page_size=25").get_json()
                case.assertEqual(cards["total"], 1 + int(active and plan != "sponsor"))
                if phase == "paid" and plan != "sponsor":
                    withdrawals[index] = withdraw_fixture(case, client, other, order["id"], job_id)
                if phase == "reversed" and plan != "sponsor":
                    case.assertEqual(client.get(withdrawals[index], headers=case.employer).status_code, 404)
                    case.assertEqual(client.get(f"/api/jobs/{job_id}", headers=case.employer).status_code, 404)
            for index in (1, 2):
                # Old versions lack both the pending checker and delayed-session recovery.
                if extended or phase != "pending":
                    compare(case, files[0], files[index], index == 2, extended)
            print("simulated", mode, plan, phase, "portal reference/early/later", *codes, "extended checks", extended)
    print("PASS simulated", mode, plan, "only the earlier snapshot needs customer reconciliation")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    with patch.dict(os.environ, {"JOBBOARD_ENV": "development", "JOBBOARD_PUBLIC_PREVIEW": "false",
                                 "AZURE_TRANSLATOR_KEY": ""}), \
            patch("socket.socket.connect", side_effect=AssertionError("Unexpected network connection")):
        for environment in ("test", "live"):
            for offer in ("standard", "featured", "spotlight", "sponsor"):
                test = MarketplaceTests()
                try:
                    test.setUp()
                    rehearse(test, offer, environment)
                finally:
                    test.doCleanups()
