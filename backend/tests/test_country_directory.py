import csv
from io import StringIO
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import pycountry

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import Job, JobDeadline, JobOrigin, JobPlace, JobSupportFact
from utils.countries import COUNTRIES, find_country
from utils.source_policy import CATALOG


class CountryDirectoryTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = agreed_client(self.app)

    def test_all_locations_exist_on_a_fresh_install_without_provider_requests(self):
        codes = {c.alpha_2 for c in pycountry.countries} | {"XK"}
        with patch("requests.Session.request", side_effect=AssertionError("Unexpected provider request")):
            directory = self.client.get("/api/countries?view=directory").json
            self.assertEqual(len(directory), len(codes))
            self.assertEqual({c["code"] for c in directory}, codes)
            self.assertTrue(all(c["count"] == 0 for c in directory))
            self.assertEqual({c["name"] for c in directory}, set(self.client.get("/api/countries").json))
            self.assertEqual(codes, {c["code"] for c in self.client.get("/api/countries?counts=1&iso=1").json})
            profile = {c["code"]: c for c in directory}
            self.assertTrue(profile["JP"]["has_domestic_source"])
            self.assertTrue(profile["VN"]["has_domestic_source"])
            self.assertTrue(profile["JE"]["has_domestic_source"])
            self.assertFalse(any(board["name"] == "Publicjobs Ireland" for board in profile["IE"]["boards"]))
            self.assertIn({"name": "TopCV", "url": "https://www.topcv.vn/"}, profile["VN"]["boards"])
            self.assertEqual(self.client.get("/api/jobs?country=XK&page=1").json["jobs"], [])
            self.assertEqual(len(self.client.get("/api/regions?country=JPN").json), 47)
            report = self.app.test_cli_runner().invoke(args=["source-coverage"])
            self.assertEqual(report.exit_code, 0, report.output)
            self.assertEqual({r["code"] for r in csv.DictReader(StringIO(report.output))}, codes)
            for row in directory:
                self.assertTrue(all(find_country(alias).code == row["code"] for alias in row["aliases"]))

    def test_directory_links_do_not_grant_permissions_or_add_vacancies(self):
        directory = {c["code"]: c for c in self.client.get("/api/countries?view=directory").json}
        referrals_only = directory["AZ"]
        self.assertIn({"name": "Boss.az", "url": "https://boss.az/"}, referrals_only["boards"])
        self.assertEqual((referrals_only["count"], referrals_only["has_domestic_source"]), (0, False))
        self.assertEqual(self.client.get("/api/jobs?country=AZ&page=1").json["total"], 0)
        self.assertEqual([b["name"] for b in directory["MX"]["boards"][:3]], ["Indeed", "Computrabajo", "OCC"])
        self.assertEqual(directory["DE"]["boards"][0]["name"], "Bundesagentur für Arbeit Jobsuche")
        country_referrals = (
            ("AL", "albania"), ("BF", "burkina-faso"), ("BI", "burundi"),
            ("BJ", "benin"), ("DZ", "algeria"),
            ("FM", "micronesia"), ("GE", "georgia"), ("GM", "gambia"),
            ("GN", "guinea"), ("HN", "honduras"), ("KZ", "kazakhstan"),
            ("LA", "laos"), ("LK", "sri-lanka"), ("MA", "morocco"),
            ("MG", "madagascar"), ("MM", "myanmar"), ("MR", "mauritania"),
            ("MY", "malaysia"), ("PS", "state-of-palestine"),
            ("RS", "serbia"), ("TJ", "tajikistan"),
        )
        for code, slug in country_referrals:
            with self.subTest(country=code):
                country = directory[code]
                partner = [b for b in country["boards"] if "unvacancies.org" in b["url"]]
                self.assertEqual(len(partner), 1)
                self.assertEqual(partner[0]["url"], f"https://unvacancies.org/jobs/location/{slug}"
                                 "?utm_source=ijobboard&utm_medium=partner_link&utm_campaign=partner_kit")
                self.assertIs(partner[0]["referral_only"], True)
                self.assertEqual((country["count"], country["available_collection"]), (0, None))
                self.assertEqual(country["has_domestic_source"], code in {"GN", "LK", "MY"})
        mongolia = {board["url"] for board in directory["MN"]["boards"]}
        self.assertIn("https://www.zangia.mn/", mongolia)
        self.assertIn("https://humanitairejobs.org/en/country/mongolia/", mongolia)
        self.assertFalse(any("unvacancies.org" in url for url in mongolia))
        self.assertFalse(any("suli.gl" in board["url"] for board in directory["GL"]["boards"]))
        self.assertFalse(any("debswana" in board["url"] for board in directory["BW"]["boards"]))
        guernsey = directory["GG"]
        self.assertIn({"name": "States of Guernsey Careers", "url": "https://www.gov.gg/careers",
                       "referral_only": True}, guernsey["boards"])
        self.assertEqual((guernsey["count"], guernsey["available_collection"]), (0, None))
        mali = directory["ML"]
        self.assertIn({"name": "unvacancies.org · Bamako", "url": "https://unvacancies.org/jobs/location/bamako"}, mali["boards"])
        self.assertIn({"name": "unvacancies.org · Mali", "referral_only": True,
                       "url": "https://unvacancies.org/jobs/location/mali?utm_source=ijobboard&utm_medium=partner_link&utm_campaign=partner_kit"}, mali["boards"])
        self.assertEqual((mali["count"], mali["available_collection"]), (0, None))
        for row in directory.values():
            urls = [board["url"].rstrip("/") for board in row["boards"]]
            self.assertEqual(len(urls), len(set(urls)))
            self.assertFalse(any("jobrank.org" in url for url in urls))

    def test_legacy_and_secondary_workplaces_match_one_country_and_one_posting(self):
        with self.app.app_context():
            job = Job(title="Engineer", country="United States of America", region="New Jersey")
            job.places = [JobPlace(country="Viet Nam", region="Hanoi"), JobPlace(country="vn", region="Hanoi"),
                          JobPlace(country="US", region="California"), JobPlace(country="ÅLAND ISLANDS", region="Mariehamn")]
            db.session.add_all([job, Job(title="Teacher", country="Việt Nam", region="Đà Nẵng"),
                                Job(title="Undisclosed location", country="Location unspecified", region="")])
            db.session.commit()
        counts = {c["code"]: c["count"] for c in self.client.get("/api/countries?view=directory").json}
        self.assertEqual((len(counts), counts["US"], counts["VN"], counts["AX"]), (250, 1, 2, 1))
        self.assertIn("Location unspecified", self.client.get("/api/countries").json)
        for spelling in ("VN", "VNM", "Viet Nam", "Vietnam", "việt nam"):
            data = self.client.get("/api/jobs", query_string={"country": spelling, "page": 1}).json
            self.assertEqual(data["total"], 2)
            self.assertTrue(all(j["country"] == "Vietnam" for j in data["jobs"]))
        regional = self.client.get("/api/aggregate/all?country=VNM&region=Hanoi").json
        self.assertEqual([(job["country"], job["region"]) for job in regional], [("Vietnam", "Hanoi")])
        self.assertEqual(self.client.get("/api/regions?country=AX").json, ["Mariehamn"])
        self.assertEqual(self.client.get("/api/jobs?country=zz&page=1").json["total"], 0)
        self.assertEqual(self.client.get("/api/indeed/jobs").json, [])

    def test_directory_excludes_only_the_local_demo_at_every_workplace(self):
        def vacancy(url="https://example.com/apply", **kwargs):
            return Job(title="Software Engineer", country="Japan", region="Tokyo", apply_url=url,
                       places=[JobPlace(country="JP", region="Osaka"), JobPlace(country="VN", region="Hanoi")],
                       support_facts=[JobSupportFact(kind="sponsored")], **kwargs)

        with self.app.app_context():
            imported = vacancy(origin=JobOrigin(source="platsbanken", external_id="imported", active=True))
            local = vacancy(url=None)
            local.support_facts = []
            db.session.add_all([vacancy(), imported, local, vacancy(url=None, deadline=JobDeadline(expires_at=1)),
                                vacancy(origin=JobOrigin(source="platsbanken", external_id="old", active=False))])
            db.session.commit()
            dbapi = db.engine.dialect.dbapi

        for filters, expected in [("", 2), ("&visa=sponsored", 1)]:
            url = "/api/countries?view=directory" + filters
            result = self.client.get(url).json
            with patch.object(dbapi, "sqlite_version_info", (3, 34, 0)):
                self.assertEqual(self.client.get(url).json, result)
            counts = {row["code"]: row["count"] for row in result}
            for code in ("JP", "VN"):
                self.assertEqual(counts[code], expected)
                self.assertEqual(self.client.get(f"/api/jobs?country={code}&page=1{filters}").json["total"], expected)

    def test_regions_require_one_current_visible_job_at_the_exact_workplace(self):
        def vacancy(name, source="platsbanken", active=True):
            return Job(title=name, country="SE", region=name,
                       origin=JobOrigin(source=source, external_id=name, active=active),
                       places=[JobPlace(country="ÅLAND ISLANDS", region=name + " office")])

        with self.app.app_context():
            expired = vacancy("Expired")
            expired.deadline = JobDeadline(expires_at=1)
            withdrawn = vacancy("Shared", active=False)
            local = Job(title="Local", country="SE", region="Shared",
                        places=[JobPlace(country="ÅLAND ISLANDS", region="Shared office"),
                                JobPlace(country="AX", region="Shared office"),
                                JobPlace(country="FI", region="Other country")])
            # The same region names in a different country cannot qualify a hidden pair.
            elsewhere = Job(title="Elsewhere", country="FI", region="Expired",
                            places=[JobPlace(country="FI", region="Expired office")])
            db.session.add_all([expired, withdrawn, vacancy("Unapproved", "fixture_denied"),
                                vacancy("Stale", "drhfpnc"), elsewhere, local])
            db.session.commit()
            local_id = local.id

        def regions(code):
            return self.client.get("/api/regions", query_string={"country": code}).json

        self.assertEqual(regions("AX"), ["Shared office"])
        self.assertEqual(regions("SE"), ["Shared"])
        with self.app.app_context():
            db.session.get(Job, local_id).deadline = JobDeadline(expires_at=1)
            db.session.commit()
        self.assertEqual(regions("AX"), [])
        self.assertEqual(regions("SE"), [])

    def test_country_report_indexes_source_ids_and_rejects_unknown_country(self):
        runner = self.app.test_cli_runner()
        result = runner.invoke(args=["source-coverage", "--country", "Viet Nam"])
        self.assertEqual(result.exit_code, 0, result.output)
        rows = list(csv.DictReader(StringIO(result.output)))
        self.assertEqual([r["code"] for r in rows], ["VN"])
        self.assertIn("topcv", rows[0]["disabled sources"].split())
        self.assertIn("careerjet", rows[0]["disabled sources"].split())
        self.assertIn("dfatvn", rows[0]["authorized domestic sources"].split())
        self.assertNotEqual(runner.invoke(args=["source-coverage", "--country", "ZZ"]).exit_code, 0)

    def test_every_pending_source_has_one_contact_register_entry_and_valid_markets(self):
        path = Path(__file__).resolve().parents[2] / "docs" / "permission-contacts.md"
        entries = re.findall(r"^\| `([a-z0-9]+)` \|", path.read_text(encoding="utf-8"), re.MULTILINE)
        self.assertCountEqual(entries, [source for source, policy in CATALOG.items() if policy["access"] != "open"])
        for source, policy in CATALOG.items():
            self.assertCountEqual(policy["markets"], set(policy["markets"]), source)
            # Only EEAS discovery may cover every market; each notice must still name its country.
            markets = set(policy["markets"]) - ({"*"} if policy.get("eeas_discovery") else set())
            self.assertTrue(markets.issubset(COUNTRIES), source)
