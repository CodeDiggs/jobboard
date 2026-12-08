import json
import time
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import HimalayasCheck, HimalayasOffer
from utils import himalayas
from utils.feed_common import PublisherRateLimit
from utils.source_policy import CATALOG, authorized


def notice(now, **changes):
    return dict({"guid": "https://himalayas.app/companies/example/jobs/example",
                 "title": "Example role", "companyName": "Example employer",
                 "applicationLink": "https://himalayas.app/companies/example/jobs/example?utm_source=api&via=site",
                 "locationRestrictions": ["Botswana"], "pubDate": now - 60, "expiryDate": now + 864000}, **changes)


class WithheldHimalayasTests(unittest.TestCase):
    def test_existing_offers_disappear_and_refresh_stops_on_policy_withdrawal(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        client = agreed_client(app)
        now = int(time.time())

        def directory():
            return {c["code"]: c["count"] for c in client.get("/api/countries?view=directory").json}

        with app.app_context():
            with patch.dict(CATALOG["himalayas"], access="website"):
                offers = himalayas.selected_offers({"jobs": [notice(now)]}, "BW", now)
                himalayas.replace_market("BW", offers, now)
                before = client.get("/api/listing-version").json
                self.assertEqual(directory()["BW"], 1)
                self.assertEqual(client.get("/boards/remote/BW?embed=1").status_code, 200)

            self.assertFalse(himalayas.enabled())
            self.assertFalse(authorized("himalayas", {"himalayas": {"reference": "old grant"}}))
            self.assertNotEqual(client.get("/api/listing-version").json, before)
            self.assertEqual(directory()["BW"], 0)
            self.assertFalse(himalayas.country_counts())
            for path in ("/boards/remote/BW", "/boards/remote/BW?embed=1&lang=vi"):
                self.assertEqual(client.get(path).status_code, 404)
            self.assertEqual(client.post("/boards/remote/BW/language", data={"lang": "en"}).status_code, 404)
            for path in ("/api/jobs", "/api/aggregate/all"):
                self.assertEqual(client.get(path + "?country=BW").json, [])
                page = client.get(path + "?country=BW&page=1").json
                self.assertEqual(page["total"], 0)
                self.assertNotIn("remote_collection", page)
            with patch.object(himalayas, "search_market") as fetch:
                himalayas.refresh_next()
                himalayas.run_loop(app)
                fetch.assert_not_called()


class RemoteWebsiteTests(unittest.TestCase):
    def setUp(self):
        # Preserve the licensed adapter's behavior using a simulated future approval.
        self.enterContext(patch.dict(CATALOG["himalayas"], access="website"))
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = agreed_client(self.app)
        self.now = int(time.time())

    def save(self, jobs):
        offers = himalayas.selected_offers({"jobs": jobs}, "BW", self.now)
        with self.app.app_context():
            himalayas.replace_market("BW", offers, self.now)

    def test_country_restriction_and_export_boundary(self):
        row = notice(self.now)
        self.save([row, row])
        self.assertFalse(authorized("himalayas"))
        def directory(query=""):
            return {c["code"]: c["count"] for c in self.client.get("/api/countries?view=directory" + query).json}
        self.assertEqual((directory()["BW"], directory()["GE"]), (1, 0))
        self.assertEqual(directory("&visa=sponsored")["BW"], 0)
        for path in ("/api/jobs?country=BW", "/api/aggregate/all?country=BW"):
            self.assertEqual(self.client.get(path).json, [])
        page = self.client.get("/api/jobs?country=BW&page=1").json
        self.assertEqual((page["jobs"], page["total"], page["remote_collection"]["total"]), ([], 0, 1))
        for field in ("title", "companyName", "guid", "applicationLink"):
            self.assertNotIn(row[field], json.dumps(page))
        for suffix in ("&region=City", "&visa=sponsored", "&housing=offered"):
            self.assertNotIn("remote_collection", self.client.get("/api/jobs?country=BW&page=1" + suffix).json)
        path = page["remote_collection"]["url"]
        response = self.client.get(path + "?embed=1&lang=vi")
        self.assertEqual(response.mimetype, "text/html")
        html = BeautifulSoup(response.data, "html.parser")
        self.assertEqual(html.html["lang"], "vi")
        self.assertIn("Việc làm từ xa", html.title.get_text())
        self.assertEqual(html.article.h2.a["href"], row["guid"])
        self.assertEqual(html.article.select("a")[-1]["href"], row["applicationLink"])
        self.assertFalse(html.select("script[type='application/ld+json'], form"))
        self.assertEqual(self.client.get("/api/jobs/1").status_code, 404)
        self.assertEqual(self.client.get("/boards/remote/BV").status_code, 404)
        self.assertEqual(self.client.post(path + "/language", data={"lang":"vi"}).status_code, 303)
        with patch.dict(self.app.config, PUBLIC_PREVIEW=True):
            self.assertEqual(self.client.get(path).status_code, 404)
            self.assertEqual(directory()["BW"], 0)

    def test_unsuitable_jobs_and_withdrawals(self):
        now = self.now
        invalid = [dict(locationRestrictions=value) for value in (None, [], ["Worldwide"], ["Africa"],
                   ["BW", "ZA"], ["BW", "Africa"], ["Georgia"])]
        invalid.extend([dict(expiryDate=now), dict(pubDate=now+1), dict(applicationLink="javascript:bad()"),
                        dict(guid="https://himalayas.app/companies/example"), dict(companyName="")])
        self.assertFalse(himalayas.selected_offers({"jobs":[notice(now, **v) for v in invalid]}, "BW", now))
        row = notice(now, locationRestrictions=["BW", "Botswana"])
        self.save([row])
        before = self.client.get("/api/listing-version").json
        with patch("time.time", return_value=now + 86401):
            self.assertNotEqual(before, self.client.get("/api/listing-version").json)
            self.assertNotIn("Example role", self.client.get("/boards/remote/BW").text)
        self.save([])
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count()).select_from(HimalayasOffer)), 0)

    def test_deferred_request_keeps_last_check_and_pauses_other_countries(self):
        self.save([notice(self.now)])
        with self.app.app_context(), patch.object(himalayas, "MARKETS", ("GE", "BW")):
            error = PublisherRateLimit("himalayas.app", "7200")
            with patch.object(himalayas, "search_market", side_effect=error) as fetch:
                himalayas.refresh_next()
                himalayas.refresh_next()
                fetch.assert_called_once_with("GE")
            self.assertEqual(db.session.get(HimalayasCheck, "*").next_check, error.retry_at)
            self.assertEqual(himalayas.country_counts(), {"BW": 1})

    def test_malformed_edition_does_not_erase_last_good_page(self):
        self.save([notice(self.now)])
        with self.app.app_context(), patch.object(himalayas, "MARKETS", ("BW",)):
            db.session.get(HimalayasCheck, "BW").next_check = 0
            db.session.commit()
            with patch.object(himalayas, "search_market", side_effect=ValueError("incomplete search")):
                himalayas.refresh_next()
            self.assertEqual(himalayas.country_counts(), {"BW": 1})
