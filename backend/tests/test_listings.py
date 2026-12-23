import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from requests import HTTPError, Response
from sqlalchemy.exc import IntegrityError

from agreed_client import agreed_client, signup
from app import create_app
from extensions import db
from models import Job
from utils.import_jobs import publish_snapshot
from utils.source_policy import BASE_FIELDS, OPTIONAL_FIELDS
from utils.scrape_gaijinpot import START, fetch_gaijinpot_jobs, parse_page

SNAPSHOT = (Path(__file__).resolve().parents[1] / "gaijinpot_dump.html").read_text(encoding="utf-8")
EMPTY = "<main><h2>No jobs found.</h2></main>"


def response(body):
    result = Response()
    result.status_code = 200
    result.encoding = "utf-8"
    result._content = body.encode()
    return result


class GrantedGaijinPotTests(unittest.TestCase):
    def setUp(self):
        super().setUp()
        grant = {"gaijinpot": {"reference": "fixture only", "method": "html", "markets": ["JP"], "fields": sorted(BASE_FIELDS | OPTIONAL_FIELDS), "scopes": [
            "automated_collection", "local_storage", "commercial_public_display", "public_api_distribution"]}}
        self.enterContext(patch("utils.scrape_gaijinpot.time.sleep"))
        path = Path(self.enterContext(TemporaryDirectory())) / "grants.json"
        path.write_text(json.dumps(grant))
        self.enterContext(patch.dict(os.environ, {"JOBBOARD_SOURCE_GRANTS": str(path)}))


class ParserTests(GrantedGaijinPotTests):
    def test_saved_page_ids_pay_and_pagination(self):
        rows, next_url = parse_page(SNAPSHOT)
        self.assertEqual(next_url, START + "?page=2")
        self.assertEqual(len(rows), 81)
        self.assertEqual(len({row["id"] for row in rows}), 80)
        by_id = {row["id"]: row for row in rows}
        self.assertEqual(by_id["157277"]["salary_text"], "¥220,000 ~ ¥250,000 / Month")
        self.assertIsNone(by_id["157277"]["salary"])
        self.assertIsNone(by_id["157277"]["visa_type"])
        self.assertTrue(any(row["salary"] == 250000 for row in rows))

    def test_crawl_follows_next_and_keeps_source_ids(self):
        last = SNAPSHOT.replace('href="/en/job/157277"', 'href="/en/job/999999"')
        last = last.replace("pagination_next", "finished").replace("1 - 80 of 232", "81 - 160 of 160")
        with patch("requests.Session.get", side_effect=[response("User-agent: *\nAllow: /"), response(SNAPSHOT), response(last)]) as get:
            rows = fetch_gaijinpot_jobs()
        self.assertEqual(len(rows), 81)
        self.assertIn("999999", {row["id"] for row in rows})
        self.assertEqual(get.call_args_list[2].args[0], START + "?page=2")

    def test_suspicious_or_incomplete_results_fail(self):
        with self.assertRaises(ValueError):
            parse_page("<html>Service temporarily unavailable</html>")
        with self.assertRaises(ValueError):
            parse_page(SNAPSHOT.replace("pagination_next", "missing"))
        with patch("requests.Session.get", side_effect=[response("User-agent: *\nAllow: /"), response(SNAPSHOT), response(SNAPSHOT)]):
            with self.assertRaisesRegex(ValueError, "repeated"):
                fetch_gaijinpot_jobs()
        self.assertEqual(parse_page(EMPTY), ([], None))


class BoardTests(GrantedGaijinPotTests):
    def setUp(self):
        super().setUp()
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = agreed_client(self.app)
        self.rows, _ = parse_page(SNAPSHOT)

    def publish(self, rows, when=1, source="gaijinpot"):
        with self.app.app_context():
            return publish_snapshot(source, rows, when)

    def test_reads_do_not_seed_or_contact_providers(self):
        with self.app.app_context():
            demo = Job(title="Software Engineer", country="Japan", region="Tokyo", apply_url="https://example.com/apply")
            real = Job(title="Teacher", country="Japan", region="Tokyo", apply_url=None)
            db.session.add_all([demo, real])
            db.session.commit()
            demo_id = demo.id
        with patch("requests.Session.request", side_effect=AssertionError("Unexpected network access")):
            for uri in ["/api/jobs?country=Germany", "/api/japanjobs/jobs", "/api/indeed/jobs", "/api/gaijinpot/jobs"]:
                self.assertEqual(self.client.get(uri).json, [])
            self.assertEqual(self.client.get("/api/jobs/" + str(demo_id)).status_code, 404)
            self.assertEqual(self.client.get("/api/aggregate/all").json[0]["title"], "Teacher")
            self.assertEqual(len(self.client.get("/api/jobs").json), 1)

    def test_prefectures_countries_and_source_filters_agree(self):
        self.publish(self.rows)
        by_code = self.client.get("/api/jobs?country=Japan&region=JP-13").json
        by_name = self.client.get("/api/gaijinpot/jobs?region=Tokyo").json
        self.assertEqual(by_code, by_name)
        self.assertEqual(len(by_code), 39)
        self.assertTrue(all("tokyo" in job["region"].lower() for job in by_code))
        self.assertEqual(self.client.get("/api/gaijinpot/jobs?country=Germany").json, [])
        self.assertEqual(self.client.get("/api/countries?counts=1").json[0], {"name": "Japan", "count": 80})
        groups = self.client.get("/api/regions?country=Japan&grouped=1").json
        self.assertEqual(sum(len(group["regions"]) for group in groups), 47)

    def test_repeated_partial_and_stale_refreshes(self):
        self.publish(self.rows[:2])
        original = self.client.get("/api/gaijinpot/jobs").json
        ids = {row["apply_url"]: row["id"] for row in original}
        keep = dict(self.rows[1], title="Updated title")
        self.assertTrue(self.publish([keep], 2))
        result = self.client.get("/api/jobs").json
        self.assertEqual([(row["id"], row["title"]) for row in result], [(ids[keep["apply_url"]], "Updated title")])
        retired = ids[self.rows[0]["apply_url"]]
        self.assertEqual(self.client.get(f"/api/jobs/{retired}").status_code, 404)
        self.assertFalse(self.publish(self.rows[:1], 1))
        with self.assertRaises(IntegrityError):
            self.publish([dict(keep, title=None)], 3)
        self.assertEqual(self.client.get("/api/jobs").json, result)
        self.publish(self.rows[:2], 4)
        self.assertEqual(self.client.get(f"/api/jobs/{retired}").json["id"], retired)
        self.publish([], 5)
        self.assertEqual(self.client.get("/api/jobs").json, [])

    def test_cli_failure_keeps_last_publication(self):
        self.publish(self.rows[:2])
        previous = self.client.get("/api/jobs").json
        with patch("utils.import_jobs.fetch_gaijinpot_jobs", side_effect=HTTPError("upstream unavailable")):
            result = self.app.test_cli_runner().invoke(args=["refresh-jobs", "gaijinpot"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertEqual(self.client.get("/api/jobs").json, previous)

    def test_account_session_and_profile(self):
        form = signup(self.client, email="tester@example.invalid", password="local-test-password", role="seeker")
        result = self.client.post("/api/register", json=form)
        self.assertEqual(result.status_code, 201)
        token = result.json["access_token"]
        profile = self.client.get("/api/profile", headers={"Authorization": "Bearer " + token})
        self.assertEqual(profile.json["user"], result.json["user"])
        self.assertEqual(self.client.post("/api/login", json=form).json["user"], profile.json["user"])
        self.assertEqual(self.client.post("/api/login", json={**form, "password": "incorrect"}).status_code, 401)
        self.assertEqual(self.client.post("/api/register", json={**form, "role": "admin"}).status_code, 400)
