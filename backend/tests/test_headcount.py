import os
import unittest
from unittest.mock import Mock, patch

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import HeadcountOffer, HeadcountState
from utils import headcount

NOW = 1_800_000_000


def known(value):
    return {"state": "known", "value": value}


def job(job_id="hc_1", currentness="current", status="listed", country="VN", city="Hà Nội", check=None,
        attribution=None, stale=False):
    return {"job_id": job_id, "currentness": currentness, "stale": stale, "title": known("Kế toán viên"),
            "employer_name": known("Must never be stored"), "description": known("Must never be stored"),
            "postings": [{"posting_status": status, "location": known({"city": city, "country": country, "remote": False}),
                          "posting_url": known("https://careers.example.vn/jobs/1"),
                          "application_url": known("https://careers.example.vn/jobs/1/apply"),
                          "source_posted_at": "2026-12-20T00:00:00Z", "latest_application_check": check,
                          "attribution": attribution}]}


def reply(data, cursor=None, code=200):
    response = Mock(status_code=code, headers={})
    response.json.return_value = {"data": data, "next_cursor": cursor, "snapshot_watermark": "2026-12-21T00:00:00Z"}
    return response


class HeadcountTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"HEADCOUNT_API_KEY": "test-key", "HEADCOUNT_TERMS_ACCEPTED": "yes"})
        env.start()
        self.addCleanup(env.stop)
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})

    def test_selection_keeps_only_licensed_current_vietnam_fields(self):
        values = headcount.selected(job())
        self.assertEqual(values["title"], "Kế toán viên")
        self.assertEqual(values["city"], "Hà Nội")
        self.assertEqual(values["apply_url"], "https://careers.example.vn/jobs/1/apply")
        self.assertNotIn("Must never be stored", repr(values))
        for rejected in (job(currentness="uncertain"), job(status="no_longer_listed"), job(country="TH"),
                         job(check={"result": "closed", "checked_at": "2026-12-20T00:00:00Z"}), job(stale=True),
                         job(attribution={"required": True, "text": "", "link": None}), {**job(), "merged_into_job_id": "hc_2"}):
            with self.subTest(job=rejected):
                self.assertIsNone(headcount.selected(rejected))

    def test_full_then_incremental_pull_removes_closed_jobs_and_counts_records(self):
        session = Mock()
        with self.app.app_context():
            session.get.side_effect = [reply([job("hc_1"), job("hc_2")]), reply([])]
            headcount.refresh(session, NOW)
            self.assertEqual(db.session.query(HeadcountOffer).count(), 2)
            first = session.get.call_args_list[0].kwargs["params"]
            self.assertEqual((first["country"], first["source_class"], first["currentness"]), ("VN", "employer-site", "current"))
            self.assertNotIn("description", first["fields"])
            self.assertNotIn("employer_name", first["fields"])

            session.get.side_effect = [reply([job("hc_2", currentness="not_current")]), reply([])]
            headcount.refresh(session, NOW + headcount.POLL_INTERVAL)
            later = session.get.call_args_list[2].kwargs["params"]
            self.assertEqual(later["updated_since"], "2026-12-21T00:00:00Z")
            self.assertEqual([o.job_id for o in db.session.query(HeadcountOffer)], ["hc_1"])
            self.assertEqual(db.session.get(HeadcountState, 1).records, 3)

    def test_authorization_failure_waits_fifteen_minutes_and_keeps_offers(self):
        session = Mock()
        with self.app.app_context():
            session.get.side_effect = [reply([job()]), reply([])]
            headcount.refresh(session, NOW)
            session.get.side_effect = [reply([], code=401)]
            headcount.refresh(session, NOW + headcount.POLL_INTERVAL)
            state = db.session.get(HeadcountState, 1)
            self.assertEqual(state.next_poll, NOW + headcount.POLL_INTERVAL + headcount.AUTH_RETRY)
            self.assertEqual(db.session.query(HeadcountOffer).count(), 1)
            calls = session.get.call_count
            headcount.refresh(session, NOW + headcount.POLL_INTERVAL + 60)
            self.assertEqual(session.get.call_count, calls)

    def test_rejected_request_reports_the_publisher_error_and_waits_an_hour(self):
        session = Mock()
        rejected = Mock(status_code=400, headers={})
        rejected.json.return_value = {"error": {"code": "invalid_request", "message": "limit must be at most 100",
                                                "request_id": "req_1"}}
        session.get.side_effect = [rejected]
        with self.app.app_context():
            with self.assertRaisesRegex(headcount.HeadcountError, "HTTP 400: invalid_request limit must be at most 100 req_1"):
                headcount.refresh(session, NOW)
            self.assertEqual(db.session.get(HeadcountState, 1).next_poll, NOW + headcount.POLL_INTERVAL)

    def test_budget_stops_requests_before_the_free_allowance(self):
        session = Mock()
        with self.app.app_context():
            db.session.add(HeadcountState(id=1, next_poll=0, next_full=0, month=headcount.month_of(NOW),
                                          records=headcount.MONTHLY_BUDGET))
            db.session.commit()
            with self.assertRaises(headcount.HeadcountError):
                headcount.refresh(session, NOW)
            session.get.assert_not_called()

    def test_page_shows_credit_and_hides_unconfirmed_offers(self):
        client = agreed_client(self.app)
        with self.app.app_context():
            db.session.add_all([
                HeadcountOffer(job_id="hc_1", title="Kế toán viên", city="Hà Nội", posting_url="https://careers.example.vn/jobs/1",
                               apply_url="https://careers.example.vn/jobs/1/apply", confirmed=2**40),
                HeadcountOffer(job_id="hc_old", title="Old role", city="Huế", posting_url="https://careers.example.vn/jobs/2",
                               apply_url="https://careers.example.vn/jobs/2", confirmed=0)])
            db.session.commit()
        page = client.get("/boards/headcount/VN").get_data(as_text=True)
        self.assertIn("Job data: Headcount Labs (https://headcountlabs.com), ODbL 1.0", page)
        self.assertIn("Kế toán viên", page)
        self.assertNotIn("Old role", page)

    def test_disabled_without_key(self):
        with patch.dict(os.environ, {"HEADCOUNT_API_KEY": ""}):
            self.assertEqual(agreed_client(self.app).get("/boards/headcount/VN").status_code, 404)

    def test_disabled_until_terms_are_accepted(self):
        session = Mock()
        with patch.dict(os.environ, {"HEADCOUNT_TERMS_ACCEPTED": ""}):
            self.assertEqual(agreed_client(self.app).get("/boards/headcount/VN").status_code, 404)
            with self.app.app_context():
                self.assertFalse(headcount.enabled())


if __name__ == "__main__":
    unittest.main()
