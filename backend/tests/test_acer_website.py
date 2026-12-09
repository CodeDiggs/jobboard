from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import MagicMock, patch

from bs4 import BeautifulSoup

from agreed_client import agreed_client
from app import create_app
from routes import acer_website as source


class AcerWebsiteTests(unittest.TestCase):
    ID = "ACER-2099-12"
    NOTICE = "https://www.acer.europa.eu/notices/example.pdf"
    BLOCK = """<main><div class="paragraph--type--two-columns-block">
    <div class="field--name-ftb-html-text"><h2>Example Officer</h2></div>
    Reference: ACER/2099/12. Deadline: 8 January 2099, 14:00 Ljubljana time
    <a href="https://www.acer.europa.eu/notices/example.pdf">Selection notice</a>
    <a href="https://careers.acer.europa.eu/en/sites/CX_1/job/ACER-2099-12">Apply here</a>
    </div></main>"""

    def notices(self, markup=None, posted=None):
        return list(source.notices(BeautifulSoup(markup or self.BLOCK, "html.parser"),
                                   {self.ID} if posted is None else posted))

    def test_published_post_matching_and_early_removal(self):
        job, = self.notices()
        self.assertEqual(job["notice"], self.NOTICE)
        self.assertEqual(job["deadline"].hour, 14)
        self.assertEqual(self.notices(posted=set()), [])
        for old, new in (("Deadline:", "Withdrawn. Deadline:"),
                         ("CX_1/job/ACER-2099-12", "CX_1/job/ACER-2099-13"),
                         ("www.acer.europa.eu", "example.org"),
                         ("Reference: ACER/2099", "Reference: ACER/SNE/2099")):
            with self.subTest(change=new):
                self.assertEqual(self.notices(self.BLOCK.replace(old, new)), [])

    def test_workplace_staff_and_earliest_deadline(self):
        job, = self.notices()
        row = {"Id": self.ID, "RequisitionType": "Staff", "PrimaryLocationCountry": "SI",
               "PrimaryLocation": "Ljubljana, Slovenia", "ExternalPostedEndDate": "2099-01-07T10:00:00Z"}
        response = MagicMock()
        with patch.object(source, "get", return_value=response):
            response.__enter__.return_value.json.return_value = {"items": [row]}
            self.assertEqual(source.confirmed(job)["deadline"].isoformat(), "2099-01-07T10:00:00+00:00")
            for field, value in (("PrimaryLocationCountry", "BE"), ("RequisitionType", "Pool"),
                                 ("ExternalPostedEndDate", None), ("Id", "another")):
                with self.subTest(field=field):
                    response.__enter__.return_value.json.return_value = {"items": [{**row, field: value}]}
                    self.assertIsNone(source.confirmed(job))

    def test_current_search_pages_respect_country_and_withdrawals(self):
        def result(offset, rows, total):
            response = MagicMock()
            response.__enter__.return_value.json.return_value = {"items": [{
                "SiteNumber": "CX_1", "Offset": offset, "TotalJobsCount": total, "requisitionList": rows,
            }]}
            return response

        local = {"Id": self.ID, "PrimaryLocationCountry": "SI", "PrimaryLocation": "Ljubljana, Slovenia"}
        foreign = {**local, "Id": "other", "PrimaryLocationCountry": "BE"}
        with patch.object(source, "get", side_effect=[result(0, [foreign], 2), result(1, [local], 2)]):
            self.assertEqual(source.posted_in_ljubljana(), {self.ID})
        with patch.object(source, "get", return_value=result(0, [], 0)):
            self.assertEqual(source.posted_in_ljubljana(), set())
        with patch.object(source, "get", return_value=result(0, [], 2)), self.assertRaises(ValueError):
            source.posted_in_ljubljana()

    def test_guest_collection_credit_language_expiry_and_upstream_failure(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        job = {**self.notices()[0], "location": "Ljubljana, Slovenia"}
        def get():
            return BeautifulSoup(client.get("/boards/acer?lang=vi&theme=dark").data, "html.parser")
        with patch.object(source, "collect", return_value=[job]) as refresh:
            page = get()
            self.assertEqual(page.html["lang"], "vi")
            card = page.article
            self.assertEqual(card.h2["translate"], "no")
            self.assertEqual(card.h2.a["href"], self.NOTICE)
            self.assertIn(source.CAREERS + self.ID, [a["href"] for a in card.select("a")])
            self.assertEqual(card.small.a["href"], source.INDEX)
            self.assertRegex(card.time["datetime"], r"^20\d\d-\d\d$")
            self.assertIn("Hạn nộp hồ sơ", card.get_text(" ", strip=True))
            job["deadline"] = datetime.now(timezone.utc) - timedelta(seconds=1)
            self.assertIsNone(get().article)
            refresh.assert_called_once()
            app.extensions.pop("acer_vacancies")
            refresh.side_effect = ValueError("upstream unavailable")
            self.assertIsNone(get().article)
        public = client.get("/api/jobs?country=SI")
        self.assertEqual(public.status_code, 200)
        self.assertNotIn(self.ID.encode(), public.data)
