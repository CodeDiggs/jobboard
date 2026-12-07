import asyncio
import time
import unittest
from unittest.mock import AsyncMock, patch
from urllib.parse import parse_qs, urlsplit

from app import create_app
from extensions import db
from models import VisitorAgreement
from routes.visitor_terms import EDITION, LANGUAGES, MAX_AGE, RECEIPT, TEXT, destination, signer
from utils.live_board import LiveBoard


class VisitorTermsTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = self.app.test_client()

    def details(self, query=""):
        return self.client.get("/terms?format=json" + query).get_json()

    def decision(self, **changes):
        terms = self.details()
        data = {"decision": "accept", "agree": True, "edition": terms["edition"], "challenge": terms["challenge"]}
        return self.client.post("/agreement", json={**data, **changes})

    def test_direct_routes_api_assets_and_no_implicit_assent(self):
        for url in ("/boards/nav/SJ?lang=vi", "/boards/poland/solid-jobs?page=2"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 303)
            self.assertEqual(parse_qs(urlsplit(response.location).query)["next"], [url])
            gate = self.client.get(response.location)
            self.assertIn(b'role="dialog"', gate.data)
            self.assertNotIn(b'<iframe', gate.data)
            self.assertTrue(gate.cache_control.no_store)
        for method, path in (("get", "/api/jobs?page=1"), ("post", "/api/register"), ("get", "/api/me/resume")):
            blocked = getattr(self.client, method)(path)
            self.assertEqual(blocked.status_code, 428)
            self.assertIn("terms-of-service", blocked.headers["Link"])
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertNotEqual(self.client.post("/api/billing/webhook").status_code, 428)
        with self.client.get("/theme/agreement.css") as css:
            self.assertEqual(css.status_code, 200)
        self.assertFalse(self.client.get("/agreement/status").json["accepted"])
        with self.app.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 0)

    def test_explicit_acceptance_records_current_version_and_works_on_reload(self):
        for lang in LANGUAGES:
            terms = self.details("&lang=" + lang)
            self.assertEqual(terms["language"], lang)
            self.assertEqual(len(terms["agreement"]["sections"]), 7)
            self.assertEqual(set(terms["agreement"]), set(TEXT["en"]))
            self.assertTrue(all(heading and paragraph for heading, paragraph in terms["agreement"]["sections"]))
        original = self.client.get("/terms?lang=vi")
        self.assertIn("Giới hạn trách nhiệm".encode(), original.data)
        self.assertIn(b'id="full-terms" open', original.data)
        self.assertEqual(original.headers["Content-Language"], "vi")
        accepted = self.decision(lang="vi", manual=True)
        self.assertEqual(accepted.status_code, 200)
        self.assertEqual(self.decision(lang="vi").status_code, 200)
        self.assertTrue(self.client.get_cookie(RECEIPT).http_only)
        self.assertEqual(self.client.get_cookie(RECEIPT).same_site, "Lax")
        self.assertEqual(self.client.get_cookie("ijoboard.language").value, "vi")
        self.assertTrue(self.client.get("/agreement/status").json["accepted"])
        self.assertEqual(self.client.get("/api/jobs?page=1").status_code, 200)
        with self.app.app_context():
            row = db.session.scalars(db.select(VisitorAgreement)).one()
            self.assertEqual((row.edition, row.language), (EDITION, "vi"))
            self.assertGreater(row.accepted_at, 0)
            self.assertEqual(len(row.id), 32)

    def test_incomplete_cross_site_stale_and_forged_choices_do_not_grant_access(self):
        self.assertEqual(self.decision(agree=False).status_code, 400)
        self.assertEqual(self.decision(agree="true").status_code, 400)
        self.assertEqual(self.decision(edition="old").status_code, 409)
        self.assertEqual(self.decision(challenge="wrong").status_code, 403)
        terms = self.details()
        request_data = {"edition": EDITION, "agree": True, "decision": "accept", "challenge": terms["challenge"]}
        self.assertEqual(self.client.post("/agreement", json=request_data,
                                         headers={"Sec-Fetch-Site": "cross-site"}).status_code, 403)
        self.assertEqual(self.app.test_client().post("/agreement", json=request_data).status_code, 403)
        self.client.set_cookie(RECEIPT, "a-made-up-receipt")
        self.assertFalse(self.client.get("/agreement/status").json["accepted"])
        self.client.set_cookie(RECEIPT, signer(self.app).dumps(["old", "id", "en"]))
        self.assertFalse(self.client.get("/agreement/status").json["accepted"])
        self.assertEqual(self.decision().status_code, 200)
        with patch("time.time", return_value=time.time() + MAX_AGE + 1):
            self.assertFalse(self.client.get("/agreement/status").json["accepted"])

    def test_decline_and_safe_return(self):
        terms = self.details()
        data = {"edition": EDITION, "decision": "accept", "agree": "yes", "lang": "en",
                "challenge": terms["challenge"], "next": "/?country=BZ&region=Belize"}
        self.assertEqual(self.client.post("/agreement", data=data).location, data["next"])
        decline = self.client.post("/agreement", data={**data, "decision": "decline", "agree": ""})
        self.assertEqual(decline.status_code, 303)
        self.assertIn(b"You declined", self.client.get(decline.location).data)
        self.assertEqual(self.client.get("/api/jobs").status_code, 428)
        for unsafe in ("//example.org", "/%2fexample.org", "/%5cexample.org", "/%252fexample.org", "/%0d/x",
                       "//[bad", "https://example.org", "/agreement", "/boards//example.org"):
            self.assertEqual(destination(unsafe), "/")
        for safe in ("/?country=NO", "/boards/nav/SJ?lang=vi", "/api/jobs?country=CA"):
            self.assertEqual(destination(safe), safe)

    def test_stream_checks_same_receipt(self):
        server = LiveBoard(self.app)
        server.subscribe = AsyncMock()
        scope = {"type": "http", "path": "/api/listing-events", "method": "GET", "headers": []}
        send = AsyncMock()
        asyncio.run(server(scope, AsyncMock(), send))
        self.assertEqual(send.await_args_list[0].args[0]["status"], 428)
        server.subscribe.assert_not_awaited()
        self.decision()
        cookie = self.client.get_cookie(RECEIPT)
        scope["headers"] = [(b"cookie", f"{RECEIPT}={cookie.value}".encode())]
        asyncio.run(server(scope, AsyncMock(), send))
        server.subscribe.assert_awaited_once()
