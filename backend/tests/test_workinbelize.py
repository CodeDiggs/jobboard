import json
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from bs4 import BeautifulSoup

from agreed_client import agreed_client
from app import create_app
from routes import workinbelize_website as source


class WorkInBelizeTests(unittest.TestCase):
    path = "/jobs/inventory-clerk-example"

    def detail(self, robots="index, follow", notice=""):
        record = {"@type": "JobPosting", "url": source.ORIGIN + self.path, "title": "Inventory Clerk",
                  "jobLocation": {"address": {"addressCountry": "BZ", "addressLocality": "Ladyville"}},
                  "hiringOrganization": {"name": "Example"}, "validThrough": "2099-12-05T05:59:59.999Z"}
        html = (f'<head><meta name="robots" content="{robots}"></head><main><p class="notice">{notice}</p>'
                '<section id="how-to-apply">Apply through the publisher</section></main>'
                f'<script type="application/ld+json">{json.dumps(record)}</script>')
        return BeautifulSoup(html, "html.parser")

    def test_closure_signals_override_stale_application_markup(self):
        now = datetime(2026, 12, 3, tzinfo=timezone.utc)
        self.assertEqual(source.open_job(self.detail(), self.path, now)["title"], "Inventory Clerk")
        for detail in (self.detail(robots="noindex, follow"), self.detail(notice="This listing is closed. Applications are closed.")):
            with self.subTest(markup=str(detail)):
                self.assertIsNone(source.open_job(detail, self.path, now))

    def test_refresh_removes_job_after_directory_removal_or_missing_detail(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        directory = BeautifulSoup(f'<main><a href="{self.path}">Inventory Clerk</a></main>', "html.parser")
        pages = {"/jobs": directory, self.path: self.detail()}
        with patch.object(source, "fetch", side_effect=pages.get), patch.object(source, "REFRESH_SECONDS", 0):
            def listing():
                return client.get("/boards/work-in-belize").get_data(as_text=True)

            self.assertIn(source.ORIGIN + self.path + "#how-to-apply", listing())
            pages["/jobs"] = BeautifulSoup("<main></main>", "html.parser")
            self.assertNotIn(self.path, listing())
            pages["/jobs"] = directory
            self.assertIn(self.path, listing())
            del pages[self.path]
            self.assertNotIn(self.path, listing())
