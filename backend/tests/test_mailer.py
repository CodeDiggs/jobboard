import time
import unittest
from unittest.mock import patch

import test_marketplace as fixture

pdf = fixture.pdf


class ApplicationAlertTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
