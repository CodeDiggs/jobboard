import time
import unittest
from unittest.mock import patch

import test_marketplace as fixture
from extensions import db

pdf = fixture.pdf


class Fixture:
    # Reuse the marketplace fixture without re-running its tests.
    setUp = fixture.MarketplaceTests.setUp
    register = fixture.MarketplaceTests.register
    draft = fixture.MarketplaceTests.draft
    checkout = fixture.MarketplaceTests.checkout
    event_body = fixture.MarketplaceTests.event_body
    event = fixture.MarketplaceTests.event
    upload = fixture.MarketplaceTests.upload

    def live_listing(self):
        order = self.draft("standard")
        self.event("checkout.session.completed", self.checkout(order))
        job = self.client.get("/api/placements", headers=self.employer).json[0]["job_id"]
        self.assertEqual(self.upload(pdf()).status_code, 200)
        version = self.client.get("/api/me/resume", headers=self.seeker).json["resume"]["version"]
        return job, version

    def apply(self, job, version):
        return self.client.post(f"/api/jobs/{job}/applications", headers=self.seeker,
                                json={"name": "Fixture Applicant", "consent": True, "resume_version": version})

    @staticmethod
    def wait_for(mock, calls=1):
        deadline = time.time() + 5
        while mock.call_count < calls and time.time() < deadline:
            time.sleep(0.02)
        return mock.call_args_list

class ApplicationAlertTests(Fixture, unittest.TestCase):
    def test_no_token_sends_nothing(self):
        job, version = self.live_listing()
        with patch("utils.mailer._post") as post:
            self.assertEqual(self.apply(job, version).status_code, 201)
            time.sleep(0.2)
        post.assert_not_called()

    def test_employer_gets_one_alert_without_the_applicant_name_or_resume(self):
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token", ZEPTOMAIL_API_URL="https://mail.example/v1.1/email")
        job, version = self.live_listing()
        with patch("utils.mailer._post") as post:
            self.assertEqual(self.apply(job, version).status_code, 201)
            calls = self.wait_for(post)
        self.assertEqual(len(calls), 1)
        url, token, message = calls[0].args
        self.assertEqual((url, token), ("https://mail.example/v1.1/email", "fixture-token"))
        self.assertEqual(message["to"], [{"email_address": {"address": "purchaser@example.invalid"}}])
        self.assertEqual(message["from"]["address"], "notifications@ijoboard.com")
        self.assertEqual(message["reply_to"], [{"address": "support@ijoboard.com"}])
        self.assertEqual(message["subject"], "New application for Systems instructor")
        self.assertIn("You now have 1 application for this listing.", message["textbody"])
        self.assertIn("PO Box 52, Bloomfield, NJ 07003", message["textbody"])
        # Personal data stays on the site: no applicant name, address or résumé in the email.
        for private in ("Fixture Applicant", "applicant@example.invalid", "resume.pdf"):
            self.assertNotIn(private, str(message))

    def test_a_failed_send_does_not_fail_the_application(self):
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token")
        job, version = self.live_listing()
        with patch("utils.mailer._post", side_effect=RuntimeError("mail service down")) as post, \
                self.assertLogs(self.app.logger, "WARNING") as logs:
            self.assertEqual(self.apply(job, version).status_code, 201)
            self.wait_for(post)
            time.sleep(0.1)
        self.assertEqual(logs.output, [f"WARNING:{self.app.logger.name}:Outbound application alert email failed: RuntimeError"])
        self.assertEqual(len(self.client.get("/api/placements/" + self.client.get(
            "/api/placements", headers=self.employer).json[0]["id"] + "/applications", headers=self.employer).json), 1)


class ScheduledEmailTests(Fixture, unittest.TestCase):
    """Listing-ending reminders and résumé deletion notices (utils/email_reminders.py)."""

    def run_reminders(self, now, **kw):
        from utils.email_reminders import run_once
        with self.app.app_context():
            return run_once(now, **kw)

    def placement(self):
        from models import Placement
        with self.app.app_context():
            order = db.session.scalars(db.select(Placement)).one()
            return order.ends_at

    def inactive_seeker(self, last_sign_in):
        from models import AccountActivity, User
        with self.app.app_context():
            user = db.session.scalars(db.select(User).filter_by(email="applicant@example.invalid")).one()
            db.session.merge(AccountActivity(user_id=user.id, last_sign_in=last_sign_in))
            db.session.commit()
            return user.id

    def has_resume(self, user_id):
        from models import ApplicantResume
        with self.app.app_context():
            return db.session.get(ApplicantResume, user_id) is not None

    def test_nothing_is_sent_or_deleted_without_a_token(self):
        job, version = self.live_listing()
        ends = self.placement()
        user = self.inactive_seeker(0)
        with patch("utils.mailer._post") as post:
            for now in (ends - 3600, ends - 3600 + 100 * 86400 * 365):
                self.assertEqual(self.run_reminders(now), dict(ending_sent=0, resume_notices_sent=0, resumes_deleted=0, failed=0))
        post.assert_not_called()
        self.assertTrue(self.has_resume(user))

    def test_employer_gets_one_reminder_before_the_listing_ends(self):
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token")
        job, version = self.live_listing()
        ends = self.placement()
        with patch("utils.mailer._post") as post:
            self.assertEqual(self.apply(job, version).status_code, 201)
            self.wait_for(post)
            self.assertEqual(self.run_reminders(ends - 4 * 86400)["ending_sent"], 0)  # Not yet due.
            self.assertEqual(self.run_reminders(ends - 2 * 86400, dry_run=True)["ending_sent"], 1)
            self.assertEqual(post.call_count, 1)  # Only the application alert so far.
            self.assertEqual(self.run_reminders(ends - 2 * 86400)["ending_sent"], 1)
            self.assertEqual(self.run_reminders(ends - 86400)["ending_sent"], 0)  # Only once.
            self.assertEqual(self.run_reminders(ends + 1)["ending_sent"], 0)
        reminders = [c.args[2] for c in post.call_args_list if c.args[2]["subject"].startswith("Your listing ends")]
        self.assertEqual(len(reminders), 1)
        message = reminders[0]
        self.assertEqual(message["to"], [{"email_address": {"address": "purchaser@example.invalid"}}])
        self.assertTrue(message["subject"].endswith(": Systems instructor"))
        self.assertIn("So far it has 1 application.", message["textbody"])
        self.assertIn("12 months after the listing ends", message["textbody"])
        self.assertNotIn("Fixture Applicant", str(message))

    def test_an_opted_out_employer_gets_no_alert_or_reminder_and_can_opt_back_in(self):
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token")
        job, version = self.live_listing()
        ends = self.placement()
        cli = self.app.test_cli_runner()
        self.assertEqual(cli.invoke(args=["mail-opt-out", " Purchaser@Example.invalid "]).output.strip(), "opted_out")
        with patch("utils.mailer._post") as post:
            self.assertEqual(self.apply(job, version).status_code, 201)
            self.assertEqual(self.run_reminders(ends - 2 * 86400), dict(ending_sent=0, resume_notices_sent=0, resumes_deleted=0, failed=0))
        post.assert_not_called()
        self.assertEqual(cli.invoke(args=["mail-opt-out", "purchaser@example.invalid", "--undo"]).output.strip(), "opted_in")
        with patch("utils.mailer._post") as post:
            self.assertEqual(self.run_reminders(ends - 86400)["ending_sent"], 1)
        post.assert_called_once()

    def test_failed_reminder_is_tried_again_next_run(self):
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token")
        self.live_listing()
        ends = self.placement()
        with patch("utils.mailer._post", side_effect=RuntimeError("down")), self.assertLogs(self.app.logger, "WARNING"):
            self.assertEqual(self.run_reminders(ends - 86400)["failed"], 1)
        with patch("utils.mailer._post") as post:
            self.assertEqual(self.run_reminders(ends - 3600)["ending_sent"], 1)
        post.assert_called_once()

    def test_the_mail_token_alone_sends_no_resume_notice_and_deletes_nothing(self):
        from utils.resume_retention import MONTH
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token")
        self.live_listing()
        user = self.inactive_seeker(1_800_000_000)
        with patch("utils.mailer._post") as post:
            for now in (1_800_000_000 + 24 * MONTH - 30 * 86400, 1_800_000_000 + 30 * MONTH):
                counts = self.run_reminders(now)
                self.assertEqual((counts["resume_notices_sent"], counts["resumes_deleted"]), (0, 0))
        self.assertFalse([c for c in post.call_args_list if "résumé" in c.args[2]["subject"].lower()])
        self.assertTrue(self.has_resume(user))

    def test_resume_is_deleted_only_after_the_notice_and_30_days(self):
        from utils.resume_retention import MONTH
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token", RESUME_DELETION=True)
        self.live_listing()
        last = 1_800_000_000
        user = self.inactive_seeker(last)
        expiry = last + 24 * MONTH
        with patch("utils.mailer._post") as post:
            self.assertEqual(self.run_reminders(expiry - 31 * 86400)["resume_notices_sent"], 0)
            counts = self.run_reminders(expiry - 30 * 86400)
            self.assertEqual((counts["resume_notices_sent"], counts["resumes_deleted"]), (1, 0))
            self.assertEqual(self.run_reminders(expiry - 86400), dict(ending_sent=0, resume_notices_sent=0, resumes_deleted=0, failed=0))
            self.assertTrue(self.has_resume(user))
            self.assertEqual(self.run_reminders(expiry, dry_run=True)["resumes_deleted"], 1)
            self.assertTrue(self.has_resume(user))
            self.assertEqual(self.run_reminders(expiry)["resumes_deleted"], 1)
        self.assertFalse(self.has_resume(user))
        notices = [c.args[2] for c in post.call_args_list if "résumé will be deleted" in c.args[2]["subject"]]
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["to"], [{"email_address": {"address": "applicant@example.invalid"}}])
        self.assertIn("sign in at ijoboard.com/?view=account", notices[0]["textbody"])

    def test_a_sign_in_after_the_notice_keeps_the_resume(self):
        from utils.resume_retention import MONTH
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token", RESUME_DELETION=True)
        self.live_listing()
        last = 1_800_000_000
        user = self.inactive_seeker(last)
        expiry = last + 24 * MONTH
        with patch("utils.mailer._post"):
            self.assertEqual(self.run_reminders(expiry - 30 * 86400)["resume_notices_sent"], 1)
            self.inactive_seeker(expiry - 10 * 86400)  # Signed in again.
            self.assertEqual(self.run_reminders(expiry + 31 * 86400)["resumes_deleted"], 0)
        self.assertTrue(self.has_resume(user))

    def test_a_late_notice_still_gives_30_days(self):
        from utils.resume_retention import MONTH
        self.app.config.update(ZEPTOMAIL_TOKEN="fixture-token", RESUME_DELETION=True)
        self.live_listing()
        last = 1_800_000_000
        user = self.inactive_seeker(last)
        late = last + 30 * MONTH  # Email was switched on long after the 24 months ran out.
        with patch("utils.mailer._post"):
            self.assertEqual(self.run_reminders(late)["resume_notices_sent"], 1)
            self.assertEqual(self.run_reminders(late + 29 * 86400)["resumes_deleted"], 0)
            self.assertEqual(self.run_reminders(late + 30 * 86400)["resumes_deleted"], 1)
        self.assertFalse(self.has_resume(user))


if __name__ == "__main__":
    unittest.main()
