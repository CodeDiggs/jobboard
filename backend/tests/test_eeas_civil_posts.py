import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import click
from bs4 import BeautifulSoup

from app import create_app
from extensions import db
from models import JobDeadline
from tests.agreed_client import agreed_client, ready_applicant
from utils import eeas_civil_posts as feed
from utils.feed_common import PublisherHTTPError
from utils.import_jobs import refresh_source
from utils.mission_editions import DAY

PATH = "/eeas/euam-rca-example_en"
URL = feed.eeas.HOST + PATH
TITLE = "EUAM RCA - Call for Contributions"
DEADLINE = datetime(2099, 12, 23, 17, tzinfo=ZoneInfo("Europe/Brussels"))
ROSTER = """EUAM RCA 2-2099 Call for Contributions
Post Ref.: Post Title: Location: Availability: Open to Contracted Applications2 Third States3
CA 15 Finance Officer Bangui ASAP YES -
CA 16 Finance Officer Brussels ASAP YES -
CA 17 Procurement Officer Bangui ASAP - -
CA 33 Nurse Bangui 08 Feb 2100 YES -
CA 38 Example outside coverage Bangui ASAP YES -
When YES this post is open to candidates holding the citizenship of an EU Member State applying under Contracted Employment Regime.
Deadline for Applications | Wednesday, 23 December 2099, 17:00 CET
https://goalkeeper.eeas.europa.eu/registrar/web
"""
HEADER = "<h1>Vacancies</h1><div class='view-filterpage-vacancies'>"
CATEGORY = "<div class='field--name-field-category'><span class='field__item'>CSDP Mission post</span></div>"
ACTIVE = "<span class='vacancy new_opportunity'>New opportunity</span>"
INDEX = HEADER + f"<div class='node--type-vacancy'><h3 class='card-title'><a href='{PATH}'>{TITLE}</a></h3>{ACTIVE}{CATEGORY}</div></div>"
NOTICE = f"""<body class='page-node-17'><link rel='canonical' href='{URL}'>
<article class='node--type-vacancy node--view-mode-full'><h1>{TITLE}</h1>{ACTIVE}{CATEGORY}
<div class='field--name-field-text'><p>Deadline for applications: 23 December 2099 at 17:00 (Brussels time)</p>
<a href='{feed.GOALKEEPER}/DPA/357/details.do'>{feed.GOALKEEPER}/DPA/357/details.do</a>
<a href='/sites/default/files/annex.pdf'>Annex 1 - Requirements and job descriptions</a></div></article></body>"""


class CivilMissionPosts(unittest.TestCase):
    def test_reviewed_occupations_workplace_contract_column_and_deadlines(self):
        rows = list(feed.contracted_posts(ROSTER, "EUAM RCA", DEADLINE))
        self.assertEqual([(r[0], r[1], r[-1]) for r in rows],
                         [("CA 15", "Finance Officer", "ASAP"), ("CA 33", "Nurse", "08 Feb 2100")])
        with self.assertRaises(ValueError):
            list(feed.contracted_posts(ROSTER.replace("17:00 CET", "16:00 CET"), "EUAM RCA", DEADLINE))
        changed = list(feed.contracted_posts(ROSTER + "\nca 15 has been withdrawn", "EUAM RCA", DEADLINE))
        self.assertEqual([r[0] for r in changed], ["CA 33"])
        self.assertEqual(list(feed.contracted_posts("All rights reserved\n" + ROSTER, "EUAM RCA", DEADLINE)), [])

    def test_bamako_uses_each_post_references_own_contract_column(self):
        roster = ROSTER.replace("EUAM RCA", "EUCAP Sahel Mali")
        start = roster.index("CA 15")
        end = roster.index("When YES")
        roster = roster[:start] + """MA 008 Human Resources Officer Bamako ASAP YES -
MA 078 Procurement Officer Bamako 7 Jan 2100 - -
MA 079 Procurement Officer Bamako ASAP YES -
MA 081 Finance Officer Bangui ASAP YES -
""" + roster[end:]
        roles = list(feed.contracted_posts(roster, "EUCAP Sahel Mali", DEADLINE))
        self.assertEqual([(r[0], r[1], r[2], r[3]) for r in roles], [
            ("MA 008", "Human Resources Officer", "Mali", "Bamako"),
            ("MA 079", "Procurement Officer", "Mali", "Bamako"),
        ])

    def test_public_job_lifecycle_from_complete_and_interrupted_checks(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        def refresh(index=INDEX, notice=NOTICE, roster=ROSTER):
            def page(url):
                content = index if url == feed.CATALOG[feed.SOURCE]["site"] else notice
                if isinstance(content, Exception):
                    raise content
                return BeautifulSoup(content, "html.parser")
            with app.app_context(), patch.object(feed.eeas, "page", side_effect=page), \
                    patch.object(feed.eeas, "paced_read", return_value=roster):
                refresh_source(feed.SOURCE)

        def items():
            return {j["title"]: j for j in client.get("/api/jobs?country=CF&page=1").json["jobs"]}

        refresh()
        first = items()
        self.assertEqual(set(first), {"Finance Officer", "Nurse"})
        finance = f"/api/jobs/{first['Finance Officer']['id']}"
        nurse = f"/api/jobs/{first['Nurse']['id']}"
        self.assertIn("EU citizens", client.get(finance).json["description"])
        self.assertEqual(client.get(finance).json["support_facts"], ["eu-citizens"])
        self.assertEqual(client.get(finance).json["apply_gate"], "account_resume")
        with ready_applicant():
            self.assertEqual(client.get(finance).json["apply_url"], URL)
        refresh(roster=ROSTER.replace("CA 15 Finance Officer Bangui ASAP YES -", "CA 15 Finance Officer Bangui ASAP - -"))
        self.assertEqual(client.get(finance).status_code, 404)
        self.assertEqual(client.get(nurse).status_code, 200)
        with self.assertRaises(click.ClickException):
            refresh(notice=PublisherHTTPError("www.eeas.europa.eu", 503))
        self.assertEqual(set(items()), {"Nurse"})
        with patch("time.time", return_value=feed.time.time() + DAY + 1):
            self.assertEqual(items(), {})
        for kwargs in [{"index": HEADER + "<div class='view-empty'></div></div>"},
                       {"notice": NOTICE.replace("new_opportunity", "closed")},
                       {"notice": PublisherHTTPError("www.eeas.europa.eu", 410)},
                       {"notice": NOTICE.replace("Deadline for applications:", "Applications are closed. Deadline for applications:")},
                       {"notice": NOTICE.replace("href='" + feed.GOALKEEPER, "href='https://example.org")},
                       {"notice": NOTICE.replace("/sites/default/files/annex.pdf", "https://example.org/annex.pdf")}]:
            with self.subTest(kwargs=kwargs):
                refresh(**kwargs)
                self.assertEqual(items(), {})
                refresh()
                self.assertEqual(items()["Finance Officer"]["id"], first["Finance Officer"]["id"])
        with app.app_context():
            self.assertEqual({d.expires_at for d in db.session.scalars(db.select(JobDeadline))}, {int(DEADLINE.timestamp())})
            cutoff = int(feed.time.time()) + 300
            db.session.execute(db.update(JobDeadline).values(expires_at=cutoff))
            db.session.commit()
        with patch("time.time", return_value=cutoff):
            self.assertEqual(items(), {})
            self.assertEqual(client.get(nurse).status_code, 404)
