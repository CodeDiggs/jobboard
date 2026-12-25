import json
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from agreed_client import agreed_client, ready_applicant
from app import create_app
from extensions import db
from models import Job, JobOrigin, JobPlace, SourcePublication
from utils import french_diplomatic_jobs as diplomatic
from utils.import_jobs import publish_snapshot
from utils.usajobs_feed import normalize


class OverseasVacancyTests(unittest.TestCase):
    def test_opm_locates_only_us_territory_states_and_preserves_multiple_workplaces(self):
        row = {"usajobsControlNumber": 42, "positionTitle": "Specialist", "positionOpeningStatus": "Accepting applications",
               "positionOpenDate": "2026-01-01", "positionCloseDate": "2027-01-01",
               "positionLocations": [{"positionLocationCountry": "United States", "positionLocationState": state}
                                     for state in ("Guam", "Puerto Rico", "American Samoa", "Northern Mariana Islands",
                                                   "Virgin Islands", "U.S. Virgin Islands", "Virginia", "Guam")]}
        row["positionLocations"].append({"positionLocationCountry": "British Virgin Islands", "positionLocationState": "Virgin Islands"})
        job = normalize(row, date(2026, 12, 1))
        self.assertEqual((job["country"], job["region"], job["apply_url"]), ("Guam", "", "https://www.usajobs.gov/job/42"))
        self.assertEqual(job["locations"][:5], [("Puerto Rico", ""), ("American Samoa", ""), ("Northern Mariana Islands", ""),
                                                ("Virgin Islands, U.S.", ""), ("USA", "Virginia")])
        self.assertNotEqual(job["locations"][-1][0], "Virgin Islands, U.S.")

    def test_listings_say_who_may_apply_and_restricted_jobs_come_last(self):
        base = {"positionTitle": "Specialist", "positionOpeningStatus": "Accepting applications",
                "positionOpenDate": "2026-01-01", "positionCloseDate": "2027-01-01",
                "positionLocations": [{"positionLocationCountry": "Japan"}]}
        def facts(paths):
            return normalize(dict(base, usajobsControlNumber=7, hiringPaths=[{"hiringPath": p} for p in paths]),
                             date(2026, 12, 1))["support_facts"]
        self.assertEqual(facts(["The public"]), ["us-citizens"])
        self.assertEqual(facts(["Veterans", "The public", "Military spouses"]), ["us-citizens"])
        self.assertEqual(facts(["Internal to an agency", "Military spouses", "Family of overseas employees"]),
                         ["us-federal-groups"])
        self.assertEqual(facts([]), [])
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        rows = [{"id": "1", "country": "Japan", "region": "Tokyo", "title": "Open role"},
                {"id": "2", "country": "Japan", "region": "Tokyo", "title": "Citizens role", "support_facts": ["us-citizens"]},
                {"id": "3", "country": "Japan", "region": "Tokyo", "title": "Federal role", "support_facts": ["us-federal-groups"]},
                {"id": "4", "country": "Japan", "region": "Tokyo", "title": "Newer open role"}]
        with app.app_context():
            publish_snapshot("usajobs", rows, 1)
        listed = agreed_client(app).get("/api/jobs?country=Japan&page=1").json["jobs"]
        self.assertEqual([job["title"] for job in listed][:2], ["Newer open role", "Open role"])
        self.assertEqual({job["title"]: job.get("support_facts") for job in listed[2:]},
                         {"Citizens role": ["us-citizens"], "Federal role": ["us-federal-groups"]})

    def test_old_edition_moves_only_federal_workplaces_and_survives_restart(self):
        path = Path(self.enterContext(TemporaryDirectory())) / "legacy.db"
        settings = {"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(path)}
        app = create_app(settings)
        with app.app_context():
            old = Job(title="Engineer", country="USA", region="Guam", apply_url="https://www.usajobs.gov/job/99")
            old.places = [JobPlace(country="USA", region="Arizona"), JobPlace(country="USA", region="Puerto Rico"),
                          JobPlace(country="Puerto Rico", region=""), JobPlace(country="USA", region="Guam")]
            old.origin = JobOrigin(source="usajobs", external_id="99")
            secondary = Job(title="Nurse", country="USA", region="Virginia")
            secondary.origin = JobOrigin(source="usajobs", external_id="100")
            secondary.places = [JobPlace(country="USA", region="American Samoa")]
            untouched = Job(title="Local entry", country="USA", region="Guam")
            db.session.add_all([old, secondary, untouched, SourcePublication(source="usajobs", digest=None)])
            db.session.commit()
            old_id, secondary_id, local_id = old.id, secondary.id, untouched.id
        for _ in range(2):
            client = agreed_client(create_app(settings))
            def jobs(code):
                return client.get(f"/api/jobs?country={code}&page=1").json["jobs"]
            for code in ("GU", "PR"):
                self.assertEqual([job["id"] for job in jobs(code)], [old_id])
            self.assertEqual([j["id"] for j in jobs("AS")], [secondary_id])
            self.assertEqual({j["id"] for j in jobs("US")}, {old_id, secondary_id, local_id})
            with ready_applicant():
                detail = client.get(f"/api/jobs/{old_id}").json
            self.assertEqual(detail["apply_url"], "https://www.usajobs.gov/job/99")
            self.assertEqual(len(detail["locations"]), 3)
            self.assertEqual(client.get(f"/api/jobs/{local_id}").json["region"], "Guam")

    def test_diplomatic_record_requires_a_matching_open_original(self):
        ref = "MAE_696574e0-139b-4d6d-9f36-07ef81c5f96f"
        title = "Attaché de coopération"
        place = "Ambassade de France en Albanie"
        now = datetime(2026, 12, 1, 18, tzinfo=timezone.utc)
        def response(country="Albanie", date_text="03/12/2026", identifier=ref, heading=title, apply=True):
            data = {"@type": "JobPosting", "title": heading, "hiringOrganization": diplomatic.MINISTRY,
                    "jobLocation": {"address": {"addressCountry": country}}}
            link = f'<a href="https://emplois.diplomatie.gouv.fr/nos-offres/{ref[4:]}">Postuler</a>' if apply else ''
            html = f'<main><p class="number">Référence : {identifier}</p><script type="application/ld+json">{json.dumps(data)}</script>{link}<p>Date limite de candidature : {date_text}</p></main>'
            result = MagicMock(status_code=200, content=html.encode(), is_redirect=False)
            result.__enter__.return_value = result
            return result
        client = MagicMock()
        def check(result, when=now, station=place):
            client.get.return_value = result
            return diplomatic.confirmed_notice(client, ref, title, station, when)
        job = check(response())
        self.assertEqual(job["country"], "Albania")
        self.assertEqual(job["apply_url"], f"{diplomatic.PORTAL}/offre-emploi/{ref}/")
        self.assertIsNone(check(response(), datetime.fromtimestamp(job["expires_at"], timezone.utc)))
        for withdrawn in (response(date_text="01/12/2026"), response(country="France"), response(country="Europe"),
                          response(apply=False), response(heading="Changed role")):
            self.assertIsNone(check(withdrawn))
        earlier = check(response(country="Indonésie"))
        self.assertLess(earlier["expires_at"], job["expires_at"])
        self.assertIsNone(check(response(country="Chine"), station="Consulat à Hong Kong"))
        with self.assertRaisesRegex(ValueError, "reference"):
            check(response(identifier="other"))
        redirect = response()
        redirect.status_code, redirect.is_redirect = 302, True
        redirect.headers = {"Location": "/offre-depubliee/"}
        self.assertIsNone(check(redirect))
        redirect.headers = {"Location": "/maintenance/"}
        with self.assertRaises(ValueError):
            check(redirect)

    def test_diplomatic_refresh_rechecks_open_older_records_and_keeps_edition_date(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.enterContext(app.app_context())
        original = {"id": "old", "title": "Officer", "country": "Albania", "region": ""}
        publish_snapshot(diplomatic.SOURCE, [original], 1)
        edition = date(2026, 11, 22)
        self.enterContext(patch.object(diplomatic, "french_resource", return_value=("snapshot", 42, edition)))
        self.enterContext(patch.object(diplomatic, "diplomatic_candidates", return_value={
            "old": ("Officer", date(2020, 1, 1), "Workplace"), "historical": ("Closed", date(2020, 1, 1), "Other")}))
        notice = self.enterContext(patch.object(diplomatic, "confirmed_notice", return_value=dict(original)))
        self.enterContext(patch.object(diplomatic.time, "sleep"))
        row, = diplomatic.fetch_diplomatic_jobs()
        self.assertEqual(row["source_date"], edition.isoformat())
        self.assertEqual(notice.call_args.args[1], "old")
        notice.assert_called_once()
