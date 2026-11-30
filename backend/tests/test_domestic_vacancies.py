import json
import unittest
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import click
from bs4 import BeautifulSoup

from app import create_app
from utils.edmonton import fetch_edmonton
from utils.helsinki import _workplace, fetch_helsinki
from utils.icmr import ZONE, _notice
from utils.import_jobs import publish_snapshot, refresh_source


def response(*, data=None, body="", headers=None):
    r = MagicMock(status_code=200, content=body.encode(), headers=headers or {})
    r.__enter__.return_value = r
    r.json.return_value = data
    return r


class DomesticVacancyTests(unittest.TestCase):
    def test_edmonton_checks_count_original_id_and_edition_freshness(self):
        now = datetime.now(timezone.utc).replace(microsecond=0)
        header = "Job Title,Job Number,Posted Date,Closing Date,URL\n"
        row = "Mechanic,123,2025-01-01,,https://recruitment.edmonton.ca/job/CITYA000C123EXTERNALENUS/Mechanic\n"
        count = response(data=[{"total": "1"}], headers={"Last-Modified": format_datetime(now)})
        with patch("utils.edmonton.fetch_response") as get, patch("utils.edmonton.time.sleep"):
            get.side_effect = [count, response(body=header + row)]
            job, = fetch_edmonton()
            self.assertEqual((job["country"], job["region"], job["expires_at"]), ("Canada", "Alberta", int(now.timestamp()) + 48 * 3600))
            self.assertTrue(job["apply_url"].endswith("&job=123"))
            for bad in [header, header + row.replace("C123EXTERNAL", "C999EXTERNAL")]:
                get.side_effect = [count, response(body=bad)]
                with self.assertRaises(ValueError):
                    list(fetch_edmonton())
            count.headers["Last-Modified"] = "Mon, 20 Jan 2025 16:00:00 GMT"
            get.side_effect = [count, response(body=header + row)]
            self.assertEqual(list(fetch_edmonton()), [])

    def test_helsinki_pages_translations_start_and_expiry(self):
        def hit(num, ref, lang="fi", start=100, end=300):
            path = "/sv/lediga-jobb/lediga-jobb/" if lang == "sv" else "/fi/avoimet-tyopaikat/avoimet-tyopaikat/"
            return {"_id": f"{num}:{lang}", "sort": [num, lang], "_source": {
                "_language": [lang], "url": [path + ref], "field_recruitment_id": [ref], "title": ["Role " + lang],
                "field_publication_starts": [start], "unpublish_on": [end], "field_postal_code": ["00580"]}}

        def page(items):
            return response(data={"timed_out": False, "_shards": {"failed": 0, "total": 1, "successful": 1},
                                  "hits": {"total": {"relation": "eq", "value": 5}, "hits": items}})

        first = page([hit(1, "a", "sv"), hit(2, "b", "sv")])
        last = page([hit(3, "a"), hit(4, "c", end=200), hit(5, "d", start=201)])
        with patch("utils.helsinki.time.time", return_value=200), patch("utils.helsinki.requests.post") as post:
            post.side_effect = [first, last]
            self.assertEqual([(j["id"], j["title"], j["region"]) for j in fetch_helsinki()],
                             [("a", "Role fi", "Helsinki"), ("b", "Role sv", "Helsinki")])
            self.assertEqual(post.call_args.kwargs["json"]["search_after"], [2, "sv"])
            post.side_effect = [first, first]
            with self.assertRaises(ValueError):
                list(fetch_helsinki())

    def test_helsinki_ambiguous_postcodes_need_publisher_confirmation(self):
        url = "https://www.hel.fi/fi/avoimet-tyopaikat/avoimet-tyopaikat/ref-26"
        with patch("utils.helsinki.requests.get") as get:
            for country, expected in [("Finland", ""), ("Sweden", None)]:
                job = {"@type": "JobPosting", "identifier": {"value": "REF-26"},
                       "jobLocation": {"address": {"addressCountry": country}}}
                get.return_value = response(body=f'<script type="application/ld+json">{json.dumps(job)}</script>')
                self.assertEqual(_workplace(url, "ref-26", {"field_postal_code": ["not provided"]}), expected)

    def test_icmr_official_notice_uses_original_ad_and_local_clock(self):
        original = "https://www.icmr.gov.in/icmrobject/uploads/Recruitment/1.pdf"
        def cells(title, institute="ICMR-Hqrs New Delhi"):
            return BeautifulSoup(f"""<tr><td>1</td><td>{title}</td><td>{institute}</td><td>Open</td>
                <td>Permanent Posts</td><td>Dec. 8, 2026</td><td>
                <a href="https://other.example/file.pdf">Advertisement (English)</a>
                <a href="{original}">Advertisement (English)</a></td></tr>""", "html.parser").select("td")
        closes = datetime(2026, 12, 8, 17, 30, tzinfo=ZONE)
        title = "Position of Scientist at ICMR-NIRBI, Kolkata. Last Date (Extended): December 8 till 5:30 PM."
        job = _notice(cells(title), closes.timestamp() - 1)
        self.assertEqual((job["region"], job["apply_url"], job["expires_at"]), ("Kolkata", original, closes.timestamp()))
        self.assertIsNone(_notice(cells(title), closes.timestamp()))
        self.assertIsNone(_notice(cells(title, "Other"), 0))
        self.assertIsNone(_notice(cells("Shortlisted candidates for interview, Kolkata"), 0))
        self.assertIsNone(_notice(cells("Scientist at Kolkata"), datetime(2026, 12, 8, 0, 0, tzinfo=ZONE).timestamp()))

    def test_confirmed_empty_withdraws_jobs_and_failed_fetch_preserves_them(self):
        with TemporaryDirectory() as tmp:
            app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(Path(tmp) / "jobs.db")})
            api = app.test_client()
            with app.app_context():
                publish_snapshot("edmonton", [{"id": "123", "country": "Canada", "region": "Alberta", "title": "Mechanic"}], 1)
                with patch("utils.import_jobs.source_rows", side_effect=ValueError("Unexpected export")):
                    with self.assertRaises(click.ClickException):
                        refresh_source("edmonton")
            self.assertEqual(api.get("/api/jobs?country=CA&page=1").json["total"], 1)
            with app.app_context(), patch("utils.import_jobs.source_rows", return_value=[]):
                refresh_source("edmonton")
            self.assertEqual(api.get("/api/jobs?country=CA&page=1").json["total"], 0)
