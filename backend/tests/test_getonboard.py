import json
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import GetOnBoardOffer, SourceRefresh
from utils import getonboard, hosted_refresh
from utils.feed_common import PublisherRateLimit
from utils.site_language import LANGUAGES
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
        self.client = agreed_client(self.app)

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
        self.assertFalse(page.select("iframe, main form, [class*=banner], [class*=featured]"))
        self.assertEqual([form["action"] for form in page.select("form")], ["/boards/technology/CL/language"])

    def test_reading_language_persists_across_markets_and_keeps_the_original_notice(self):
        path = "/boards/technology/CL"
        feed = {str(i): notice(str(i)) for i in range(13)}
        self.refresh(feed, [(key, attributes()) for key in feed])
        before = BeautifulSoup(self.client.get(path + "?region=Santiago&page=2").data, "html.parser")
        form = before.select_one("header form")
        self.assertEqual([option["value"] for option in form.select("select option")], ["auto", *LANGUAGES])
        self.assertEqual(form.select_one("input[name=page]")["value"], "2")
        response = self.client.post(form["action"], data={"lang": "zh-Hans", "page": 2, "region": "Santiago"})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(parse_qs(urlsplit(response.location).query),
                         {"lang": ["zh-Hans"], "page": ["2"], "region": ["Santiago"]})
        after = BeautifulSoup(self.client.get(response.location).data, "html.parser")
        self.assertEqual(after.select_one("header a")["href"], "/?country=CL&region=Santiago")
        self.assertEqual(after.select_one("select[name=lang] option[selected]")["value"], "zh-Hans")
        self.assertEqual(after.article.h2.get_text(strip=True), before.article.h2.get_text(strip=True))
        self.assertEqual(after.article.h2.a["href"], before.article.h2.a["href"])
        self.assertEqual(len(after.select("article")), 1)
        self.assertIn("发布方提供的原文", after.main.get_text())
        for market, name in (("CL", "智利"), ("PE", "秘鲁")):
            page = BeautifulSoup(self.client.get("/boards/technology/" + market,
                                                  headers={"Accept-Language": "en"}).data, "html.parser")
            self.assertEqual(page.html["lang"], "zh-Hans")
            self.assertIn(name, page.h1.get_text())
        self.assertEqual(self.client.post(path + "/language", data={"lang": "invalid"}).status_code, 400)
        self.assertEqual(self.client.post("/boards/technology/ZZ/language", data={"lang": "en"}).status_code, 404)

    def test_reset_to_automatic_follows_reader_country_across_publisher_boards(self):
        location = {"CF-IPCountry": "VN", "Accept-Language": "en"}
        board = "/boards/technology/CL"
        self.client.set_cookie("ijoboard.language", "fr")
        page = BeautifulSoup(self.client.get(board + "?lang=cs", headers=location).data, "html.parser")
        self.assertEqual(page.html["lang"], "fr")
        response = self.client.post(board + "/language", data={"lang": "auto", "region": "Santiago", "page": "1"})
        self.assertEqual(response.status_code, 303)
        self.assertNotIn("lang=", response.location)
        self.assertIsNone(self.client.get_cookie("ijoboard.language"))
        for path in (response.location, "/boards/poland/solid-jobs"):
            page = BeautifulSoup(self.client.get(path, headers=location).data, "html.parser")
            self.assertEqual(page.html["lang"], "vi")
            auto = page.select_one("select[name=lang] option[selected]")
            self.assertEqual((auto["value"], auto.get_text()), ("auto", "Tự động (Tiếng Việt)"))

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
