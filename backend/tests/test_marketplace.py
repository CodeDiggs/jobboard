import hashlib
import hmac
import io
import json
import os
import sqlite3
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs

import pikepdf
import requests
from cryptography.fernet import Fernet
from sqlalchemy import event
from stripe.billing_portal import Configuration

from agreed_client import agreed_client, signup
from app import create_app
from extensions import db
from models import ApplicantResume, EmployerBillingCustomer, Job, JobApplication, Placement, PlacementPayment
from render_app import create_web_app
from scripts.check_marketplace_restore import compare_restore, main as check_restore
from scripts.count_placement_activity import count_activity
from utils.local_database import private_database


def pdf(pages=1):
    out = io.BytesIO()
    with pikepdf.new() as doc:
        for _ in range(pages):
            doc.add_blank_page()
        doc.save(out)
    return out.getvalue()


def signed_test_event(kind, obj, *, event_id="evt_fixture"):
    raw = json.dumps({"id": event_id, "object": "event", "type": kind, "livemode": obj.get("livemode", False),
                      "data": {"object": obj}}).encode()
    stamp = str(int(time.time()))
    sig = hmac.new(b"whsec_fixture", stamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
    return dict(data=raw, content_type="application/json", headers={"Stripe-Signature": f"t={stamp},v1={sig}"})


def provider_response(status, body, **headers):
    response = requests.Response()
    response.status_code = status
    response.headers.update(headers)
    response._content = json.dumps(body).encode()
    return response


def open_checkout_session(key, amount, session_id, *, live=False, url="https://checkout.stripe.com/c/pay/fixture"):
    return dict(object="checkout.session", id=session_id, livemode=live, mode="payment", status="open",
                payment_status="unpaid", currency="usd", amount_total=amount, url=url,
                client_reference_id=key, metadata={"placement": key, "attempt": "1"})


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite:///" + self.temp.name + "/test.db",
            JWT_SECRET_KEY="fixture-key-for-jobboard-accounts-testing", RESUME_ENCRYPTION_KEY=Fernet.generate_key(),
            STRIPE_SECRET_KEY="sk_test_fixture", STRIPE_WEBHOOK_SECRET="whsec_fixture", STRIPE_BILLING_PORTAL_CONFIGURATION="bpc_fixture",
            PUBLIC_APP_URL="https://board.example"))
        self.client = agreed_client(self.app)
        self.employer = self.register("purchaser", "employer")
        self.seeker = self.register("applicant", "seeker")
        with self.app.app_context():
            db.session.add(Job(title="Legacy vacancy", country="USA", region="New Jersey", apply_url="https://publisher.example/apply"))
            db.session.commit()

    def register(self, name, role):
        r = self.client.post("/api/register", json=signup(self.client, role=role, email=name+"@example.invalid", password="long-fixture-password"))
        self.assertEqual(r.status_code, 201, r.data)
        return {"Authorization": "Bearer " + r.json["access_token"]}

    def draft(self, plan="spotlight", country="US", **extra):
        data = dict(plan=plan, title="Systems instructor", company="Fixture School", description="Teaching position.",
                    region="New Jersey", country=country, salary_text="USD 65,000–80,000", url="https://sponsor.example/")
        r = self.client.post("/api/placements", json={**data, **extra}, headers=self.employer)
        self.assertEqual(r.status_code, 201, r.data)
        return r.json

    def checkout(self, order):
        session = open_checkout_session(order["id"], order["amount"], "cs_test_" + order["id"])
        with patch("utils.placement_billing.stripe.StripeClient") as client:
            client.return_value.v1.customers.create.return_value.id = "cus_purchaser"
            sessions = client.return_value.v1.checkout.sessions
            sessions.create.return_value.to_dict.return_value = session
            sessions.retrieve.return_value.to_dict.return_value = session
            for _ in range(2):
                r = self.client.post("/api/placements/" + order["id"] + "/checkout", headers=self.employer)
                self.assertEqual(r.json, {"url": session["url"]})
            params = sessions.create.call_args.args[0]
            self.assertEqual(params["line_items"][0]["price_data"]["unit_amount"], order["amount"])
            # Buyers see the brand they found us under on the checkout page and receipt.
            self.assertTrue(params["line_items"][0]["price_data"]["product_data"]["name"].startswith("iJobBoard · "))
            self.assertEqual(params["mode"], "payment")
            self.assertEqual(params["customer"], "cus_purchaser")
            self.assertEqual(params["invoice_creation"], {"enabled": True, "invoice_data": {"metadata": params["metadata"]}})
            self.assertEqual(params["payment_intent_data"]["metadata"], params["metadata"])
            self.assertNotIn("payment_method_types", params)
            self.assertEqual(sessions.create.call_args.kwargs["options"]["idempotency_key"], "placement-" + order["id"] + "-1")
            sessions.create.assert_called_once()
            sessions.retrieve.assert_called_once_with(session["id"])
        return {**session, "status": "complete", "payment_status": "paid", "amount_total": order["amount"],
                "currency": "usd", "payment_intent": "pi_" + order["id"]}

    def event_body(self, kind, obj, *, event_id="evt_fixture"):
        return signed_test_event(kind, obj, event_id=event_id)

    def event(self, kind, obj):
        r = self.client.post("/api/billing/webhook", **self.event_body(kind, obj))
        self.assertEqual(r.status_code, 200, r.data)

    def upload(self, data, filename="resume.pdf", who=None):
        return self.client.put("/api/me/resume", data={"resume": (io.BytesIO(data), filename)}, headers=who or self.seeker)

    def test_publishing_rank_targeting_and_expiry(self):
        standard, order = self.draft("standard"), self.draft(amount=1)
        self.assertEqual(order["amount"], 9900)
        self.assertEqual(self.client.get("/api/banners").json, [])
        self.assertEqual(self.client.get("/api/jobs?page=1").json["total"], 1)
        paid = self.checkout(order)
        self.event("checkout.session.completed", paid)
        self.event("checkout.session.completed", paid)
        self.event("checkout.session.completed", self.checkout(standard))
        self.event("checkout.session.completed", self.checkout(self.draft("sponsor", "")))
        page = self.client.get("/api/jobs?country=US&page=1").json
        self.assertEqual(page["total"], 3)
        self.assertEqual([j.get("placement_plan") for j in page["jobs"]], ["spotlight", "standard", None])
        self.assertEqual(page["jobs"][0]["application_method"], "direct")
        self.assertNotIn("application_method", page["jobs"][-1])
        self.assertEqual(len(self.client.get("/api/banners?country=JP").json), 1)
        self.assertEqual(len(self.client.get("/api/banners?country=US").json), 2)
        ad = next(a for a in self.client.get("/api/banners").json if a["job_id"])
        self.assertIsNone(ad["url"])
        self.assertEqual(self.client.get("/api/jobs/" + str(ad["job_id"])).json["description"], "Teaching position.")
        with self.app.app_context():
            o = db.session.get(Placement, order["id"])
            o.ends_at = o.job.deadline.expires_at = int(time.time()) - 5
            db.session.commit()
        self.assertEqual(self.client.get("/api/jobs/" + str(ad["job_id"])).status_code, 404)
        self.assertEqual(len(self.client.get("/api/banners").json), 1)
        self.assertEqual(self.client.post(f'/api/jobs/{ad["job_id"]}/applications', json={"name":"Buyer","consent": True}, headers=self.seeker).status_code, 404)

    def test_closing_sponsor_banner_changes_the_public_revision(self):
        sponsor = self.draft("sponsor", "")
        self.event("checkout.session.completed", self.checkout(sponsor))
        before = self.client.get("/api/listing-version").json["revision"]
        self.assertTrue(self.client.get("/api/banners?country=US").json)
        ended = self.client.post("/api/placements/" + sponsor["id"] + "/close", headers=self.employer)
        self.assertEqual(ended.status_code, 200)
        self.assertNotEqual(before, self.client.get("/api/listing-version").json["revision"])
        self.assertEqual(self.client.get("/api/banners?country=US").json, [])

    def test_payment_evidence_and_reversal_delivery_order(self):
        order = self.draft()
        paid = self.checkout(order)
        invalid = self.event_body("checkout.session.completed", paid)
        invalid["headers"] = {"Stripe-Signature": "invalid"}
        self.assertEqual(self.client.post("/api/billing/webhook", **invalid).status_code, 400)
        for override in ({"payment_status": "unpaid"}, {"currency": "eur"}, {"amount_total": 10}, {"id": "unrelated"},
                         {"client_reference_id": "unrelated"}, {"metadata": {}}):
            self.event("checkout.session.completed", {**paid, **override})
        self.assertEqual(self.client.get("/api/banners").json, [])
        self.event("charge.refunded", {"payment_intent": paid["payment_intent"], "refunded": True})
        self.event("checkout.session.completed", paid)
        self.assertEqual(self.client.get("/api/placements", headers=self.employer).json[0]["status"], "reversed")
        self.assertEqual(self.client.get("/api/banners").json, [])
        order = self.draft()
        paid = self.checkout(order)
        self.event("checkout.session.completed", paid)
        job = self.client.get("/api/banners").json[0]["job_id"]
        self.event("charge.dispute.created", {"payment_intent": paid["payment_intent"]})
        self.event("checkout.session.completed", paid)
        self.assertEqual(self.client.get("/api/jobs/" + str(job)).status_code, 404)
        self.assertEqual(self.client.get("/api/banners").json, [])

    def test_parallel_webhook_delivery_has_one_job(self):
        order = self.draft("standard")
        paid = self.checkout(order)
        body = self.event_body("checkout.session.completed", paid)
        def post(_):
            return self.app.test_client().post("/api/billing/webhook", **body).status_code
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(list(pool.map(post, range(6))), [200] * 6)
        with self.app.app_context():
            self.assertEqual(db.session.scalars(db.select(PlacementPayment.payment_intent)).all(), [paid["payment_intent"]])
        self.assertEqual([o["id"] for o in self.client.get("/api/placements", headers=self.employer).json], [order["id"]])
        self.assertEqual(self.client.get("/api/jobs?page=1").json["total"], 2)

    def test_paid_confirmation_without_an_order_is_logged_once_not_on_retries(self):
        order = self.draft("standard")
        paid = self.checkout(order)
        with self.assertLogs(self.app.logger, "WARNING") as logged:
            stray = dict(paid, client_reference_id="missing-order", metadata={"placement": "missing-order", "attempt": "1"})
            self.assertEqual(self.client.post("/api/billing/webhook", **self.event_body("checkout.session.completed", stray)).status_code, 200)
            self.app.logger.warning("end of fixture")
        self.assertEqual(len(logged.records), 2)
        self.assertIn("matched no order (no order for the reference)", logged.output[0])
        self.assertIn(paid["id"], logged.output[0])
        body = self.event_body("checkout.session.completed", paid)
        self.assertEqual(self.client.post("/api/billing/webhook", **body).status_code, 200)
        with self.assertLogs(self.app.logger, "WARNING") as retried:
            self.assertEqual(self.client.post("/api/billing/webhook", **body).status_code, 200)
            self.app.logger.warning("end of fixture")
        self.assertEqual([r.getMessage() for r in retried.records], ["end of fixture"])

    def hosted_app(self):
        directory = Path(self.temp.name)
        frontend = directory / "dist"
        frontend.mkdir()
        (frontend / "index.html").write_text("<main>Employer checkout</main>")
        config = self.app.config
        self.enterContext(patch("render_app.FRONTEND", frontend))
        self.enterContext(patch.dict(os.environ, {
            "JOBBOARD_ENV": "production", "DATABASE_URL": config["SQLALCHEMY_DATABASE_URI"],
            "JWT_SECRET_KEY": config["JWT_SECRET_KEY"], "RESUME_ENCRYPTION_KEY": config["RESUME_ENCRYPTION_KEY"].decode(),
            "PUBLIC_APP_URL": config["PUBLIC_APP_URL"], "JOBBOARD_PUBLIC_PREVIEW": "false",
        }))
        self.enterContext(patch.multiple("config.Config", STRIPE_SECRET_KEY=config["STRIPE_SECRET_KEY"],
                                         STRIPE_WEBHOOK_SECRET=config["STRIPE_WEBHOOK_SECRET"]))
        return create_web_app()

    @unittest.skipUnless(os.name == "posix", "Render uses POSIX file locking")
    def test_retiring_catalog_writer_releases_first_checkout_without_replay(self):
        import render_gunicorn
        from models import ListingRevision, SourcePublication, SourceRefresh
        from utils import hosted_refresh, import_jobs

        order = self.draft("standard")
        app = self.hosted_app()
        client = agreed_client(app)
        worker = SimpleNamespace(asgi=app, alive=True)
        with patch.dict(os.environ, JOBBOARD_REFRESH_OPEN="true"), patch.object(render_gunicorn, "Thread"):
            render_gunicorn.post_worker_init(worker)
        old = dict(id="0", country="Sweden", region="Stockholm", title="Previous", source_date="2026-12-11")
        writing, claiming = Event(), Event()
        with app.app_context():
            import_jobs.publish_snapshot("platsbanken", [old], 1)

            @event.listens_for(db.engine, "before_cursor_execute")
            def retire_at_claim(conn, cursor, sql, params, context, many):
                if sql.lower().startswith("update placement set"):
                    worker.alive = False
                    claiming.set()

        write = import_jobs.write_batch

        def hold_first_batch(source, rows):
            changed = write(source, rows)
            writing.set()
            if not claiming.wait(5):
                raise RuntimeError("First checkout never reached the reservation")
            return changed

        rows = [dict(old, id=str(i), title="New", source_date="2026-12-12") for i in range(501)]
        sources = {s: import_jobs.CATALOG[s] for s in ("platsbanken", "werkennl")}
        retry = {}
        with patch.object(hosted_refresh, "CATALOG", sources), \
                patch.object(import_jobs, "source_rows", return_value=rows) as fetch, \
                patch.object(import_jobs, "write_batch", side_effect=hold_first_batch) as batch, \
                patch("utils.placement_billing.stripe_client") as provider, ThreadPoolExecutor(1) as pool:
            api = provider.return_value.v1
            api.customers.create.return_value.id = "cus_fixture"
            checkout = open_checkout_session(order["id"], order["amount"], "cs_test_fixture")
            api.checkout.sessions.create.return_value.to_dict.return_value = checkout
            refresh = pool.submit(hosted_refresh.refresh_due, app, group="bulk", retry_after=retry)
            self.assertTrue(writing.wait(5))
            response = client.post(f"/api/placements/{order['id']}/checkout", headers=self.employer)
            refresh.result(timeout=5)
            self.assertEqual(response.json, {"url": checkout["url"]})
            api.customers.create.assert_called_once()
            api.checkout.sessions.create.assert_called_once()
            api.checkout.sessions.retrieve.assert_not_called()
            batch.assert_called_once()
            fetch.assert_called_once_with("platsbanken")
            self.assertEqual(retry, {})
        with app.app_context():
            saved = db.session.get(Placement, order["id"])
            self.assertEqual((saved.status, saved.attempt, saved.session_id, saved.job_id), ("pending", 1, checkout["id"], None))
            self.assertEqual(db.session.query(PlacementPayment).count(), 0)
            self.assertEqual(db.session.get(SourceRefresh, "platsbanken").started_ns, 1)
            self.assertEqual(db.session.get(SourcePublication, "platsbanken").source_date, old["source_date"])
            self.assertEqual(db.session.get(ListingRevision, 1).version, 1)
            self.assertEqual(db.session.scalars(db.select(Job.title).where(Job.country == "Sweden")).all(), ["Previous"])

    def test_first_checkout_during_repeat_publication_skips_unchanged_jobs(self):
        from utils import import_jobs

        order = self.draft("standard")
        app = self.hosted_app()
        employer, reader = agreed_client(app), agreed_client(app)
        rows = [dict(id=str(i), title="Original", country="Sweden", region="Stockholm") for i in range(501)]
        locked, claiming = Event(), Event()
        with app.app_context():
            import_jobs.publish_snapshot("platsbanken", rows, 1)

            @event.listens_for(db.engine, "before_cursor_execute")
            def on_reservation(conn, cursor, sql, params, context, many):
                if sql.lower().startswith("update placement set"):
                    claiming.set()

        def replacement():
            with app.app_context():
                def edition():
                    locked.set()
                    self.assertTrue(claiming.wait(5))
                    yield from rows[:-1]
                    yield dict(rows[-1], title="Revised")
                return import_jobs.publish_snapshot("platsbanken", edition(), 2)

        with patch.object(import_jobs, "write_batch", wraps=import_jobs.write_batch) as write, \
                patch("utils.placement_billing.stripe_client") as provider, ThreadPoolExecutor(1) as pool:
            api = provider.return_value.v1
            api.customers.create.return_value.id = "cus_fixture"
            api.checkout.sessions.create.return_value.to_dict.return_value = open_checkout_session(
                order["id"], order["amount"], "cs_test_fixture")
            writer = pool.submit(replacement)
            self.assertTrue(locked.wait(5))
            self.assertTrue(reader.get("/api/plans").json["checkout_ready"])
            response = employer.post(f"/api/placements/{order['id']}/checkout", headers=self.employer)
            self.assertTrue(writer.result(timeout=5))
            self.assertEqual(response.status_code, 200)
            api.customers.create.assert_called_once()
            api.checkout.sessions.create.assert_called_once()
            self.assertEqual([list(call.args[1]) for call in write.call_args_list], [["500"]])
        page = reader.get("/api/jobs?country=SE&page=1&page_size=1").json
        self.assertEqual((page["total"], page["jobs"][0]["title"]), (501, "Revised"))

    def test_stripe_transport_writes_once_per_action_and_resumes_with_the_same_keys(self):
        order = self.draft("standard")
        path = f"/api/placements/{order['id']}/checkout"
        customer = provider_response(200, {"object": "customer", "id": "cus_fixture"})
        opened = provider_response(200, open_checkout_session(order["id"], order["amount"], "cs_test_fixture"))
        unavailable = provider_response(503, {"error": {"type": "api_error", "message": "Busy"}},
                                        **{"Stripe-Should-Retry": "true"})

        # Intercept below the SDK's retry loop and Requests' redirect handling.
        with patch.object(requests.adapters.HTTPAdapter, "send") as send:
            def action(responses, status, endpoint=path):
                send.reset_mock()
                send.side_effect = responses
                result = self.client.post(endpoint, headers=self.employer)
                self.assertEqual(result.status_code, status)
                requests_sent = [c.args[0] for c in send.call_args_list]
                self.assertEqual(len(requests_sent), len(responses))
                return requests_sent

            first, = action([unavailable], 503)
            self.assertTrue(first.url.endswith("/v1/customers"))
            second, session = action([customer, requests.ReadTimeout("Lost response")], 503)
            self.assertEqual(first.headers["Idempotency-Key"], second.headers["Idempotency-Key"])
            self.assertTrue(session.url.endswith("/v1/checkout/sessions"))
            for failure in [unavailable, provider_response(307, {}, Location="/v1/fixture-only"),
                            provider_response(308, {}, Location="/v1/fixture-only")]:
                attempt, = action([failure], 503)
                self.assertEqual(attempt.body, session.body)
                self.assertEqual(attempt.headers["Idempotency-Key"], session.headers["Idempotency-Key"])
            with self.app.app_context():
                saved = db.session.get(Placement, order["id"])
                self.assertEqual((saved.status, saved.attempt, saved.session_id), ("pending", 1, None))
            manual, = action([opened], 200)
            self.assertEqual(manual.headers["Idempotency-Key"], f"placement-{order['id']}-1")
            self.assertEqual(manual.headers["Idempotency-Key"], session.headers["Idempotency-Key"])
            reads = action([unavailable, opened], 200)
            self.assertEqual([r.method for r in reads], ["GET", "GET"])
            portal, = action([unavailable], 503, "/api/billing/portal")
            self.assertTrue(portal.url.endswith("/v1/billing_portal/sessions"))
        with self.app.app_context():
            self.assertEqual(db.session.query(PlacementPayment).count(), 0)
            self.assertIsNone(db.session.get(Placement, order["id"]).job_id)

    def test_stripe_transport_recovers_a_lost_response_only_on_deliberate_retry(self):
        order = self.draft("standard")
        path = f"/api/placements/{order['id']}/checkout"
        sessions, attempts = {}, []

        def provider(req, **kwargs):
            if req.url.endswith("/v1/customers"):
                return provider_response(200, {"object": "customer", "id": "cus_fixture"})
            if req.method == "GET":
                self.assertTrue(req.url.endswith("/v1/checkout/sessions/cs_test_lost"))
                return provider_response(200, next(iter(sessions.values())))
            self.assertTrue(req.url.endswith("/v1/checkout/sessions"))
            key = req.headers["Idempotency-Key"]
            attempts.append((key, req.body))
            if key not in sessions:
                sessions[key] = open_checkout_session(order["id"], order["amount"], "cs_test_lost")
                raise requests.ReadTimeout("The provider saved the session before the response was lost")
            return provider_response(200, sessions[key])

        with patch.object(requests.adapters.HTTPAdapter, "send", side_effect=provider) as send:
            self.assertEqual(self.client.post(path, headers=self.employer).status_code, 503)
            self.assertEqual((len(attempts), len(sessions)), (1, 1))
            with self.app.app_context():
                saved = db.session.get(Placement, order["id"])
                self.assertEqual((saved.status, saved.attempt, saved.session_id), ("pending", 1, None))
            self.assertEqual(self.client.post(path, headers=self.employer).status_code, 200)
            self.assertEqual((len(attempts), len(sessions)), (2, 1))
            self.assertEqual(attempts[0], attempts[1])
            send.reset_mock()
            self.assertEqual(self.client.post(path, headers=self.employer).status_code, 200)
            self.assertEqual([c.args[0].method for c in send.call_args_list], ["GET"])
            with self.app.app_context():
                self.assertEqual(db.session.get(Placement, order["id"]).session_id, "cs_test_lost")
                self.assertEqual(db.session.query(PlacementPayment).count(), 0)

    def test_stripe_transport_legacy_parameters_require_a_second_action_for_that_attempt(self):
        order = self.draft("standard")
        key = order["id"]
        path = f"/api/placements/{key}/checkout"
        with self.app.app_context():
            db.session.get(Placement, key).status = "pending"
            db.session.commit()
        customer = provider_response(200, {"object": "customer", "id": "cus_fixture"})
        conflict = provider_response(400, {"error": {"type": "idempotency_error", "message": "Conflict"}})
        existing = provider_response(200, open_checkout_session(key, order["amount"], "cs_test_existing"))
        with patch.object(requests.adapters.HTTPAdapter, "send", side_effect=[customer, conflict, existing]) as send:
            result = self.client.post(path, headers=self.employer)
            self.assertEqual(result.status_code, 409)
            self.assertEqual(send.call_count, 2)
            modern = send.call_args.args[0]
            self.assertIn("customer", parse_qs(modern.body))
            hint = self.client.get_cookie("ijoboard.checkout", path=path)
            self.assertTrue(hint and hint.secure and hint.http_only and hint.same_site == "Strict")
            self.assertEqual(self.client.post(path, headers=self.employer).status_code, 200)
            self.assertEqual(send.call_count, 3)
            recovered = send.call_args.args[0]
            self.assertEqual(recovered.headers["Idempotency-Key"], modern.headers["Idempotency-Key"])
            params = parse_qs(recovered.body)
            self.assertEqual(params["payment_method_types[0]"], ["card"])
            self.assertNotIn("customer", params)
            self.assertNotIn("invoice_creation[enabled]", params)
            self.assertIsNone(self.client.get_cookie("ijoboard.checkout", path=path))
        with self.app.app_context():
            saved = db.session.get(Placement, key)
            self.assertEqual((saved.session_id, saved.status), ("cs_test_existing", "pending"))
            self.assertEqual(db.session.query(PlacementPayment).count(), 0)

    def test_stripe_transport_conflict_waits_for_signed_outcome_without_legacy_post(self):
        conflict = provider_response(400, {"error": {"type": "idempotency_error", "message": "Conflict"}})
        customer = provider_response(200, {"object": "customer", "id": "cus_fixture"})
        for status in ("expired", "complete"):
            order = self.draft("standard")
            key = order["id"]
            replies = [customer, conflict] if status == "expired" else [conflict]
            with patch.object(requests.adapters.HTTPAdapter, "send", side_effect=replies) as send:
                result = self.client.post(f"/api/placements/{key}/checkout", headers=self.employer)
                self.assertEqual(result.status_code, 409)
                self.assertEqual(send.call_count, len(replies))
                self.assertNotIn("url", result.json)
            session = dict(id="cs_test_" + key, client_reference_id=key, metadata={"placement": key, "attempt": "1"},
                           mode="payment", livemode=False, status=status)
            if status == "complete":
                session.update(payment_intent="pi_" + key, payment_status="paid", amount_total=2900, currency="usd")
            for _ in range(2):
                self.event("checkout.session." + ("completed" if status == "complete" else "expired"), session)
            with self.app.app_context():
                saved = db.session.get(Placement, key)
                if status == "expired":
                    self.assertEqual((saved.status, saved.attempt, saved.session_id), ("draft", 2, None))
                else:
                    self.assertEqual((saved.status, saved.attempt, saved.session_id), ("active", 1, session["id"]))
                    self.assertEqual(db.session.query(PlacementPayment).count(), 1)
                    self.assertEqual(db.session.query(Job).filter_by(title=order["title"]).count(), 1)

    def test_stripe_transport_rejects_tampered_expired_and_previous_attempt_hints(self):
        key = self.draft("standard")["id"]
        path = f"/api/placements/{key}/checkout"
        customer = provider_response(200, {"object": "customer", "id": "cus_fixture"})
        conflict = provider_response(400, {"error": {"type": "idempotency_error", "message": "Conflict"}})
        with patch.object(requests.adapters.HTTPAdapter, "send", side_effect=[customer, conflict]) as send:
            self.assertEqual(self.client.post(path, headers=self.employer).status_code, 409)
            hint = self.client.get_cookie("ijoboard.checkout", path=path)
            self.assertEqual(hint.max_age, 300)
            send.side_effect = None
            send.return_value = provider_response(503, {"error": {"type": "api_error", "message": "Busy"}})

            def modern_only(value):
                self.client.set_cookie("ijoboard.checkout", value, path=path)
                send.reset_mock()
                self.assertEqual(self.client.post(path, headers=self.employer).status_code, 503)
                self.assertEqual(send.call_count, 1)
                self.assertIn("customer", parse_qs(send.call_args.args[0].body))

            modern_only("invalid" + hint.value)
            with patch("itsdangerous.TimestampSigner.get_timestamp", return_value=int(time.time()) + 301):
                modern_only(hint.value)
            with self.app.app_context():
                db.session.get(Placement, key).attempt += 1
                db.session.commit()
            modern_only(hint.value)

    def test_checkout_lock_timeout_restores_connection_and_leaves_draft_retryable(self):
        order = self.draft("standard")
        app = self.hosted_app()
        client = agreed_client(app)
        with closing(sqlite3.connect(Path(self.temp.name) / "test.db")) as writer, writer, \
                patch("utils.placement_billing.DRAFT_RESERVATION_MS", 100), \
                patch("utils.placement_billing.stripe_client") as provider:
            writer.execute("BEGIN IMMEDIATE")
            response = client.post(f"/api/placements/{order['id']}/checkout", headers=self.employer)
            self.assertEqual((response.status_code, response.headers["Retry-After"]), (503, "10"))
            provider.assert_not_called()
        with app.app_context():
            self.assertEqual(db.session.execute(db.text("PRAGMA busy_timeout")).scalar_one(), 10_000)
            saved = db.session.get(Placement, order["id"])
            self.assertEqual((saved.status, saved.attempt, saved.session_id), ("draft", 1, None))
        self.checkout(order)

    def test_checkout_does_not_reserve_a_draft_edited_while_waiting(self):
        order = self.draft("standard")
        app = self.hosted_app()
        client = agreed_client(app)
        claiming = Event()
        timeouts = []
        with app.app_context():
            @event.listens_for(db.engine, "before_cursor_execute")
            def observe(connection, cursor, statement, params, context, many):
                if statement.lower().startswith("update placement set"):
                    timeouts.append(cursor.connection.execute("PRAGMA busy_timeout").fetchone()[0])
                    claiming.set()

        with patch("utils.placement_billing.stripe_client") as provider, ThreadPoolExecutor(1) as pool:
            with closing(sqlite3.connect(Path(self.temp.name) / "test.db")) as writer, writer:
                writer.execute("UPDATE placement SET title = 'Edited' WHERE id = ?", (order["id"],))
                future = pool.submit(client.post, f"/api/placements/{order['id']}/checkout", headers=self.employer)
                self.assertTrue(claiming.wait(3))
            self.assertEqual(future.result(timeout=5).status_code, 409)
            provider.assert_not_called()
        self.assertEqual(timeouts, [35_000])
        with app.app_context():
            self.assertEqual(db.session.execute(db.text("PRAGMA busy_timeout")).scalar_one(), 10_000)
            saved = db.session.get(Placement, order["id"])
            self.assertEqual((saved.title, saved.status), ("Edited", "draft"))

    def test_reviewed_draft_must_match_before_save_or_checkout(self):
        with patch("utils.placement_billing.stripe_client") as provider:
            for plan, changes in (
                ("standard", {"description": "Revised duties", "salary_text": "USD 72,000"}),
                ("sponsor", {"url": "https://sponsor.example/new"}),
            ):
                with self.subTest(plan=plan):
                    draft = self.draft(plan)
                    path = "/api/placements/" + draft["id"]
                    original = {**self.employer, "If-Match": f'"{draft["draft_version"]}"'}
                    updated = self.client.put(path, headers=original, json={**draft, **changes})
                    self.assertEqual(updated.status_code, 200)
                    self.assertNotEqual(updated.json["draft_version"], draft["draft_version"])
                    stale = self.client.put(path, headers=original, json={**draft, "title": "Older tab"})
                    self.assertEqual(stale.status_code, 412)
                    for tag in (original["If-Match"], f'W/"{updated.json["draft_version"]}"'):
                        refused = self.client.post(path + "/checkout", headers={**self.employer, "If-Match": tag})
                        self.assertEqual(refused.status_code, 412)
                        self.assertNotIn("url", refused.json)
                    rows = self.client.get("/api/placements", headers=self.employer).json
                    self.assertEqual(next(row for row in rows if row["id"] == draft["id"]), updated.json)
                    self.assertEqual(updated.json["status"], "draft")
            provider.assert_not_called()
        with self.app.app_context():
            self.assertEqual(EmployerBillingCustomer.query.count(), 0)

    def test_edit_cannot_overwrite_a_change_committed_while_waiting(self):
        draft = self.draft("standard")
        app = self.hosted_app()
        client = agreed_client(app)
        editing = Event()
        with app.app_context():
            @event.listens_for(db.engine, "before_cursor_execute")
            def observe(connection, cursor, statement, params, context, many):
                if statement.lower().startswith("update placement set"):
                    editing.set()

        headers = {**self.employer, "If-Match": f'"{draft["draft_version"]}"'}
        with ThreadPoolExecutor(1) as pool:
            with closing(sqlite3.connect(Path(self.temp.name) / "test.db")) as writer, writer:
                writer.execute("UPDATE placement SET description = 'New duties' WHERE id = ?", (draft["id"],))
                future = pool.submit(client.put, "/api/placements/" + draft["id"], headers=headers,
                                     json={**draft, "title": "Older tab"})
                self.assertTrue(editing.wait(3))
            self.assertEqual(future.result(timeout=5).status_code, 409)
        saved, = self.client.get("/api/placements", headers=self.employer).json
        self.assertEqual((saved["title"], saved["description"], saved["status"]),
                         (draft["title"], "New duties", "draft"))

    def test_webhook_retry_after_catalog_write_and_worker_replacement(self):
        order = self.draft("standard")
        paid = self.checkout(order)
        directory = Path(self.temp.name)
        endpoint = "/api/billing/webhook"
        original = self.hosted_app()
        receiver = original.test_client()
        with original.app_context(), db.engine.connect() as connection:
            # Exercise the real lock path without the ten-second production wait in CI.
            connection.exec_driver_sql("PRAGMA busy_timeout=100")
        with closing(sqlite3.connect(directory / "test.db")) as writer, writer:
            writer.execute("BEGIN IMMEDIATE")
            self.assertEqual(receiver.get("/health").get_json()["status"], "ok")
            response = receiver.post(endpoint, **self.event_body("checkout.session.completed", paid))
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.headers["Retry-After"], "10")
        with original.app_context():
            self.assertEqual(db.session.get(Placement, order["id"]).status, "pending")
            self.assertEqual(db.session.query(PlacementPayment).count(), 0)
            db.session.remove()
            for engine in db.engines.values():
                engine.dispose()

        replacement = create_web_app()
        receiver = replacement.test_client()
        for _ in range(2):
            self.assertEqual(receiver.post(endpoint, **self.event_body("checkout.session.completed", paid)).status_code, 200)
        with replacement.app_context():
            self.assertEqual(db.session.get(Placement, order["id"]).status, "test_paid")
            self.assertEqual(db.session.scalars(db.select(PlacementPayment.payment_intent)).all(), [paid["payment_intent"]])
        refund = {"payment_intent": paid["payment_intent"], "refunded": True}
        refund_delivery = self.event_body("charge.refunded", refund, event_id="evt_refund_fixture")
        self.assertEqual(receiver.post(endpoint, **refund_delivery).status_code, 200)
        self.assertEqual(receiver.post(endpoint, **self.event_body("checkout.session.completed", paid)).status_code, 200)
        with replacement.app_context():
            restored = db.session.get(Placement, order["id"])
            self.assertEqual(restored.status, "reversed")
            self.assertIsNone(restored.job_id)
            self.assertTrue(db.session.get(PlacementPayment, paid["payment_intent"]).reversed)

    def test_new_checkout_rejects_wrong_order_before_saving_the_session(self):
        order = self.draft("standard")
        other = self.draft("standard")
        path = f"/api/placements/{order['id']}/checkout"
        existing = self.checkout(other)
        wrong = open_checkout_session(other["id"], other["amount"], existing["id"])
        right = open_checkout_session(order["id"], order["amount"], "cs_test_right")
        with patch("utils.placement_billing.stripe_client") as provider:
            api = provider.return_value.v1
            sessions = api.checkout.sessions
            sessions.create.return_value.to_dict.side_effect = [wrong, right]
            response = self.client.post(path, headers=self.employer)
            self.assertEqual(response.status_code, 409)
            self.assertNotIn("url", response.json)
            sessions.create.assert_called_once()
            with self.app.app_context():
                pending = db.session.get(Placement, order["id"])
                self.assertEqual((pending.status, pending.session_id, pending.attempt), ("pending", None, 1))
                untouched = db.session.get(Placement, other["id"])
                self.assertEqual((untouched.status, untouched.session_id), ("pending", existing["id"]))
            self.assertEqual(self.client.post(path, headers=self.employer).json, {"url": right["url"]})
            first, retry = sessions.create.call_args_list
            self.assertEqual(first, retry)
            api.customers.create.assert_not_called()
            sessions.retrieve.assert_not_called()

    def test_resume_checks_open_checkout_terms_and_identity_before_returning_a_link(self):
        order = self.draft("standard")
        key = order["id"]
        path = f"/api/placements/{key}/checkout"
        saved = self.checkout(order)
        opened = open_checkout_session(key, order["amount"], saved["id"])
        mismatches = [
            {"client_reference_id": "other"}, {"metadata": {"placement": "other", "attempt": "1"}},
            {"metadata": {"placement": key, "attempt": "2"}}, {"metadata": None}, {"metadata": ["invalid"]},
            {"mode": "subscription"}, {"currency": "eur"}, {"amount_total": order["amount"] + 1},
            {"amount_total": None}, {"amount_total": float(order["amount"])},
            {"payment_status": "paid"}, {"payment_status": "no_payment_required"},
        ]
        with patch("utils.placement_billing.stripe_client") as provider:
            sessions = provider.return_value.v1.checkout.sessions
            for changes in mismatches:
                with self.subTest(changes=changes):
                    sessions.retrieve.return_value.to_dict.return_value = {**opened, **changes}
                    response = self.client.post(path, headers=self.employer)
                    self.assertEqual(response.status_code, 409)
                    self.assertNotIn("url", response.json)
                    self.assertNotIn(opened["id"], response.get_data(as_text=True))
            sessions.retrieve.return_value.to_dict.return_value = opened
            self.assertEqual(self.client.post(path, headers=self.employer).json, {"url": opened["url"]})
            self.assertEqual(sessions.retrieve.call_count, len(mismatches) + 1)
            sessions.create.assert_not_called()
        with self.app.app_context():
            row = db.session.get(Placement, key)
            self.assertEqual((row.status, row.attempt, row.session_id, row.job_id), ("pending", 1, saved["id"], None))
            self.assertEqual(PlacementPayment.query.count(), 0)

    def test_resume_saved_checkout_while_catalog_transaction_is_open(self):
        order = self.draft("standard")
        session = {**self.checkout(order), "status": "open", "payment_status": "unpaid"}
        with self.app.app_context(), db.engine.connect() as connection:
            connection.exec_driver_sql("PRAGMA busy_timeout=100")
        with patch("utils.placement_billing.stripe_client") as provider:
            sessions = provider.return_value.v1.checkout.sessions
            sessions.retrieve.return_value.to_dict.return_value = session
            with closing(sqlite3.connect(Path(self.temp.name) / "test.db")) as writer, writer:
                writer.execute("BEGIN IMMEDIATE")
                result = self.client.post(f"/api/placements/{order['id']}/checkout", headers=self.employer)
                self.assertEqual((result.status_code, result.json), (200, {"url": session["url"]}))
            sessions.retrieve.assert_called_once_with(session["id"])
            sessions.create.assert_not_called()

    def test_resume_discards_open_url_if_payment_or_expiry_arrives_during_provider_read(self):
        for event in ("checkout.session.completed", "checkout.session.expired"):
            with self.subTest(event=event):
                order = self.draft("standard")
                paid = self.checkout(order)
                open_session = {**paid, "status": "open", "payment_status": "unpaid"}
                event_session = paid if event.endswith("completed") else {**open_session, "status": "expired"}
                body = self.event_body(event, event_session)
                with patch("utils.placement_billing.stripe_client") as provider, ThreadPoolExecutor(max_workers=1) as pool:
                    def receive_webhook():
                        return self.app.test_client().post("/api/billing/webhook", **body).status_code

                    def provider_snapshot():
                        self.assertEqual(pool.submit(receive_webhook).result(timeout=5), 200)
                        return open_session

                    sessions = provider.return_value.v1.checkout.sessions
                    sessions.retrieve.return_value.to_dict.side_effect = provider_snapshot
                    result = self.client.post(f"/api/placements/{order['id']}/checkout", headers=self.employer)
                    self.assertEqual(result.status_code, 409)
                    self.assertNotIn("url", result.json)
                    sessions.create.assert_not_called()

    def test_expired_checkout_and_missing_configuration(self):
        order = self.draft()
        paid = self.checkout(order)
        self.event("checkout.session.expired", {**paid, "status": "expired"})
        self.event("checkout.session.completed", paid)
        self.assertEqual(self.client.get("/api/banners").json, [])
        self.assertEqual(self.client.get("/api/placements", headers=self.employer).json[0]["status"], "draft")
        with self.app.app_context():
            self.assertEqual(db.session.get(Placement, order["id"]).attempt, 2)
        self.app.config["STRIPE_SECRET_KEY"] = ""
        self.assertFalse(self.client.get("/api/plans").json["checkout_ready"])
        self.assertEqual(self.client.post("/api/placements/" + order["id"] + "/checkout", headers=self.employer).status_code, 503)

    def test_delayed_settlement_and_retry(self):
        order = self.draft()
        paid = self.checkout(order)
        waiting = {**paid, "payment_status": "unpaid"}
        self.event("checkout.session.completed", waiting)
        self.assertEqual(self.client.get("/api/banners").json, [])
        with patch("utils.placement_billing.stripe_client") as client:
            client.return_value.v1.checkout.sessions.retrieve.return_value.to_dict.return_value = waiting
            response = self.client.post(f'/api/placements/{order["id"]}/checkout', headers=self.employer)
            self.assertIn("processing", response.json["message"])
        self.event("checkout.session.async_payment_failed", waiting)
        self.event("checkout.session.async_payment_failed", waiting)
        self.event("checkout.session.async_payment_succeeded", paid)
        with self.app.app_context():
            reopened = db.session.get(Placement, order["id"])
            self.assertEqual((reopened.status, reopened.attempt, reopened.session_id), ("draft", 2, None))
        paid2 = self.checkout(self.draft())
        self.event("checkout.session.completed", {**paid2, "payment_status": "unpaid"})
        self.event("checkout.session.async_payment_succeeded", paid2)
        self.event("checkout.session.async_payment_failed", {**paid2, "payment_status": "unpaid"})
        self.assertEqual(len(self.client.get("/api/banners").json), 1)

    def pending_without_session(self):
        # Simulate a snapshot taken between reservation and saving the provider response.
        order = self.draft("spotlight")
        paid = self.checkout(order)
        with self.app.app_context():
            db.session.get(Placement, order["id"]).session_id = None
            db.session.commit()
        return order, paid, {**paid, "payment_status": "unpaid"}

    def test_delayed_confirmation_recovers_the_original_session_without_a_new_checkout(self):
        order, paid, waiting = self.pending_without_session()
        path = f"/api/placements/{order['id']}/checkout"
        for mismatch in ({"currency": "eur"}, {"amount_total": order["amount"] + 1}, {"status": "open"},
                         {"client_reference_id": "other"}, {"mode": "setup"}, {"id": ""},
                         {"metadata": {"placement": order["id"], "attempt": "2"}}):
            self.event("checkout.session.completed", {**waiting, **mismatch})
        with self.app.app_context():
            self.assertIsNone(db.session.get(Placement, order["id"]).session_id)
        self.event("checkout.session.completed", waiting)
        self.event("checkout.session.completed", waiting)
        self.event("checkout.session.completed", {**waiting, "id": "cs_test_different"})
        with self.app.app_context():
            row = db.session.get(Placement, order["id"])
            self.assertEqual((row.status, row.session_id, row.payment_intent, row.job_id),
                             ("pending", paid["id"], None, None))
            self.assertEqual(PlacementPayment.query.count(), 0)
        with patch("utils.placement_billing.stripe_client") as provider:
            sessions = provider.return_value.v1.checkout.sessions
            sessions.retrieve.return_value.to_dict.return_value = waiting
            result = self.client.post(path, headers=self.employer)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(set(result.json), {"message", "checkout_attempt"})
            sessions.retrieve.assert_called_once_with(paid["id"])
            sessions.create.assert_not_called()
        self.assertEqual(self.client.get("/api/banners").json, [])
        for _ in range(2):
            self.event("checkout.session.async_payment_succeeded", paid)
        self.event("checkout.session.completed", waiting)
        self.assertEqual(len(self.client.get("/api/banners").json), 1)
        with self.app.app_context():
            self.assertEqual(PlacementPayment.query.count(), 1)
            self.assertEqual(Job.query.count(), 2)  # The paid listing and the pre-existing vacancy.

    def test_processing_response_persists_session_and_failure_reopens_once(self):
        order, _, waiting = self.pending_without_session()
        path = f"/api/placements/{order['id']}/checkout"
        with patch("utils.placement_billing.stripe_client") as provider:
            sessions = provider.return_value.v1.checkout.sessions
            sessions.create.return_value.to_dict.return_value = waiting
            sessions.retrieve.return_value.to_dict.return_value = waiting
            for _ in range(2):
                result = self.client.post(path, headers=self.employer)
                self.assertIn("processing", result.json["message"])
            sessions.create.assert_called_once()
            sessions.retrieve.assert_called_once_with(waiting["id"])
        for _ in range(2):
            self.event("checkout.session.async_payment_failed", waiting)
        self.event("checkout.session.completed", waiting)
        with self.app.app_context():
            row = db.session.get(Placement, order["id"])
            self.assertEqual((row.status, row.session_id, row.attempt), ("draft", None, 2))
            self.assertEqual(PlacementPayment.query.count(), 0)

    def test_overlapping_open_response_cannot_replace_recovered_processing_session(self):
        order, paid, waiting = self.pending_without_session()
        body = self.event_body("checkout.session.completed", waiting)
        with patch("utils.placement_billing.stripe_client") as provider, ThreadPoolExecutor(1) as pool:
            def late_response():
                future = pool.submit(self.app.test_client().post, "/api/billing/webhook", **body)
                self.assertEqual(future.result(timeout=5).status_code, 200)
                return {**waiting, "id": "cs_test_other", "status": "open"}

            sessions = provider.return_value.v1.checkout.sessions
            sessions.create.return_value.to_dict.side_effect = late_response
            result = self.client.post(f"/api/placements/{order['id']}/checkout", headers=self.employer)
            self.assertEqual(result.status_code, 409)
            self.assertNotIn("url", result.json)
        self.event("checkout.session.async_payment_succeeded", paid)
        self.assertEqual(len(self.client.get("/api/banners").json), 1)

    def test_late_payment_cannot_replace_a_different_session_or_leave_an_orphan_marker(self):
        order, paid, _ = self.pending_without_session()
        app = self.hosted_app()
        locking = Event()
        with app.app_context():
            @event.listens_for(db.engine, "before_cursor_execute")
            def observe(connection, cursor, statement, params, context, many):
                if statement.lower().startswith("update placement_payment set"):
                    locking.set()

        body = self.event_body("checkout.session.async_payment_succeeded", paid)
        path = Path(self.temp.name) / "test.db"
        with ThreadPoolExecutor(1) as pool:
            with closing(sqlite3.connect(path)) as writer, writer:
                writer.execute("UPDATE placement SET session_id = 'cs_test_current' WHERE id = ?", (order["id"],))
                future = pool.submit(app.test_client().post, "/api/billing/webhook", **body)
                self.assertTrue(locking.wait(3))
            self.assertEqual(future.result(timeout=5).status_code, 200)
        with self.app.app_context():
            row = db.session.get(Placement, order["id"])
            self.assertEqual((row.status, row.session_id, row.payment_intent, row.job_id),
                             ("pending", "cs_test_current", None, None))
            self.assertEqual(PlacementPayment.query.count(), 0)
        report = count_activity(path, 0, int(time.time()) + 1, include_confirmations=True)
        self.assertEqual(sum(report.values()), 1)  # Only the original order.

    def test_stale_checkout_feedback_is_suppressed_during_delayed_payment(self):
        order = self.draft("standard")
        paid = self.checkout(order)
        waiting = {**paid, "payment_status": "unpaid"}
        with patch("utils.placement_billing.stripe_client") as provider, ThreadPoolExecutor(1) as pool:
            sessions = provider.return_value.v1.checkout.sessions
            path = f"/api/placements/{order['id']}/checkout"
            for incorrect in ({**waiting, "id": "cs_test_other"}, {**paid, "amount_total": 1},
                              {**waiting, "client_reference_id": "other"}):
                sessions.retrieve.return_value.to_dict.return_value = incorrect
                self.assertEqual(self.client.post(path, headers=self.employer).status_code, 409)

            def settle_before_response():
                body = self.event_body("checkout.session.async_payment_succeeded", paid)
                future = pool.submit(self.app.test_client().post, "/api/billing/webhook", **body)
                self.assertEqual(future.result(timeout=5).status_code, 200)
                return waiting

            sessions.retrieve.return_value.to_dict.side_effect = settle_before_response
            result = self.client.post(path, headers=self.employer)
            self.assertEqual(result.status_code, 409)
            self.assertNotIn("checkout_attempt", result.json)
            sessions.create.assert_not_called()
        self.assertEqual(self.client.get("/api/placements", headers=self.employer).json[0]["status"], "active")

    def test_checkout_feedback_follows_the_pending_attempt_only(self):
        order = self.draft("standard")
        self.assertIsNone(order["checkout_attempt"])
        path = f'/api/placements/{order["id"]}/checkout'
        other = self.register("another-employer", "employer")

        def current():
            row, = self.client.get("/api/placements", headers=self.employer).json
            self.assertFalse({"session_id", "payment_intent"} & row.keys())
            return row["status"], row["checkout_attempt"]

        paid = self.checkout(order)
        self.assertEqual(current(), ("pending", 1))
        self.assertEqual(self.client.get("/api/placements", headers=other).json, [])
        self.assertEqual(self.client.post(path, headers=other).status_code, 404)
        with patch("utils.placement_billing.stripe_client") as provider:
            sessions = provider.return_value.v1.checkout.sessions
            waiting = {**paid, "payment_status": "unpaid"}
            sessions.retrieve.return_value.to_dict.return_value = waiting
            first = self.client.post(path, headers=self.employer).json
            self.assertEqual(set(first), {"checkout_attempt", "message"})
            self.assertEqual(first["checkout_attempt"], 1)
            self.event("checkout.session.async_payment_failed", waiting)
            self.assertEqual(current(), ("draft", None))
            second = {**paid, "id": "cs_test_retry", "payment_intent": "pi_retry",
                      "metadata": {"placement": order["id"], "attempt": "2"}}
            sessions.create.return_value.to_dict.return_value = {**second, "status": "open", "payment_status": "unpaid"}
            self.assertEqual(self.client.post(path, headers=self.employer).json, {"url": second["url"]})
            self.assertEqual(current(), ("pending", 2))
            sessions.retrieve.return_value.to_dict.return_value = second
            done = self.client.post(path, headers=self.employer).json
            self.assertEqual(set(done), {"checkout_attempt", "message"})
            self.assertEqual(done["checkout_attempt"], 2)
            self.assertEqual(current(), ("active", None))
            sessions.create.assert_called_once()

    def test_confirmation_window_includes_a_previously_saved_draft_once(self):
        self.app.config["JOBBOARD_ENV"] = "production"
        order = self.draft("standard")
        with self.app.app_context():
            saved = db.session.get(Placement, order["id"])
            saved.created_at -= 86400
            db.session.commit()
            created = saved.created_at
        paid = self.checkout(order)
        database = Path(self.temp.name) / "test.db"

        def report(second):
            return count_activity(database, second, second + 1, include_confirmations=True)

        self.event("checkout.session.completed", {**paid, "payment_status": "unpaid"})
        self.assertEqual(report(created), dict(retained_placements=1, live_unreversed=0, live_reversed=0,
                                               test_unreversed=0, test_reversed=0))
        for _ in range(2):
            self.event("checkout.session.async_payment_succeeded", paid)
        with self.app.app_context():
            start = db.session.get(Placement, order["id"]).starts_at
        self.assertGreater(start, created)
        expected = dict(retained_placements=0, live_unreversed=0, live_reversed=0,
                        test_unreversed=1, test_reversed=0)
        self.assertEqual(report(start), expected)
        self.event("charge.refunded", {"payment_intent": paid["payment_intent"], "refunded": False})
        self.assertEqual(report(start), expected)
        self.event("charge.refunded", {"payment_intent": paid["payment_intent"], "refunded": True})
        self.event("checkout.session.async_payment_succeeded", paid)
        self.assertEqual(report(start), {**expected, "test_unreversed": 0, "test_reversed": 1})
        self.assertEqual(report(created)["test_reversed"], 0)
        self.assertEqual(self.client.get("/api/banners").json, [])

    def test_live_checkout_requires_the_mode_the_employer_reviewed(self):
        order = self.draft("standard")
        path = f'/api/placements/{order["id"]}/checkout'
        self.app.config["STRIPE_SECRET_KEY"] = "sk_live_fixture"
        with patch("utils.placement_billing.stripe_client") as provider:
            for body in (None, {}, {"checkout_mode": "test"}, {"checkout_mode": None}):
                response = self.client.post(path, headers=self.employer, json=body)
                self.assertEqual(response.status_code, 409)
                self.assertEqual(response.json["code"], "checkout_mode_changed")
            provider.assert_not_called()
            with self.app.app_context():
                saved = db.session.get(Placement, order["id"])
                self.assertEqual((saved.status, saved.attempt, saved.session_id), ("draft", 1, None))
                self.assertEqual(EmployerBillingCustomer.query.count(), 0)
                self.assertEqual(PlacementPayment.query.count(), 0)

    def test_hosted_sandbox_purchases_and_mode_mismatch(self):
        self.app.config["JOBBOARD_ENV"] = "production"
        self.assertEqual(self.client.get("/api/plans").json["checkout_mode"], "test")
        payments = []
        for plan, amount, days in (("standard", 2900, 30), ("featured", 5900, 30),
                                   ("spotlight", 9900, 30), ("sponsor", 4900, 7)):
            with self.subTest(plan=plan):
                order = self.draft(plan)
                self.assertEqual((order["amount"], order["days"]), (amount, days))
                paid = self.checkout(order)
                wrong_mode = self.event_body("checkout.session.completed", {**paid, "livemode": True})
                self.assertEqual(self.client.post("/api/billing/webhook", **wrong_mode).status_code, 400)
                self.event("checkout.session.completed", paid)
                self.event("checkout.session.completed", paid)
                payments.append(paid)
        orders = self.client.get("/api/placements", headers=self.employer).json
        self.assertEqual(len(orders), 4)
        for order in orders:
            self.assertEqual(order["status"], "test_paid")
            self.assertIsNone(order["job_id"])
            self.assertTrue(order["has_payment_document"])
            self.assertEqual(order["ends_at"] - order["starts_at"], order["days"] * 86400)
        self.assertEqual(self.client.get("/api/banners?country=US").json, [])
        self.assertEqual(self.client.get("/api/banners").json, [])
        self.assertEqual(self.client.get("/api/jobs?page=1").json["total"], 1)
        for paid in payments:
            self.event("charge.refunded", {"payment_intent": paid["payment_intent"], "refunded": True})
            self.event("checkout.session.completed", paid)
        orders = self.client.get("/api/placements", headers=self.employer).json
        self.assertEqual([order["status"] for order in orders], ["reversed"] * 4)
        with self.app.app_context():
            self.assertEqual(PlacementPayment.query.count(), 4)
            self.assertEqual(Job.query.count(), 1)  # The original publisher fixture.

    def test_billing_portal_and_payment_documents_are_owner_only(self):
        other = self.register("second-employer", "employer")
        order = self.draft()
        path = f'/api/placements/{order["id"]}/payment-document'
        self.assertEqual(self.client.get(path, headers=self.employer).status_code, 404)
        paid = self.checkout(order)
        self.event("checkout.session.completed", paid)
        self.assertEqual(self.client.get(path, headers=other).status_code, 404)
        self.assertEqual(self.client.post("/api/billing/portal", headers=self.seeker).status_code, 403)
        self.assertEqual(self.client.post("/api/billing/portal", headers=other, json={"customer": "cus_purchaser"}).status_code, 409)
        intent = {"id": paid["payment_intent"], "latest_charge": {"receipt_url": "https://pay.stripe.com/receipts/test"}}
        invoice = {"status": "paid", "hosted_invoice_url": "https://invoice.stripe.com/i/test"}
        with patch("utils.employer_billing.stripe_client") as client:
            provider = client.return_value.v1
            provider.billing_portal.sessions.create.return_value.url = "https://billing.stripe.com/p/session/test"
            self.assertEqual(self.client.post("/api/billing/portal", headers=self.employer,
                json={"customer": "cus_other"}).json["url"], "https://billing.stripe.com/p/session/test")
            provider.billing_portal.sessions.create.assert_called_once_with({"customer": "cus_purchaser",
                "configuration": "bpc_fixture", "return_url": "https://board.example/?view=employer"})
            retrieve = provider.checkout.sessions.retrieve.return_value.to_dict
            retrieve.return_value = {**paid, "invoice": invoice, "payment_intent": intent}
            self.assertEqual(self.client.get(path, headers=self.employer).json["url"], invoice["hosted_invoice_url"])
            retrieve.return_value = {**paid, "invoice": None, "payment_intent": intent}
            self.assertEqual(self.client.get(path, headers=self.employer).json["url"], intent["latest_charge"]["receipt_url"])
            retrieve.return_value = {**paid, "invoice": invoice, "payment_intent": {**intent, "id": "pi_other"}}
            self.assertEqual(self.client.get(path, headers=self.employer).status_code, 404)
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(EmployerBillingCustomer)).customer_id, "cus_purchaser")

    def test_setup_reuses_only_the_job_board_portal(self):
        def configuration(identifier, metadata):
            return Configuration.construct_from({"id": identifier, "metadata": metadata}, None)
        with patch("utils.employer_billing.stripe_client") as client:
            configs = client.return_value.v1.billing_portal.configurations
            configs.list.return_value.auto_paging_iter.return_value = [
                configuration("bpc_other", {}),
                configuration("bpc_board", {"integration": "codediggs_jobboard_invoice_history_v1"}),
            ]
            result = self.app.test_cli_runner().invoke(args=["setup-billing-portal"])
            self.assertEqual(result.exit_code, 0, result.exception)
            self.assertIn("STRIPE_BILLING_PORTAL_CONFIGURATION=bpc_board", result.output)
            configs.create.assert_not_called()

    def test_refund_within_a_day_ends_a_standard_listing_and_keeps_the_employer_records(self):
        # The employer page promises a refund within 24 hours. An operator issues it in Stripe.
        order = self.draft("standard")
        paid = self.checkout(order)
        self.event("checkout.session.completed", paid)
        mine = lambda: self.client.get("/api/placements", headers=self.employer).json[0]
        job = mine()["job_id"]
        self.assertEqual(mine()["status"], "active")
        self.assertEqual(self.client.get(f"/api/jobs/{job}").status_code, 200)
        self.assertEqual(self.upload(pdf(), "cv.pdf").status_code, 200)
        version = self.client.get("/api/me/resume", headers=self.seeker).json["resume"]["version"]
        sent = self.client.post(f"/api/jobs/{job}/applications", headers=self.seeker,
                                json={"name": "Fixture Applicant", "consent": True, "resume_version": version})
        self.assertEqual(sent.status_code, 201)

        # A partial refund, such as a goodwill credit, leaves the listing running.
        self.event("charge.refunded", {"payment_intent": paid["payment_intent"], "refunded": False})
        self.assertEqual(mine()["status"], "active")
        self.assertEqual(self.client.get(f"/api/jobs/{job}").status_code, 200)

        # Refunding the rest makes the refund full: the listing ends at once and leaves the board.
        before = int(time.time())
        self.event("charge.refunded", {"payment_intent": paid["payment_intent"], "refunded": True})
        placement = mine()
        self.assertEqual(placement["status"], "reversed")
        self.assertLessEqual(placement["ends_at"], int(time.time()))
        self.assertGreaterEqual(placement["ends_at"], before - 1)
        self.assertEqual(self.client.get(f"/api/jobs/{job}").status_code, 404)
        self.assertNotIn(job, [j["id"] for j in self.client.get("/api/jobs?page=1&country=US").json["jobs"]])
        self.assertEqual(self.client.post(f"/api/jobs/{job}/applications", headers=self.seeker,
                                          json={"name": "Late", "consent": True, "resume_version": version}).status_code, 404)
        # A repeated payment notification cannot bring it back.
        self.event("checkout.session.completed", paid)
        self.assertEqual(mine()["status"], "reversed")
        self.assertEqual(self.client.get(f"/api/jobs/{job}").status_code, 404)
        # The employer keeps the purchase record and the applications already received.
        applications = self.client.get("/api/placements/" + order["id"] + "/applications", headers=self.employer)
        self.assertEqual([a["id"] for a in applications.json], [sent.json["id"]])
        self.assertTrue(placement["has_payment_document"])

    def test_paying_employer_can_fix_a_live_listing_count_applicants_and_post_again(self):
        order = self.draft("standard")
        self.event("checkout.session.completed", self.checkout(order))
        mine = lambda: self.client.get("/api/placements", headers=self.employer).json[0]
        job = mine()["job_id"]
        self.assertEqual(mine()["applications"], 0)
        self.assertEqual(self.upload(pdf(), "cv.pdf").status_code, 200)
        version = self.client.get("/api/me/resume", headers=self.seeker).json["resume"]["version"]
        self.assertEqual(self.client.post(f"/api/jobs/{job}/applications", headers=self.seeker, json={
            "name": "Fixture Applicant", "consent": True, "resume_version": version}).status_code, 201)
        self.assertEqual(mine()["applications"], 1)

        # A typo found after paying can be fixed; title, company and country stay as bought.
        fix = {"description": "Teaching position, corrected.", "region": "Newark", "salary_text": "USD 70,000",
               "title": "Something else", "company": "Other", "country": "DE"}
        other = self.register("live-edit-rival", "employer")
        self.assertEqual(self.client.put(f"/api/placements/{order['id']}/listing", json=fix, headers=other).status_code, 404)
        saved = self.client.put(f"/api/placements/{order['id']}/listing", json=fix, headers=self.employer)
        self.assertEqual(saved.status_code, 200, saved.data)
        detail = self.client.get(f"/api/jobs/{job}").json
        self.assertEqual((detail["description"], detail["region"], detail["salary_text"], detail["title"], detail["company"]),
                         ("Teaching position, corrected.", "Newark", "USD 70,000", "Systems instructor", "Fixture School"))
        self.assertEqual(mine()["country"], "US")
        self.assertEqual(self.client.put(f"/api/placements/{order['id']}/listing", json={**fix, "description": ""},
                                         headers=self.employer).status_code, 400)

        # Once the time runs out the listing can't be edited, applications stay, and a new draft can reuse it.
        with self.app.app_context():
            db.session.get(Placement, order["id"]).ends_at = int(time.time()) - 1
            db.session.commit()
        self.assertEqual(mine()["status"], "expired")
        self.assertEqual(mine()["applications"], 1)
        self.assertEqual(self.client.put(f"/api/placements/{order['id']}/listing", json=fix,
                                         headers=self.employer).status_code, 409)
        again = self.draft("standard", description=mine()["description"])
        self.assertEqual((again["status"], again["description"], again["applications"]),
                         ("draft", "Teaching position, corrected.", None))

    def test_private_immutable_application_and_withdrawal(self):
        other_employer = self.register("other-buyer", "employer")
        other_seeker = self.register("other-applicant", "seeker")
        order = self.draft()
        self.event("checkout.session.completed", self.checkout(order))
        target = self.client.get("/api/banners").json[0]["job_id"]
        apply = f"/api/jobs/{target}/applications"
        self.assertEqual(self.client.post(apply, json={"name":"Test","consent":True}, headers=self.seeker).status_code, 409)
        uploaded = self.upload(pdf(), "first.pdf")
        self.assertEqual(uploaded.status_code, 200, uploaded.data)
        original = self.client.get("/api/me/resume/download", headers=self.seeker)
        self.assertEqual(original.headers["Cache-Control"], "private, no-store")
        self.assertIn("attachment;", original.headers["Content-Disposition"])
        self.assertEqual(self.client.get("/api/me/resume/download", headers=other_seeker).status_code, 404)
        self.assertEqual(self.client.get("/api/me/resume/download", headers=self.employer).status_code, 403)
        self.assertEqual(self.client.post(apply, json={"name":"Test","consent":False}, headers=self.seeker).status_code, 400)
        payload = {"name":"Fixture Applicant","consent":True, "resume_version": uploaded.json["resume"]["version"]}
        self.assertEqual(self.client.post(apply, json={**payload, "resume_version":"earlier-version"}, headers=self.seeker).status_code, 409)
        sent = self.client.post(apply, json=payload, headers=self.seeker)
        self.assertEqual(sent.status_code, 201)
        self.assertEqual(self.client.post(apply, json=payload, headers=self.seeker).status_code, 409)
        self.assertEqual(self.upload(pdf(2), "second.pdf").status_code, 200)
        self.assertIsNone(self.client.delete("/api/me/resume", headers=self.seeker).json["resume"])
        applications = "/api/placements/" + order["id"] + "/applications"
        self.assertEqual(self.client.get(applications, headers=other_employer).status_code, 404)
        self.assertEqual(self.client.get(applications, headers=self.employer).json[0]["email"], "applicant@example.invalid")
        download = applications + "/" + sent.json["id"] + "/resume"
        self.assertEqual(self.client.get(download, headers=other_employer).status_code, 404)
        self.assertEqual(self.client.get(download, headers=self.employer).data, original.data)
        with self.app.app_context():
            self.assertFalse(db.session.get(JobApplication, sent.json["id"]).document.startswith(b"%PDF"))
            self.assertIsNone(db.session.scalar(db.select(ApplicantResume)))
        self.assertEqual(self.client.get("/api/me/applications", headers=other_seeker).json, [])
        path = "/api/me/applications/" + sent.json["id"]
        self.assertEqual(self.client.delete(path, headers=other_seeker).status_code, 404)
        self.assertEqual(self.client.delete(path, headers=self.seeker).status_code, 200)
        self.assertEqual(self.client.get(download, headers=self.employer).status_code, 404)
        self.assertEqual(self.client.get(applications, headers=self.employer).json, [])

    def snapshot(self, path):
        source_path = Path(self.temp.name) / "test.db"
        with closing(sqlite3.connect(source_path.as_uri() + "?mode=ro", uri=True)) as source:
            with closing(sqlite3.connect(path)) as dest:
                source.backup(dest)

    def check_restore_counts(self, expected, *options):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        before = [hashlib.sha256(p.read_bytes()).digest() for p in (reference, candidate)]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = check_restore(["--reference", str(reference), "--candidate", str(candidate), *options])
        self.assertEqual((code, err.getvalue()), (int(bool(expected)), ""))
        self.assertEqual(before, [hashlib.sha256(p.read_bytes()).digest() for p in (reference, candidate)])
        counts = {}
        for line in out.getvalue().splitlines():
            self.assertRegex(line, r"^(reference|candidate)_[a-z_]+=[0-9]+$")
            name, value = line.split("=")
            counts[name] = int(value)
        self.assertEqual({k: v for k, v in counts.items() if v}, expected)
        return counts

    def test_restore_preserves_purchases_and_reports_only_counts(self):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        paid = self.checkout(self.draft("spotlight"))
        self.snapshot(candidate)
        self.event("checkout.session.completed", paid)
        self.snapshot(reference)
        check = self.check_restore_counts

        # The old backup still has a pending order. Neither copy has a reversal or an application.
        check({"reference_only_unreversed_payments": 1, "reference_only_paid_placements": 1})
        self.event("charge.refunded", {"payment_intent": paid["payment_intent"], "refunded": False})
        self.event("checkout.session.completed", paid)
        self.snapshot(candidate)
        check({})
        with closing(sqlite3.connect(candidate)) as copy:
            copy.execute("DELETE FROM placement_payment")
            copy.commit()
        check({"reference_only_unreversed_payments": 1})

        for change in (
            "UPDATE placement SET owner_id = owner_id + 1",
            "UPDATE placement SET amount = amount + 1",
            "UPDATE placement SET days = days - 1",
            "UPDATE placement SET session_id = 'different-session'",
            "UPDATE placement SET payment_intent = 'different-intent'",
            "DELETE FROM job WHERE id IN (SELECT job_id FROM placement)",
            "DELETE FROM job_deadline",
            "UPDATE job_deadline SET expires_at = expires_at + 1",
        ):
            with self.subTest(change=change):
                self.snapshot(candidate)
                with closing(sqlite3.connect(candidate)) as copy:
                    copy.execute(change)
                    copy.commit()
                check({"reference_only_paid_placements": 1, "candidate_only_paid_placements": 1})

    def test_restore_checks_pending_checkout_identity_terms_and_content(self):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        order = self.draft("standard")
        self.checkout(order)
        self.draft("spotlight")
        self.snapshot(reference)
        self.snapshot(candidate)
        option = "--include-pending-checkouts"
        self.assertIn("candidate_only_pending_checkouts", self.check_restore_counts({}, option))
        with closing(sqlite3.connect(candidate)) as copy, copy:
            copy.execute("UPDATE placement SET title='Unrelated edit' WHERE status='draft'")
        self.check_restore_counts({}, option)
        for change in ("owner_id=owner_id+1", "session_id='cs_live_different'", "attempt=attempt+1",
                       "amount=amount+1", "days=days-1", "plan='featured'", "country='CA'",
                       "title='Other'", "description='Changed'", "salary_text=NULL"):
            with self.subTest(change=change):
                self.snapshot(candidate)
                with closing(sqlite3.connect(candidate)) as copy, copy:
                    self.assertEqual(copy.execute("UPDATE placement SET " + change + " WHERE status='pending'").rowcount, 1)
                self.assertNotIn("candidate_only_pending_checkouts", self.check_restore_counts({}))
                self.check_restore_counts({"candidate_only_pending_checkouts": 1,
                                           "reference_only_pending_checkouts": 1}, option, "--include-listing-content")
        with closing(sqlite3.connect(candidate)) as copy, copy:
            copy.execute("UPDATE placement SET status='draft', session_id=NULL WHERE status='pending'")
        self.check_restore_counts({"reference_only_pending_checkouts": 1}, option)

    def test_restore_flags_missing_pending_session_until_signed_recovery(self):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        _, paid, waiting = self.pending_without_session()
        option = "--include-pending-checkouts"
        self.snapshot(reference)
        self.snapshot(candidate)
        self.check_restore_counts({})
        self.check_restore_counts({"reference_pending_review": 1, "candidate_pending_review": 1}, option)
        self.event("checkout.session.completed", waiting)
        self.snapshot(reference)
        self.check_restore_counts({"candidate_pending_review": 1, "reference_only_pending_checkouts": 1,
                                   "candidate_only_pending_checkouts": 1}, option)
        self.snapshot(candidate)
        self.check_restore_counts({}, option)
        self.event("checkout.session.async_payment_succeeded", paid)
        self.snapshot(reference)
        self.check_restore_counts({"candidate_only_pending_checkouts": 1, "reference_only_unreversed_payments": 1,
                                   "reference_only_paid_placements": 1, "reference_only_paid_listing_content": 1},
                                  option, "--include-listing-content")
        self.snapshot(candidate)
        self.check_restore_counts({}, option, "--include-listing-content")

    def test_restore_identical_pending_rows_can_still_need_review(self):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        self.checkout(self.draft("sponsor", ""))
        for change in ("session_id=''", "session_id='unknown'", "attempt=0", "payment_intent='pi_unmatched'",
                       "starts_at=1", "ends_at=1", "job_id=1"):
            with self.subTest(change=change):
                for path in (reference, candidate):
                    self.snapshot(path)
                    with closing(sqlite3.connect(path)) as copy, copy:
                        self.assertEqual(copy.execute("UPDATE placement SET " + change).rowcount, 1)
                self.check_restore_counts({"reference_pending_review": 1, "candidate_pending_review": 1},
                                          "--include-pending-checkouts")

    def test_restore_checks_paid_content_separately_from_purchases(self):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        for order in (self.draft("spotlight"), self.draft("sponsor", "")):
            self.event("checkout.session.completed", self.checkout(order))
        self.snapshot(reference)
        self.snapshot(candidate)
        option = "--include-listing-content"
        self.assertIn("candidate_only_paid_listing_content", self.check_restore_counts({}, option))
        changed = {"candidate_only_paid_listing_content": 1, "reference_only_paid_listing_content": 1}
        for change in (
            "UPDATE job SET title='Different' WHERE id IN (SELECT job_id FROM placement)",
            "UPDATE job SET description='Different' WHERE id IN (SELECT job_id FROM placement)",
            "UPDATE job SET region='West' WHERE id IN (SELECT job_id FROM placement)",
            "UPDATE job SET country='Germany' WHERE id IN (SELECT job_id FROM placement)",
            "UPDATE job SET apply_url='https://different.example/' WHERE id IN (SELECT job_id FROM placement)",
            "UPDATE placement SET salary_text=NULL WHERE plan='spotlight'",
            "UPDATE placement SET title='Different' WHERE plan='spotlight'",
            "UPDATE placement SET company='Different' WHERE plan='sponsor'",
            "UPDATE placement SET description='Different' WHERE plan='sponsor'",
            "INSERT INTO job_origin(job_id,source,external_id,active) "
            "SELECT job_id,'platsbanken','fixture',0 FROM placement WHERE plan='spotlight'",
        ):
            with self.subTest(change=change):
                self.snapshot(candidate)
                with closing(sqlite3.connect(candidate)) as copy, copy:
                    self.assertEqual(copy.execute(change).rowcount, 1)
                self.assertNotIn("candidate_only_paid_listing_content", self.check_restore_counts({}))
                self.check_restore_counts(changed, option)

        # An existing source can hide a previously visible job without changing its name.
        for path, active in ((reference, 1), (candidate, 0)):
            self.snapshot(path)
            with closing(sqlite3.connect(path)) as copy, copy:
                copy.execute("INSERT INTO job_origin(job_id,source,external_id,active) "
                             "SELECT job_id,'platsbanken','fixture',? FROM placement WHERE plan='spotlight'",
                             (active,))
        self.check_restore_counts(changed, option)

    def test_restore_limits_additional_locations_and_support_to_paid_listings(self):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        self.event("checkout.session.completed", self.checkout(self.draft("spotlight")))
        self.draft("standard")
        self.snapshot(reference)
        self.snapshot(candidate)
        option = "--include-listing-content"
        with closing(sqlite3.connect(candidate)) as copy, copy:
            self.assertEqual(copy.execute("UPDATE placement SET title='Edited draft' WHERE status='draft'").rowcount, 1)
            self.assertEqual(copy.execute("UPDATE job SET title='Unrelated' WHERE title='Legacy vacancy'").rowcount, 1)
            copy.execute("INSERT INTO job_place(job_id,country,region) "
                         "SELECT id,'Germany','Berlin' FROM job WHERE title='Unrelated'")
            copy.execute("INSERT INTO job_support_fact(job_id,kind) SELECT id,'fixture' FROM job WHERE title='Unrelated'")
        self.check_restore_counts({}, option)
        with closing(sqlite3.connect(candidate)) as copy, copy:
            copy.executemany("INSERT INTO job_place(job_id,country,region) "
                             "SELECT job_id,'Germany',? FROM placement WHERE plan='spotlight'",
                             [("Berlin",), ("Bonn",)])
            copy.execute("INSERT INTO job_support_fact(job_id,kind) "
                         "SELECT job_id,'fixture' FROM placement WHERE plan='spotlight'")
            copy.execute("DELETE FROM placement_payment")
        self.check_restore_counts({"candidate_only_paid_listing_places": 2,
                                   "candidate_only_paid_listing_support": 1,
                                   "reference_only_unreversed_payments": 1}, option)

    def test_restore_missing_content_table_fails_only_when_requested(self):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        self.snapshot(reference)
        self.snapshot(candidate)
        with closing(sqlite3.connect(candidate)) as copy, copy:
            copy.execute("DROP TABLE job_origin")
        self.check_restore_counts({})
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = check_restore(["--reference", str(reference), "--candidate", str(candidate),
                                  "--include-listing-content"])
        self.assertEqual((code, out.getvalue()), (2, ""))
        self.assertEqual(err.getvalue().strip(), "Could not read the Marketplace tables from both snapshots.")

    def test_restore_distinguishes_sponsor_closure_and_private_test_orders(self):
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"
        sponsor = self.draft("sponsor", "")
        self.event("checkout.session.completed", self.checkout(sponsor))
        self.app.config["JOBBOARD_ENV"] = "production"
        self.event("checkout.session.completed", self.checkout(self.draft("standard")))
        self.snapshot(candidate)
        closed = self.client.post(f"/api/placements/{sponsor['id']}/close", headers=self.employer)
        self.assertEqual(closed.status_code, 200)
        self.snapshot(reference)
        changed = {"reference_only_paid_placements": 1, "candidate_only_paid_placements": 1}
        self.assertEqual({k: v for k, v in compare_restore(reference, candidate).items() if v}, changed)
        self.snapshot(candidate)
        self.assertFalse(any(compare_restore(reference, candidate).values()))
        for change in ("UPDATE placement SET country = 'JP' WHERE status = 'closed'",
                       "UPDATE placement SET url = 'https://different.example/' WHERE status = 'closed'",
                       "UPDATE placement SET status = 'active' WHERE status = 'test_paid'"):
            with self.subTest(change=change):
                self.snapshot(candidate)
                with closing(sqlite3.connect(candidate)) as copy:
                    copy.execute(change)
                    copy.commit()
                self.assertEqual({k: v for k, v in compare_restore(reference, candidate).items() if v}, changed)

    def test_restore_withdrawal_and_payment_reversal(self):
        order = self.draft("spotlight")
        paid = self.checkout(order)
        self.event("checkout.session.completed", paid)
        _, _, waiting = self.pending_without_session()
        job = self.client.get("/api/banners").json[0]["job_id"]
        control = self.register("still-consenting", "seeker")
        applications = f"/api/placements/{order['id']}/applications"

        def submit(headers, pages):
            version = self.upload(pdf(pages), who=headers).json["resume"]["version"]
            sent = self.client.post(f"/api/jobs/{job}/applications", headers=headers, json={
                "consent": True, "name": "Recovery fixture", "resume_version": version})
            self.assertEqual(sent.status_code, 201)
            return sent.json["id"]

        withdrawn, retained = submit(self.seeker, 1), submit(control, 2)
        withdrawn_file = f"{applications}/{withdrawn}/resume"
        control_file = f"{applications}/{retained}/resume"
        expected_pdf = self.client.get(control_file, headers=self.employer).data
        self.assertTrue(expected_pdf.startswith(b"%PDF-"))
        folder = Path(self.temp.name)
        reference, candidate = folder / "verified copy.db", folder / "candidate.db"

        def apply_changes(client):
            response = client.delete("/api/me/applications/" + withdrawn, headers=self.seeker)
            self.assertEqual(response.status_code, 200)
            refund = {"refunded": True, "payment_intent": paid["payment_intent"]}
            for kind, obj in (("charge.refunded", refund), ("charge.refunded", refund),
                              ("checkout.session.completed", paid),
                              ("checkout.session.completed", waiting),
                              ("charge.dispute.created", {"payment_intent": "pi_fixture_unfulfilled"})):
                self.assertEqual(client.post("/api/billing/webhook", **signed_test_event(kind, obj)).status_code, 200)

        self.snapshot(candidate)
        apply_changes(self.client)
        self.snapshot(reference)
        changes = {
            "candidate_only_application_grants": 1,
            "candidate_only_unreversed_payments": 1,
            "candidate_only_paid_placements": 1,
            "reference_only_reversed_payments": 2,
            "reference_only_reversed_placements": 1,
        }
        self.check_restore_counts(changes)
        options = ("--include-listing-content", "--include-pending-checkouts")
        self.check_restore_counts({**changes, "candidate_only_paid_listing_content": 1,
                                   "candidate_only_pending_checkouts": 1, "reference_only_pending_checkouts": 1,
                                   "candidate_pending_review": 1}, *options)

        restored = create_app({**self.app.config, "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(candidate)})
        client = agreed_client(restored)
        # An isolated pre-withdrawal copy still grants access until the later changes are replayed.
        self.assertEqual(client.get(withdrawn_file, headers=self.employer).status_code, 200)
        apply_changes(client)
        self.check_restore_counts({}, *options)
        self.assertEqual(client.get(withdrawn_file, headers=self.employer).status_code, 404)
        self.assertEqual(client.get(control_file, headers=self.employer).data, expected_pdf)
        self.assertEqual(client.get(f"/api/jobs/{job}").status_code, 404)
        self.assertEqual(client.get("/api/banners").json, [])

        # Equal row counts can hide a substituted grant or a partially restored public job deadline.
        with closing(sqlite3.connect(candidate)) as db_copy:
            db_copy.execute("UPDATE job_application SET id = ? WHERE id = ?", ("different-consent", retained))
            db_copy.execute("UPDATE job_deadline SET expires_at = ? WHERE job_id = ?", (int(time.time()) + 86400, job))
            db_copy.commit()
        differences = compare_restore(reference, candidate)
        self.assertEqual({k: v for k, v in differences.items() if v}, {
            "candidate_only_application_grants": 1,
            "reference_only_application_grants": 1,
            "candidate_inconsistent_reversals": 1,
        })

    def test_profile_download_matches_the_displayed_version(self):
        path = "/api/me/resume/download"
        first = self.upload(pdf(), "my-resume.pdf").json["resume"]["version"]
        headers = {**self.seeker, "If-Match": f'"{first}"'}
        original = self.client.get(path, headers=headers)
        self.assertEqual(original.status_code, 200)
        self.assertEqual(original.get_etag(), (first, False))
        self.assertEqual(original.data, self.client.get(path, headers=self.seeker).data)

        second = self.upload(pdf(2), "my-resume.pdf").json["resume"]["version"]
        self.assertNotEqual(first, second)
        stale = self.client.get(path, headers=headers)
        self.assertEqual(stale.status_code, 412)
        self.assertEqual(stale.json["code"], "resume_changed")
        self.assertNotIn("Content-Disposition", stale.headers)
        current = self.client.get(path, headers={**self.seeker, "If-Match": f'"{second}"'})
        self.assertEqual(current.status_code, 200)
        self.assertEqual(current.get_etag(), (second, False))
        self.assertNotEqual(current.data, original.data)
        self.assertEqual(current.data, self.client.get(path, headers=self.seeker).data)

        self.client.delete("/api/me/resume", headers=self.seeker)
        removed = self.client.get(path, headers={**self.seeker, "If-Match": f'"{second}"'})
        self.assertEqual(removed.status_code, 412)
        self.assertEqual(removed.json["code"], "resume_changed")
        self.assertEqual(self.client.get(path, headers=self.seeker).status_code, 404)

    def test_upload_validation_roles_logout_and_early_closure(self):
        for data, name in ((b"fiction","resume.pdf"), (pdf(),"resume.txt"), (pdf(31),"long.pdf")):
            self.assertEqual(self.upload(data,name).status_code, 400)
        # Build a large multipart request directly so the test builder does not spool an extra file.
        head = b'--upload\r\nContent-Disposition: form-data; name="resume"; filename="large.pdf"\r\n\r\n'
        body = head + b"1" * (5 * 1024**2 + 1) + b"\r\n--upload--\r\n"
        response = self.client.put("/api/me/resume", data=body, content_type="multipart/form-data; boundary=upload",
                                   headers=self.seeker)
        self.assertEqual(response.status_code, 413)
        self.assertEqual(self.upload(pdf(), who=self.employer).status_code, 403)
        self.assertEqual(self.client.post("/api/placements", headers=self.seeker, json={}).status_code, 403)
        order = self.draft()
        self.event("checkout.session.completed", self.checkout(order))
        self.assertEqual(self.client.post("/api/placements/" + order["id"] + "/close", headers=self.employer).status_code, 200)
        self.assertEqual(self.client.get("/api/banners").json, [])
        self.assertEqual(self.client.get("/api/jobs?page=1").json["total"], 1)
        second = self.client.post("/api/login", json={"email":"applicant@example.invalid","password":"long-fixture-password"})
        self.assertEqual(self.client.post("/api/logout", headers=self.seeker).status_code, 200)
        # Reads no longer need the visitor receipt. The revoked session alone refuses access.
        self.assertEqual(self.client.get("/api/profile", headers=self.seeker).status_code, 401)
        self.client = agreed_client(self.app)
        self.assertEqual(self.client.get("/api/profile", headers=self.seeker).status_code, 401)
        self.assertEqual(self.client.get("/api/profile", headers={"Authorization":"Bearer "+second.json["access_token"]}).status_code, 200)

    def test_default_database_preserves_previous_rows(self):
        legacy = Path(self.temp.name, "jobboard.db")
        with sqlite3.connect(legacy) as original:
            original.execute("create table previous (id integer)")
            original.execute("insert into previous values (42)")
        self.assertEqual(private_database(self.temp.name), "sqlite:///jobboard-private.db")
        with sqlite3.connect(Path(self.temp.name, "jobboard-private.db")) as dest:
            self.assertEqual(dest.execute("select id from previous").fetchone(), (42,))
            dest.execute("insert into previous values (43)")
        private_database(self.temp.name)
        with sqlite3.connect(legacy) as original:
            self.assertEqual(original.execute("select count(*) from previous").fetchone(), (1,))

    def test_recovery_code_rotation_single_use_and_session_invalidation(self):
        endpoint = "/api/account/recovery-code"
        self.assertEqual(self.client.post(endpoint, json={"password":"wrong"}, headers=self.seeker).status_code, 400)
        def issue():
            return self.client.post(endpoint, json={"password":"long-fixture-password"}, headers=self.seeker).json["code"]
        first, second = issue(), issue()
        def reset(code):
            return self.client.post("/api/account/reset-password", json={"email":"applicant@example.invalid",
                "password":"my replacement passphrase", "code":code}).status_code
        self.assertEqual(reset(first), 400)
        self.assertEqual(reset(second), 200)
        self.assertEqual(reset(second), 400)
        self.assertEqual(self.client.get("/api/profile", headers=self.seeker).status_code, 401)
        new = self.client.post("/api/login", json={"email":"applicant@example.invalid","password":"my replacement passphrase"})
        self.assertEqual(new.status_code, 200)
        self.assertEqual(self.client.get("/api/profile", headers={"Authorization":"Bearer "+new.json["access_token"]}).status_code, 200)
        self.assertEqual(self.client.get("/api/profile", headers=self.employer).status_code, 200)

    def test_draft_edit_is_owner_only_and_locked_at_checkout(self):
        order = self.draft()
        path = "/api/placements/" + order["id"]
        values = {**order, "title":"Updated systems instructor", "amount":1, "plan":"sponsor"}
        other = self.register("different-company", "employer")
        self.assertEqual(self.client.put(path, json=values, headers=other).status_code, 404)
        edited = self.client.put(path, json=values, headers=self.employer)
        self.assertEqual(edited.status_code, 200)
        self.assertEqual((edited.json["title"], edited.json["plan"], edited.json["amount"]),
                         ("Updated systems instructor", "spotlight", 9900))
        self.checkout(order)
        self.assertEqual(self.client.put(path, json=values, headers=self.employer).status_code, 409)

    def test_japan_publisher_flow_preserves_links_and_holds_direct_checkout(self):
        self.app.config["JAPAN_PUBLISHER_APPLICATIONS_ONLY"] = True
        with self.app.app_context():
            jp = Job(title="Published position", country="Japan", region="Tokyo", apply_url="https://publisher.example/job")
            db.session.add(jp)
            db.session.commit()
            job_id = jp.id
        detail = self.client.get("/api/jobs/" + str(job_id)).json
        self.assertEqual(detail["application_method"], "publisher")
        self.assertEqual(detail["apply_url"], "https://publisher.example/job")
        order = self.draft("standard", "JP")
        self.assertTrue(order["checkout_hold"])
        path = "/api/placements/" + order["id"] + "/checkout"
        with patch("utils.placement_billing.stripe.StripeClient") as provider:
            self.assertEqual(self.client.post(path, headers=self.employer).status_code, 409)
            provider.assert_not_called()
        self.assertIsNone(self.draft("sponsor", "JP")["checkout_hold"])
        self.assertIsNone(self.draft("standard", "US")["checkout_hold"])
        # The price page names the held countries before anyone signs up.
        self.assertEqual(self.client.get("/api/plans").json["checkout_held_countries"], ["JP"])
        # Existing direct listings also respect the change if the review setting is enabled later.
        self.app.config["JAPAN_PUBLISHER_APPLICATIONS_ONLY"] = False
        self.event("checkout.session.completed", self.checkout(order))
        job_id = next(o["job_id"] for o in self.client.get("/api/placements", headers=self.employer).json if o["id"] == order["id"])
        self.app.config["JAPAN_PUBLISHER_APPLICATIONS_ONLY"] = True
        self.assertEqual(self.client.get("/api/jobs/" + str(job_id)).json["application_method"], "paused")
        self.assertEqual(self.client.post(f"/api/jobs/{job_id}/applications", json={"consent":True, "name":"Test"},
                                          headers=self.seeker).status_code, 409)
