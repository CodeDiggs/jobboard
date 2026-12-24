import os
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from bs4 import BeautifulSoup

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import NavFeedState, NavOffer
from utils import nav_feed
from utils.source_policy import authorized


UID = "00000000-0000-4000-8000-000000000111"
PAGE = "/api/v1/feed/00000000-0000-4000-8000-000000000112"
NOW = int(datetime(2026, 12, 4, 12, tzinfo=timezone.utc).timestamp())


def entry():
    return {"uuid": UID, "status": "ACTIVE", "ad_content": {
        "uuid": UID, "title": "Original vacancy title", "employer": {"name": "Office"},
        "workLocations": [{"country": "NORGE", "county": "SVALBARD", "city": "Longyearbyen"}],
        "published": "2026-12-01T00:00:00+01:00", "applicationDue": "2026-12-12T00:00:00",
        "expires": "2026-12-13T00:00:00+01:00", "applicationUrl": "https://longyearbyen.easycruit.com/vacancy/application/42/19?iso=no",
    }}


def reply(body, code=200):
    response = Mock(status_code=code, headers={"ETag": '"edition"'})
    response.json.return_value = body
    return response


def page(status="ACTIVE", municipality="SVALBARD", next_url=None):
    return reply({"items": [{"id": UID, "url": "/api/v1/feedentry/" + UID,
                             "_feed_entry": {"uuid": UID, "status": status, "municipal": municipality}}],
                  "feed_url": PAGE, "next_url": next_url})


class NavFeedTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = agreed_client(self.app)

    def test_credential_format_and_safe_worker_diagnostics(self):
        example = "example.test-credential"
        for value in (example, "  " + example + "\n", "Bearer " + example):
            self.assertEqual(nav_feed.authorization(value), "Bearer " + example)
        for value in ("https://example.org/" + example, example + "\nsecond-line"):
            with self.assertRaises(nav_feed.NavFeedError) as caught:
                nav_feed.authorization(value)
            self.assertNotIn(example, str(caught.exception))

        with TemporaryDirectory() as temp:
            uri = "sqlite:///" + str(Path(temp) / "nav.db")
            app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": uri})
            with patch.dict(os.environ, NAV_FEED_TOKEN=example), patch.object(nav_feed.requests, "Session") as client:
                session = client.return_value.__enter__.return_value
                session.get.return_value = reply({"message": example}, 401)
                with patch.object(nav_feed.time, "sleep", side_effect=StopIteration), self.assertLogs(app.logger, "WARNING") as logs:
                    with self.assertRaises(StopIteration):
                        nav_feed.run_loop(app)
                self.assertIn("NAV feed returned HTTP 401", logs.output[0])
                self.assertNotIn(example, str(logs.output))

    def test_authorization_retry_survives_session_restart_without_extending_a_vacancy(self):
        with patch.dict(os.environ, NAV_FEED_TOKEN="test-only"), self.app.app_context():
            client = Mock()
            offer = entry()
            due = NOW + 1000
            offer["ad_content"]["applicationDue"] = datetime.fromtimestamp(due, timezone.utc).isoformat()
            client.get.side_effect = [page(), reply(offer)]
            nav_feed.refresh(client, NOW)

            # An incomplete page removes one offer before another detail rejects the token.
            batch = page("INACTIVE").json()
            other = "00000000-0000-4000-8000-000000000222"
            batch["items"].append({"id": other, "url": "/api/v1/feedentry/" + other,
                                   "_feed_entry": {"uuid": other, "status": "ACTIVE", "municipal": "SVALBARD"}})
            rejected_at = NOW + nav_feed.POLL_INTERVAL
            retry_at = rejected_at + nav_feed.AUTH_RETRY
            client.get.side_effect = [reply(batch), reply({}, 403)]
            with patch.object(nav_feed.time, "time", return_value=rejected_at), self.assertLogs(self.app.logger, "WARNING") as logs:
                nav_feed.refresh(client, rejected_at)
            self.assertIn("NAV detail returned HTTP 403", logs.output[0])

            db.session.remove()
            saved = db.session.get(NavFeedState, 1)
            self.assertEqual((saved.page, saved.etag, saved.next_poll), (PAGE, '"edition"', retry_at))
            self.assertEqual(db.session.get(NavOffer, UID).visible_until, due)
            client.get.reset_mock()
            with patch.object(nav_feed.time, "time", return_value=due):
                nav_feed.refresh(client, due)
                self.assertEqual(nav_feed.count(), 0)
            nav_feed.refresh(client, retry_at - 1)
            client.get.assert_not_called()
            # A refused credential is asked again only after a day, unless the process has just started.
            self.assertEqual(nav_feed.AUTH_RETRY, 24 * nav_feed.HOUR)
            client.get.side_effect = [reply({}, 401)]
            with patch.object(nav_feed.time, "time", return_value=retry_at - 1), self.assertLogs(self.app.logger, "WARNING"):
                nav_feed.refresh(client, retry_at - 1, ignore_schedule=True)
            self.assertEqual(client.get.call_count, 1)
            db.session.remove()
            self.assertEqual(db.session.get(NavFeedState, 1).next_poll, retry_at - 1 + nav_feed.AUTH_RETRY)
            client.get.reset_mock()
            retry_at = retry_at - 1 + nav_feed.AUTH_RETRY

            # The next eligible poll rechecks the saved offer and consumes the saved cursor.
            client.get.side_effect = [reply({}, 410), reply({}, 304)]
            nav_feed.refresh(client, retry_at)
            self.assertEqual(client.get.call_count, 2)
            self.assertIsNone(db.session.get(NavOffer, UID))
            self.assertEqual(client.get.call_args.args[0], nav_feed.BASE + PAGE)
            self.assertEqual(client.get.call_args.kwargs["headers"], {"If-None-Match": '"edition"'})

    def test_refresh_render_and_withdrawal(self):
        with patch.dict(os.environ, NAV_FEED_TOKEN="test-only"), self.app.app_context(), patch("time.time", return_value=NOW):
            self.client = agreed_client(self.app)
            client = Mock()
            client.get.side_effect = [page(), reply(entry())]
            nav_feed.refresh(client, NOW)
            self.assertEqual(nav_feed.count(), 1)
            listing = self.client.get("/api/jobs?country=SJ&page=1").json
            self.assertEqual(listing["jobs"], [])
            self.assertEqual(listing["website_collection"]["total"], 1)
            html = self.client.get(listing["website_collection"]["url"])
            self.assertIn("noindex", html.headers["X-Robots-Tag"])
            soup = BeautifulSoup(html.data, "html.parser")
            self.assertEqual(soup.select_one("article h2").get_text(strip=True), "Original vacancy title")
            self.assertEqual(soup.select("article a")[-1]["href"], entry()["ad_content"]["applicationUrl"])
            self.assertEqual(self.client.get("/api/jobs?country=SJ").json, [])
            self.assertNotIn("website_collection", self.client.get("/api/jobs?country=NO&page=1").json)
            self.assertFalse(authorized("nav"))
            with patch("time.time", return_value=NOW + nav_feed.HOUR):
                self.assertEqual(nav_feed.count(), 0)
            client.get.side_effect = [page("INACTIVE", "OSLO")]
            nav_feed.refresh(client, NOW + 901)
            self.assertIsNone(db.session.get(NavOffer, UID))
            self.assertEqual(client.get.call_args.kwargs["headers"], {"If-None-Match": '"edition"'})

    def test_location_cutoff_and_private_configuration(self):
        data = entry()
        ad = data["ad_content"]
        row = nav_feed.selected_offer(data, UID, NOW)
        self.assertEqual(row["visible_until"], NOW + nav_feed.HOUR)
        end = int(datetime(2026, 12, 11, 23, tzinfo=timezone.utc).timestamp())
        self.assertEqual(nav_feed.selected_offer(data, UID, end - 1)["visible_until"], end)
        self.assertIsNone(nav_feed.selected_offer(data, UID, end))
        ad["applicationDue"] = "2026-12-12"
        self.assertEqual(nav_feed.application_deadline(ad["applicationDue"]), end + 86400)
        ad["workLocations"].append({"country": "NORGE", "county": "OSLO", "city": "Oslo"})
        self.assertIsNone(nav_feed.selected_offer(data, UID, NOW))
        ad["workLocations"].pop()
        ad["applicationUrl"] = "https://jobseeker.jobbnorge.no/apply/42"
        self.assertEqual(nav_feed.selected_offer(data, UID, NOW)["apply_url"], ad["applicationUrl"])
        ad["applicationUrl"] = "https://employer.example/ledige-stillinger/"
        self.assertIsNone(nav_feed.selected_offer(data, UID, NOW))
        ad["applicationUrl"] = ""
        self.assertIsNone(nav_feed.selected_offer(data, UID, NOW))
        with patch.dict(os.environ, NAV_FEED_TOKEN=""):
            self.assertEqual(self.client.get("/boards/nav/SJ").status_code, 404)

    def test_mainland_move_and_untrusted_cursor(self):
        with self.app.app_context():
            client = Mock()
            client.get.side_effect = [page(), reply(entry())]
            nav_feed.refresh(client, NOW)
            moved = entry()
            moved["ad_content"]["workLocations"] = [{"country": "NORGE", "county": "OSLO", "city": "Oslo"}]
            client.get.side_effect = [page(municipality="OSLO"), reply(moved)]
            nav_feed.refresh(client, NOW + 901)
            self.assertIsNone(db.session.get(NavOffer, UID))
            client.reset_mock()
            client.get.side_effect = [page(next_url="https://other.example/continuation")]
            with self.assertRaisesRegex(ValueError, "Unexpected NAV continuation"):
                nav_feed.refresh(client, NOW + 1802)
            self.assertEqual(client.get.call_count, 1)
            self.assertFalse(client.get.call_args.kwargs["allow_redirects"])

    def test_transient_error_keeps_cursor_and_early_removal_deletes_notice(self):
        with self.app.app_context():
            client = Mock()
            client.get.side_effect = [page(), reply(entry())]
            nav_feed.refresh(client, NOW)
            client.get.side_effect = [page(), reply({}, 503)]
            with self.assertRaises(ValueError):
                nav_feed.refresh(client, NOW + 901)
            db.session.rollback()
            self.assertEqual(db.session.get(NavFeedState, 1).page, PAGE)
            self.assertIsNotNone(db.session.get(NavOffer, UID))
            client.get.side_effect = [page(), reply({}, 410)]
            nav_feed.refresh(client, NOW + 902)
            self.assertIsNone(db.session.get(NavOffer, UID))
            client.get.side_effect = [reply({}, 404)]
            nav_feed.refresh(client, NOW + 1850)
            self.assertEqual(db.session.get(NavFeedState, 1).page, nav_feed.INDEX)
