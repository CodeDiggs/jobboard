import json
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from bs4 import BeautifulSoup

from app import create_app
from extensions import db
from models import GetOnBoardOffer, SourceRefresh
from utils import getonboard, hosted_refresh
from utils.feed_common import PublisherRateLimit
from utils.source_policy import authorized


def notice(key, **changes):
    return dict({"id": key, "country": "Chile, Perú", "city": "Santiago or Lima", "region": "",
                 "title": "Vacante de ejemplo", "company": "Empresa de ejemplo",
                 "url": "https://www.getonbrd.com/empleos/programacion/" + key, "salary": "",
                 "expire": (datetime.now(timezone.utc) + timedelta(days=4)).strftime("%d/%m/%Y")}, **changes)


def attributes(**changes):
    cities = [{"attributes": {"name": city, "country": country}}
              for city, country in (("Santiago", "Chile"), ("Lima", "Peru"), ("Quito", "Ecuador"))]
    return dict({"remote": False, "remote_modality": "hybrid", "published_at": 5,
                 "location_cities": {"data": cities},
                 "benefits": "<p>Hora<strong>rio</strong> flexible.</p><script>bad()</script>"}, **changes)


class WebsiteCollectionTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = self.app.test_client()

    def refresh(self, feed, records):
        with self.app.app_context(), patch.object(getonboard, "publisher_feed", return_value=feed), \
                patch.object(getonboard, "search_pages", return_value=records):
            return getonboard.refresh()

    def test_original_fields_places_and_export_boundary(self):
        self.refresh({"sample": notice("sample"), "remote": notice("remote"), "expired": notice("expired", expire="01/01/2020")},
                     [("sample", attributes()), ("remote", attributes(remote=True, remote_modality="remote_local")),
                      ("expired", attributes()), ("missing", attributes())])
        self.assertFalse(authorized("getonboard"))
        directory = {item["code"]: item["count"] for item in self.client.get("/api/countries?view=directory").json}
        self.assertEqual((directory["CL"], directory["PE"], directory["EC"]), (1, 1, 0))
        self.assertEqual(self.client.get("/api/regions?country=PE").json, ["Lima"])
        listing = self.client.get("/api/jobs?country=CL&region=Santiago&page=1").json
        self.assertEqual((listing["jobs"], listing["total"], listing["website_collection"]["total"]), ([], 0, 1))
        self.assertNotIn("Vacante de ejemplo", json.dumps(listing))
        self.assertNotIn("website_collection", self.client.get("/api/jobs?country=CL&region=Valdivia&page=1").json)
        self.assertEqual(self.client.get("/api/jobs?country=CL").json, [])
        self.assertEqual(self.client.get("/api/aggregate/all?country=CL").json, [])
        self.assertEqual(self.client.get("/api/jobs/1").status_code, 404)
        result = self.client.get(listing["website_collection"]["url"], headers={"Accept-Language": "es"})
        self.assertEqual(result.headers["Content-Security-Policy"], "frame-ancestors 'none'")
        self.assertEqual(result.mimetype, "text/html")
        page = BeautifulSoup(result.data, "html.parser")
        self.assertEqual(page.html["lang"], "es")
        self.assertEqual(page.article.h2.get_text(strip=True), "Vacante de ejemplo")
        self.assertIn("Horario flexible.", page.article.get_text())
        self.assertNotIn("bad()", page.article.get_text())
        self.assertEqual({link["href"] for link in page.article.select("a")}, {notice("sample")["url"]})
        self.assertIn("Get on Board", page.article.get_text())
        self.assertFalse(page.select("iframe, form, [class*=banner], [class*=featured]"))

    def test_edits_withdrawals_and_last_complete_check(self):
        self.refresh({"one": notice("one")}, [("one", attributes())])
        def interrupted():
            yield "two", attributes()
            raise ValueError("incomplete next page")
        with self.assertRaises(ValueError):
            self.refresh({"two": notice("two")}, interrupted())
        self.assertIn("Vacante de ejemplo", self.client.get("/boards/technology/PE").text)
        self.refresh({"one": notice("one", title="Título nuevo", salary="1000 USD/month")}, [("one", attributes())])
        self.assertIn("Título nuevo", self.client.get("/boards/technology/PE").text)
        revision = self.client.get("/api/listing-version").json
        with self.app.app_context():
            saved = db.session.get(SourceRefresh, "getonboard")
            saved.started_ns = time.time_ns() - 86401 * 1_000_000_000
            db.session.commit()
        self.assertNotEqual(self.client.get("/api/listing-version").json, revision)
        self.assertNotIn("Título nuevo", self.client.get("/boards/technology/PE").text)
        self.assertNotIn("website_collection", self.client.get("/api/jobs?country=PE&page=1").json)
        self.refresh({}, [])
        with self.app.app_context():
            self.assertIsNone(db.session.get(GetOnBoardOffer, "one"))

    def test_deadlines_identity_and_partial_pagination(self):
        now = int(datetime(2026, 12, 2, tzinfo=timezone.utc).timestamp())
        row = notice("one", expire="01/12/2026")
        self.assertIsNotNone(getonboard.listing(row, attributes(), now - 1))
        self.assertIsNone(getonboard.listing(row, attributes(), now))
        self.assertIsNone(getonboard.listing(row, attributes(remote_modality="unknown"), now - 1))
        for link in ("https://example.org/jobs/one", "https://www.getonbrd.com/empleos/other"):
            with self.assertRaises(ValueError):
                getonboard.listing(dict(row, url=link), attributes(), now - 1)
        response = MagicMock()
        response.__enter__.return_value.json.side_effect = [
            {"data": [{"id": "one", "attributes": {}}], "meta": {"page": 1, "per_page": 1, "total_pages": 2}},
            {"data": [], "meta": {"page": 2, "per_page": 1, "total_pages": 2}},
        ]
        with patch.object(getonboard, "PAGE_SIZE", 1), patch.object(getonboard, "fetch_response", return_value=response):
            with self.assertRaises(ValueError):
                list(getonboard.search_pages())

    def test_preview_exclusion_and_persistent_publisher_cooldown(self):
        with TemporaryDirectory() as folder:
            database = Path(folder) / "jobs.db"
            app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(database)})
            catalog = {getonboard.SOURCE: {"access": "website", "refresh_minutes": 60}}
            with patch.object(hosted_refresh, "CATALOG", catalog), patch.object(getonboard, "refresh") as collect:
                hosted_refresh.refresh_due(app)
                app.config["PUBLIC_PREVIEW"] = True
                hosted_refresh.refresh_due(app, group="frequent")
                collect.assert_not_called()
                app.config["PUBLIC_PREVIEW"] = False
                collect.side_effect = PublisherRateLimit("www.getonbrd.com", "7200")
                with self.assertLogs(app.logger, level="WARNING"):
                    hosted_refresh.refresh_due(app, group="frequent", retry_after={})
                self.assertGreater(int(database.with_suffix(".getonboard-retry-at").read_text()), time.time() + 7100)
                hosted_refresh.refresh_due(app, group="frequent", retry_after={})
                collect.assert_called_once()
