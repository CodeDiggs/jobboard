import tempfile
import time
import unittest
from pathlib import Path

from app import create_app
from extensions import db
from models import SourceRefresh
from utils.hosted_refresh import scheduled_sources

MINUTE_NS = 60 * 1_000_000_000


class SourceFreshnessTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(directory / "jobboard.db")})
        self.client = self.app.test_client()
        with self.app.app_context():
            self.sources = scheduled_sources(self.app)
            self.database = Path(db.engine.url.database)
            now = time.time_ns()
            db.session.add_all(SourceRefresh(source=s, started_ns=now) for s in self.sources)
            db.session.commit()

    def age(self, source, minutes):
        with self.app.app_context():
            db.session.get(SourceRefresh, source).started_ns = time.time_ns() - minutes * MINUTE_NS
            db.session.commit()

    def test_fresh_feeds_report_ok_without_the_visitor_agreement(self):
        response = self.client.get("/health/sources")
        self.assertEqual(response.status_code, 200)
        body = response.json
        self.assertEqual((body["status"], body["stale"], body["checked"]), ("ok", [], len(self.sources)))
        self.assertIn("eucareers", body["sources"])
        self.assertIn("rcnbq", body["sources"])
        self.assertEqual(body["sources"]["eucareers"]["interval_minutes"], 30)
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_a_feed_that_stops_publishing_is_stale_after_two_missed_refreshes(self):
        # 30-minute feed: two intervals plus an hour of slack is 120 minutes.
        self.age("eucareers", 119)
        self.assertEqual(self.client.get("/health/sources").json["stale"], [])
        self.age("eucareers", 121)
        body = self.client.get("/health/sources").json
        self.assertEqual((body["status"], body["stale"]), ("stale", ["eucareers"]))
        self.assertEqual(body["sources"]["eucareers"]["status"], "stale")
        self.assertGreaterEqual(body["sources"]["eucareers"]["age_minutes"], 121)

    def test_a_feed_with_no_publication_is_reported_as_never(self):
        with self.app.app_context():
            db.session.delete(db.session.get(SourceRefresh, "rcnbq"))
            db.session.commit()
        body = self.client.get("/health/sources").json
        self.assertEqual(body["stale"], ["rcnbq"])
        self.assertEqual(body["sources"]["rcnbq"], {"interval_minutes": 360, "age_minutes": None, "status": "never"})

    def test_a_publisher_retry_instruction_is_delayed_not_stale(self):
        self.age("eucareers", 600)
        cooldown = self.database.with_suffix(".eucareers-retry-at")
        cooldown.write_text(str(int(time.time()) + 900))
        body = self.client.get("/health/sources").json
        self.assertEqual((body["status"], body["sources"]["eucareers"]["status"]), ("ok", "delayed"))
        cooldown.write_text(str(int(time.time()) - 1))
        self.assertEqual(self.client.get("/health/sources").json["stale"], ["eucareers"])

    def test_paused_and_unreviewed_sources_are_not_checked(self):
        body = self.client.get("/health/sources").json
        from utils.source_policy import CATALOG
        for key in body["sources"]:
            entry = CATALOG[key]
            self.assertFalse(entry.get("publisher_check_paused"), key)
            self.assertIn(entry["access"], {"open", "website"}, key)


if __name__ == "__main__":
    unittest.main()
