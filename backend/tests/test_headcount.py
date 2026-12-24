import os
import unittest
from unittest.mock import Mock, patch

from utils.source_policy import CATALOG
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
        env = patch.dict(os.environ, {"HEADCOUNT_API_KEY": "test-key"})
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
            with self.assertLogs(self.app.logger, "INFO") as logs:
                headcount.refresh(session, NOW)
            self.assertIn("Headcount full pull: 2 offers, 1 distinct postings shown", "\n".join(logs.output))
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

    def test_every_page_repeats_the_filters_and_keeps_the_accepted_limits(self):
        # John's December 21 acceptance: Vietnam only, credit shown, no employer names or descriptions,
        # no public export, and the free-tier budget counted across every page.
        session = Mock()
        abroad = job("hc_abroad", country="TH", city="Bangkok")
        with self.app.app_context():
            session.get.side_effect = [reply([job("hc_1")], cursor="c1"), reply([job("hc_2"), abroad], cursor="c2"),
                                       reply([job("hc_3")]), reply([job("hc_4")])]
            headcount.refresh(session, NOW)
            calls = [c.kwargs["params"] for c in session.get.call_args_list]
            self.assertEqual(len(calls), 4)
            first = {k: v for k, v in calls[0].items()}
            self.assertEqual(calls[1], {**first, "cursor": "c1"})
            self.assertEqual(calls[2], {**first, "cursor": "c2"})
            self.assertEqual(calls[3]["source_class"], "ats")
            self.assertNotIn("cursor", calls[3])
            for params in calls:
                self.assertEqual(params["country"], "VN")
                self.assertLessEqual(params["limit"], 250)
                self.assertNotIn("employer_name", params["fields"])
                self.assertNotIn("description", params["fields"])
                self.assertNotIn("include", params)
            self.assertEqual(sorted(o.job_id for o in db.session.query(HeadcountOffer)), ["hc_1", "hc_2", "hc_3", "hc_4"])
            self.assertEqual(db.session.get(HeadcountState, 1).records, 5)
            stored = " ".join(str(v) for o in db.session.query(HeadcountOffer) for v in vars(o).values())
            self.assertNotIn("Must never be stored", stored)
            for offer in db.session.query(HeadcountOffer):
                db.session.query(HeadcountOffer).filter_by(job_id=offer.job_id).update({"confirmed": 2**40})
            db.session.commit()

        client = agreed_client(self.app)
        page = client.get("/boards/headcount/VN").get_data(as_text=True)
        self.assertIn("Job data: Headcount Labs (https://headcountlabs.com), ODbL 1.0", page)
        self.assertNotIn("Must never be stored", page)
        self.assertNotIn("Bangkok", page)
        # The heading and title follow the reader's language like the other publisher boards.
        english = client.get("/boards/headcount/VN?lang=en").get_data(as_text=True)
        self.assertIn("<h1>Jobs in Vietnam</h1>", english)
        self.assertIn("<title>Jobs in Vietnam · Headcount Labs</title>", english)
        self.assertNotIn("Jobs in Vietnam", client.get("/boards/headcount/VN?lang=vi").get_data(as_text=True))
        # No public export: the collection is not in the job API, and the page sends noindex.
        for url in ("/api/jobs?country=Vietnam", "/api/jobs?country=Vietnam&page=1"):
            self.assertNotIn("hc_1", client.get(url).get_data(as_text=True))
        self.assertIn("noindex", client.get("/boards/headcount/VN").headers["X-Robots-Tag"])
        # Guests in Vietnam and elsewhere see the same collection without an agreement or an account,
        # and every Apply link stays open: Headcount's terms are not extended to the account step.
        for country in ("VN", "US"):
            guest = self.app.test_client().get("/boards/headcount/VN", headers={"CF-IPCountry": country},
                                                 query_string={"lang": "en"})
            self.assertEqual(guest.status_code, 200)
            self.assertEqual(guest.get_data(as_text=True).count("Apply on original site"),
                             client.get("/boards/headcount/VN?lang=en").get_data(as_text=True).count("Apply on original site"))
            self.assertGreater(guest.get_data(as_text=True).count("Apply on original site"), 0)
        self.assertNotEqual(CATALOG["headcountvn"].get("apply_gate"), "account_resume")

    def test_budget_is_counted_across_pages_and_stops_mid_walk(self):
        session = Mock()
        with self.app.app_context():
            db.session.add(HeadcountState(id=1, next_poll=0, next_full=0, month=headcount.month_of(NOW),
                                          records=headcount.MONTHLY_BUDGET - headcount.PAGE_SIZE))
            db.session.add(HeadcountOffer(job_id="hc_old", title="Kế toán", city="Hà Nội", posting_url="https://e.vn/1",
                                          apply_url="https://e.vn/1", confirmed=NOW))
            db.session.commit()
            session.get.side_effect = [reply([job("hc_1")], cursor="c1")]
            with self.assertRaisesRegex(headcount.HeadcountError, "budget"):
                headcount.refresh(session, NOW)
            self.assertEqual(session.get.call_count, 1)
            self.assertEqual(db.session.get(HeadcountState, 1).records, headcount.MONTHLY_BUDGET - headcount.PAGE_SIZE + 1)
            self.assertEqual([o.job_id for o in db.session.query(HeadcountOffer)], ["hc_old"])

    def test_full_pull_commits_in_batches_and_a_failed_write_keeps_confirmed_offers(self):
        session = Mock()
        jobs = [job(f"hc_{n}") for n in range(1, 6)]
        with self.app.app_context(), patch.object(headcount, "WRITE_BATCH", 2), \
                patch.object(headcount.time, "sleep") as pause:
            db.session.add(HeadcountOffer(job_id="hc_gone", title="Old", city="Huế", posting_url="https://e.vn/9",
                                          apply_url="https://e.vn/9", confirmed=NOW - 3600))
            db.session.commit()
            original = db.session.merge
            calls = []

            def failing_merge(offer, *args, **kwargs):
                calls.append(offer.job_id)
                if len(calls) == 4:
                    raise RuntimeError("disk full")
                return original(offer, *args, **kwargs)

            session.get.side_effect = [reply(jobs), reply([])]
            with patch.object(db.session, "merge", side_effect=failing_merge), self.assertRaises(RuntimeError):
                headcount.refresh(session, NOW)
            db.session.rollback()
            # The first batch was committed; the closed offer stays until a full pull finishes.
            self.assertEqual(sorted(o.job_id for o in db.session.query(HeadcountOffer)), ["hc_1", "hc_2", "hc_gone"])
            self.assertEqual(pause.call_count, 1)
            self.assertLessEqual(db.session.get(HeadcountState, 1).next_full, NOW)

            session.get.side_effect = [reply(jobs), reply([])]
            headcount.refresh(session, NOW + headcount.POLL_INTERVAL)
            self.assertEqual(sorted(o.job_id for o in db.session.query(HeadcountOffer)), [f"hc_{n}" for n in range(1, 6)])
            self.assertEqual(pause.call_count, 3)
            self.assertEqual(db.session.get(HeadcountState, 1).next_full,
                             NOW + headcount.POLL_INTERVAL + headcount.FULL_INTERVAL)

    def test_full_pulls_are_fortnightly_and_wait_when_the_budget_cannot_cover_one(self):
        session = Mock()
        self.assertEqual(headcount.FULL_INTERVAL, 14 * 24 * 3600)
        with self.app.app_context():
            session.get.side_effect = [reply([job("hc_1"), job("hc_2")]), reply([])]
            headcount.refresh(session, NOW)
            # A restart reads the stored schedule, so the next run is incremental, not another full pull.
            session.get.side_effect = [reply([]), reply([])]
            headcount.refresh(session, NOW + headcount.POLL_INTERVAL)
            self.assertIn("updated_since", session.get.call_args_list[2].kwargs["params"])

            state = db.session.get(HeadcountState, 1)
            due = NOW + headcount.FULL_INTERVAL
            state.records = headcount.MONTHLY_BUDGET - 2 * headcount.PAGE_SIZE - 1
            state.month = headcount.month_of(due)
            state.next_poll = 0
            db.session.commit()
            calls = session.get.call_count
            session.get.side_effect = [reply([job("hc_2", currentness="not_current")]), reply([])]
            headcount.refresh(session, due)
            params = session.get.call_args_list[calls].kwargs["params"]
            self.assertIn("updated_since", params)
            self.assertEqual(db.session.get(HeadcountState, 1).next_full, due + headcount.FULL_RETRY)
            self.assertEqual([o.job_id for o in db.session.query(HeadcountOffer)], ["hc_1"])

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

    def test_page_shows_each_posting_once_and_withholds_a_link_shared_by_different_titles(self):
        def offer(job_id, title, url, city="Hồ Chí Minh"):
            return HeadcountOffer(job_id=job_id, title=title, city=city, posting_url=url, apply_url=url, confirmed=2**40)
        with self.app.app_context():
            db.session.add_all([
                offer("a1", "Android Engineer I", "https://careers.example.vn/1"),
                offer("a2", "Android Engineer I", "https://careers.example.vn/1"),
                offer("a3", "iOS Engineer I", "https://careers.example.vn/1"),
                offer("b1", "Sr Industrial Engineer", "https://careers.example.vn/2", city="Hải Phòng"),
                offer("b2", "Sr Industrial Engineer", "https://careers.example.vn/2", city="Hải Phòng"),
            ])
            db.session.commit()
        page = agreed_client(self.app).get("/boards/headcount/VN").get_data(as_text=True)
        self.assertEqual(page.count("Sr Industrial Engineer"), 1)
        self.assertNotIn("Android Engineer I", page)
        self.assertNotIn("iOS Engineer I", page)

    def test_disabled_without_key(self):
        with patch.dict(os.environ, {"HEADCOUNT_API_KEY": ""}):
            self.assertEqual(agreed_client(self.app).get("/boards/headcount/VN").status_code, 404)


if __name__ == "__main__":
    unittest.main()
