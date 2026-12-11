import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import click
from bs4 import BeautifulSoup

from app import create_app
from tests.agreed_client import agreed_client
from utils import enest_vacancies as enest
from utils.import_jobs import refresh_source
from utils.mission_editions import DAY

SOURCE = "enestam"
SITE = enest.CATALOG[SOURCE]["site"]
CUTOFF = int(datetime(2099, 1, 4, 20, tzinfo=timezone.utc).timestamp())


def table(number="123456", station="ARMENIA, Yerevan"):
    fields = {"ENTITY": f"<p>ENEST.C.4.DEL.Armenia.002 – Team Cooperation</p><p>{station}</p>",
              "TITLE": "Policy Officer", "CONTACT": "Applications (CV and motivation letter) to "
              "<span class='spamspan'><span class='u'>delegation-armenia-jobs</span> "
              "<span class='d'>eeas [dot] europa [dot] eu</span></span>",
              "VACANCY NOTICE / JOB DESCRIPTION": f"<a href='/document/download/test_en'>{number}</a>",
              "DEADLINE": "5 January 2099"}
    rows = "".join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in fields.items())
    return f"<div><table>{rows}</table></div>"


def page(delegations):
    return BeautifulSoup(f'<link rel="canonical" href="{SITE}"><main><h3>{enest.DELEGATIONS}</h3>'
                         f'{delegations}<h3>{enest.HEADQUARTERS}</h3>{table("555555")}</main>'
                         f'<footer><a href="{enest.CATALOG[SOURCE]["terms"]}">Legal notice</a></footer>',
                         "html.parser")


class EnestVacancyTests(unittest.TestCase):
    def test_workplace_application_rights_and_local_cutoff(self):
        def jobs(section, now=CUTOFF - 1):
            with patch.object(enest, "page", return_value=page(section)), patch.object(enest.time, "time", return_value=now):
                return list(enest.fetch_enest(SOURCE))

        post, = jobs(table())
        self.assertEqual((post["id"], post["country"], post["region"], post["expires_at"]),
                         ("123456", "Armenia", "Yerevan", CUTOFF))
        self.assertEqual(post["apply_url"], SITE + "#:~:text=123456")
        self.assertFalse(any("delegation-armenia-jobs" in str(value) for value in post.values()))
        for change in [("ARMENIA, Yerevan", "BELGIUM, Brussels"), ("DEL.Armenia", "DEL.Albania"),
                       ("eeas [dot] europa [dot] eu", "example.org"), ("motivation letter", "queries"),
                       ("Policy Officer", "Policy Officer (withdrawn)"), ("Policy Officer", "All rights reserved"),
                       ("/document/download/test_en", "https://example.org/document/download/test_en")]:
            with self.subTest(change=change):
                self.assertEqual(jobs(table().replace(*change)), [])
        self.assertEqual(jobs(table(), CUTOFF), [])
        with self.assertRaises(ValueError):
            jobs(table() + table())

    def test_release_withdrawal_and_failed_refresh(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)

        def refresh(section):
            with app.app_context(), patch.object(enest, "page", return_value=page(section)):
                refresh_source(SOURCE)

        def items():
            return client.get("/api/jobs?country=AM&page=1").json["jobs"]

        armenia = next(c for c in client.get("/api/countries?view=directory").json if c["code"] == "AM")
        self.assertTrue(armenia["has_domestic_source"])
        self.assertEqual(armenia["count"], 0)
        refresh(table())
        item, = items()
        detail = f'/api/jobs/{item["id"]}'
        refresh(table().replace("Policy Officer", "Senior Policy Officer"))
        self.assertEqual(client.get(detail).json["title"], "Senior Policy Officer")
        with self.assertRaises(click.ClickException):
            refresh("<p>Temporarily unavailable</p>")
        self.assertEqual(len(items()), 1)
        with patch("time.time", return_value=enest.time.time() + DAY + 1):
            self.assertEqual(items(), [])
            self.assertEqual(client.get(detail).status_code, 404)
        refresh(f"<p>{enest.EMPTY}</p>")
        self.assertEqual(items(), [])
        self.assertEqual(client.get(detail).status_code, 404)
