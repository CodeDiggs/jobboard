"""Open browsing, Terms of Use at signup, and an account plus résumé before applying through iJobBoard."""
import io
import time
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cryptography.fernet import Fernet

from agreed_client import signup
from app import create_app
from extensions import db
from models import (AccountActivity, AccountResidence, AccountTerms, ApplicantResume, ApplicationHandoff, Job, JobApplication, JobDeadline,
                    JobOrigin, Placement, User, VisitorAgreement)
from routes.visitor_terms import EDITION, RECEIPT
from test_marketplace import pdf
from utils.resume_retention import MONTH, retention_counts
from utils.source_policy import CATALOG

APPLY = "https://arbetsformedlingen.example/apply/1"


class ApplyGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app = create_app(dict(TESTING=True, SQLALCHEMY_DATABASE_URI="sqlite:///" + self.temp.name + "/test.db",
                                   JWT_SECRET_KEY="fixture-key-for-jobboard-apply-gate", RESUME_ENCRYPTION_KEY=Fernet.generate_key(),
                                   JAPAN_PUBLISHER_APPLICATIONS_ONLY=True))
        self.client = self.app.test_client()  # A guest who never saw the Terms of Use.
        with self.app.app_context():
            gated = Job(title="Lagerarbetare", country="Sweden", region="Stockholm", apply_url=APPLY,
                        origin=JobOrigin(source="platsbanken", external_id="gated", company="Lager AB", active=True),
                        deadline=JobDeadline(expires_at=int(time.time()) + 86400))
            japan = Job(title="国家公務員", country="Japan", region="Tokyo", apply_url="https://www.jinji.example/apply",
                        origin=JobOrigin(source="jinji", external_id="jp", active=True))
            db.session.add_all([gated, japan])
            db.session.commit()
            self.gated, self.japan = gated.id, japan.id

    def register(self, email, role="seeker", **changes):
        return self.client.post("/api/register", json={**signup(self.client, email=email, role=role,
                                                                password="long-fixture-password"), **changes})

    def seeker(self, email="seeker@example.invalid", resume=True):
        result = self.register(email)
        self.assertEqual(result.status_code, 201, result.data)
        headers = {"Authorization": "Bearer " + result.json["access_token"]}
        if resume:
            upload = self.client.put("/api/me/resume", headers=headers,
                                     data={"resume": (io.BytesIO(pdf()), "cv.pdf", "application/pdf")})
            self.assertEqual(upload.status_code, 200, upload.data)
        return headers

    def test_guests_browse_without_the_terms_gate(self):
        self.assertEqual(self.client.get("/api/jobs?page=1").status_code, 200)
        self.assertEqual(self.client.get("/api/countries").status_code, 200)
        page = self.client.get("/boards/visas")
        self.assertNotEqual(page.status_code, 303)
        self.assertNotIn("/agreement", page.headers.get("Location", ""))
        # Personal reads still need an account. Anonymous writes still need the Terms of Use.
        self.assertEqual(self.client.get("/api/me/resume").status_code, 401)
        self.assertEqual(self.client.post("/api/placements", json={}).status_code, 428)
        with self.app.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 0)

    def test_signup_records_terms_and_age(self):
        for changes, status in (({"agree_terms": False}, 400), ({"agree_terms": "true"}, 400),
                                ({"minimum_age": False}, 400), ({"terms_edition": "2026-01-01.old"}, 409)):
            self.assertEqual(self.register("refused@example.invalid", **changes).status_code, status, changes)
        self.assertEqual(self.client.post("/api/register", headers={"Sec-Fetch-Site": "cross-site"}, json=signup(
            self.client, email="x@example.invalid", password="long-fixture-password")).status_code, 403)
        with self.app.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 0)
        # Vietnamese readers and visitors in Vietnam give separate consent to storage outside Vietnam.
        self.assertEqual(self.register("vi@example.invalid", lang="vi").status_code, 400)
        # Job seeker signup is closed in Vietnam. Employers there still give the separate consent.
        self.assertEqual(self.client.post("/api/register", headers={"CF-IPCountry": "VN"}, json=signup(
            self.client, email="vn@example.invalid", password="long-fixture-password", role="employer")).status_code, 400)
        self.assertTrue(self.client.get("/terms?format=json&lang=vi").json["transfer_consent"])
        self.assertFalse(self.client.get("/terms?format=json&lang=en").json["transfer_consent"])
        english = self.register("en@example.invalid")
        self.assertEqual(english.status_code, 201)
        result = self.register("new@example.invalid", lang="vi", transfer_consent=True)
        self.assertEqual(result.status_code, 201)
        self.assertTrue(self.client.get_cookie(RECEIPT).http_only)
        self.assertTrue(self.client.get("/agreement/status").json["accepted"])
        with self.app.app_context():
            terms = db.session.get(AccountTerms, result.json["user"]["id"])
            receipt = db.session.get(VisitorAgreement, terms.receipt_id)
            self.assertEqual((terms.edition, terms.language, terms.minimum_age), (EDITION, "vi", 16))
            self.assertGreater(terms.transfer_consent_at, 0)
            self.assertIsNone(db.session.get(AccountTerms, english.json["user"]["id"]).transfer_consent_at)
            self.assertEqual((receipt.edition, receipt.language), (EDITION, "vi"))
            self.assertIsNotNone(db.session.get(AccountActivity, result.json["user"]["id"]))

    def test_apply_link_needs_a_seeker_account_with_a_resume(self):
        guest = self.client.get(f"/api/jobs/{self.gated}").json
        self.assertEqual(guest["apply_gate"], "account_resume")
        self.assertIsNone(guest["apply_url"])
        # The publisher credit and source notice stay public.
        self.assertTrue(guest["source_url"] and guest["credit"] and guest["terms_url"])
        listing = self.client.get("/api/jobs").json
        self.assertEqual([job["apply_url"] for job in listing if job["id"] == self.gated], [None])
        self.assertIsNone(self.client.get(f"/api/jobs/{self.gated}", headers={"Authorization": "Bearer forged"}).json["apply_url"])

        employer = {"Authorization": "Bearer " + self.register("hire@example.invalid", "employer").json["access_token"]}
        self.assertIsNone(self.client.get(f"/api/jobs/{self.gated}", headers=employer).json["apply_url"])
        self.assertEqual(self.client.post(f"/api/jobs/{self.gated}/apply", headers=employer).status_code, 403)

        no_resume = self.seeker("new@example.invalid", resume=False)
        self.assertIsNone(self.client.get(f"/api/jobs/{self.gated}", headers=no_resume).json["apply_url"])
        refused = self.client.post(f"/api/jobs/{self.gated}/apply", headers=no_resume)
        self.assertEqual((refused.status_code, refused.json["code"]), (412, "resume_required"))

        ready = self.seeker()
        self.assertEqual(self.client.get(f"/api/jobs/{self.gated}", headers=ready).json["apply_url"], APPLY)
        for _ in range(2):
            opened = self.client.post(f"/api/jobs/{self.gated}/apply", headers=ready)
            self.assertEqual(opened.json, {"apply_url": APPLY})
        tracked = self.client.get("/api/me/handoffs", headers=ready).json
        self.assertEqual(len(tracked), 1)
        self.assertEqual((tracked[0]["title"], tracked[0]["company"], tracked[0]["source"]), ("Lagerarbetare", "Lager AB", "platsbanken"))
        self.assertGreater(tracked[0]["expires_at"], time.time())
        self.assertEqual(self.client.get("/api/me/handoffs", headers=no_resume).json, [])
        self.assertEqual(self.client.delete(f"/api/me/handoffs/{self.gated}", headers=no_resume).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/me/handoffs/{self.gated}", headers=ready).status_code, 200)
        self.assertEqual(self.client.get("/api/me/handoffs", headers=ready).json, [])

    def test_open_sources_japan_and_preview_keep_the_publisher_link(self):
        japan = self.client.get(f"/api/jobs/{self.japan}").json
        self.assertEqual((japan["application_method"], japan["apply_url"]), ("publisher", "https://www.jinji.example/apply"))
        self.assertNotIn("apply_gate", japan)
        ready = self.seeker()
        self.assertEqual(self.client.post(f"/api/jobs/{self.japan}/apply", headers=ready).status_code, 409)
        # A source awaiting written re-clearance carries no apply_gate flag and keeps its open link.
        with patch.dict(CATALOG["platsbanken"]):
            del CATALOG["platsbanken"]["apply_gate"]
            self.assertEqual(self.client.get(f"/api/jobs/{self.gated}").json["apply_url"], APPLY)
        self.app.config["PUBLIC_PREVIEW"] = True
        self.assertEqual(self.client.get(f"/api/jobs/{self.gated}").json["apply_url"], APPLY)

    def test_signup_closed_regions_browse_and_apply_on_the_publisher_site(self):
        for country in ("DE", "GB", "VN", "NO"):
            here = {"CF-IPCountry": country}
            self.assertFalse(self.client.get("/terms?format=json", headers=here).json["applicant_signup"])
            refused = self.client.post("/api/register", headers=here, json=signup(
                self.client, email=country + "@example.invalid", password="long-fixture-password", transfer_consent=True))
            self.assertEqual((refused.status_code, refused.json["code"]), (403, "region_unavailable"))
            detail = self.client.get(f"/api/jobs/{self.gated}", headers=here).json
            # Signed out, with no way to sign up: an excerpt, a note and the publisher's original posting.
            self.assertEqual((detail["apply_url"], detail["application_method"], detail["details_gate"], detail["original_url"]),
                             (None, "publisher", "signup_closed", APPLY))
            self.assertNotIn("apply_gate", detail)
        self.assertTrue(self.client.get("/terms?format=json", headers={"CF-IPCountry": "US"}).json["applicant_signup"])
        # Employers can still sign up there.
        employer = self.client.post("/api/register", headers={"CF-IPCountry": "DE"}, json=signup(
            self.client, email="hire-de@example.invalid", password="long-fixture-password", role="employer"))
        self.assertEqual(employer.status_code, 201)
        # Job seekers state where they live. That answer holds when the edge sends no country.
        for residence in (None, "", "ZZ", 840):
            missing = self.client.post("/api/register", json=signup(
                self.client, email="us@example.invalid", password="long-fixture-password", residence_country=residence))
            self.assertEqual(missing.status_code, 400, residence)
        for residence in ("FR", "gb", "VN", "IS"):
            stated = self.client.post("/api/register", json=signup(
                self.client, email="r-" + residence + "@example.invalid", password="long-fixture-password",
                residence_country=residence, transfer_consent=True))
            self.assertEqual((stated.status_code, stated.json["code"]), (403, "region_unavailable"), residence)
        closed = self.client.get("/terms?format=json").json["signup_closed_countries"]
        self.assertTrue({"DE", "GB", "VN", "NO"} <= set(closed) and "US" not in closed)
        accepted = self.client.post("/api/register", json=signup(
            self.client, email="ca@example.invalid", password="long-fixture-password", residence_country="ca"))
        self.assertEqual(accepted.status_code, 201)
        with self.app.app_context():
            self.assertIsNone(db.session.get(AccountResidence, employer.json["user"]["id"]))
            self.assertEqual(db.session.get(AccountResidence, accepted.json["user"]["id"]).country, "CA")

    def test_gated_sources_match_the_approved_design(self):
        gated = {key for key, item in CATALOG.items() if item.get("apply_gate") == "account_resume"}
        self.assertEqual(len(gated), 57)
        self.assertTrue(all(CATALOG[key]["access"] == "open" for key in gated))
        # Japan waits for its launch review. Re-clearance sources and hosted widgets stay open.
        self.assertTrue(gated.isdisjoint({"jinji", "workinbelize", "getonboard", "solidjobs", "nav", "ajiraplex"}))

    def test_retention_counts_inactive_resumes_only(self):
        ready = self.seeker()
        now = int(time.time())
        with self.app.app_context():
            self.assertEqual(retention_counts(now), {"resumes": 1, "untracked": 0, "reminder_due": 0, "past_retention": 0,
                                                     "applications_past_retention": 0})
            activity = db.session.scalar(db.select(AccountActivity).join(
                ApplicantResume, ApplicantResume.owner_id == AccountActivity.user_id))
            activity.last_sign_in = now - 24 * MONTH + 86400
            db.session.commit()
            self.assertEqual(retention_counts(now)["reminder_due"], 1)
            activity.last_sign_in = now - 24 * MONTH - 1
            db.session.commit()
            self.assertEqual(retention_counts(now)["past_retention"], 1)
        # Signing in again resets the clock.
        self.client.post("/api/login", json={"email": "seeker@example.invalid", "password": "long-fixture-password"})
        with self.app.app_context():
            self.assertEqual(retention_counts(now)["past_retention"], 0)
        self.assertTrue(ready)
        result = self.app.test_cli_runner().invoke(args=["resume-retention"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("past_retention=0", result.output)

    def test_application_copies_expire_12_months_after_the_listing(self):
        employer = self.register("hire@example.invalid", "employer").json["user"]["id"]
        applicant = self.register("cv@example.invalid").json["user"]["id"]
        now = int(time.time())
        with self.app.app_context():
            for key, ended in (("old", now - 12 * MONTH - 60), ("recent", now - 11 * MONTH), ("live", now + 86400)):
                db.session.add(Placement(id=key, owner_id=employer, plan="standard", amount=2900, days=30, status="closed",
                                         title=key, company="Fixture", description="x", created_at=1, ends_at=ended))
                db.session.add(JobApplication(id="app-" + key, placement_id=key, applicant_id=applicant, name="A",
                                              email="cv@example.invalid", filename="cv.pdf", document=b"%PDF-", created_at=1))
            db.session.commit()
            self.assertEqual(retention_counts(now)["applications_past_retention"], 1)
        result = self.app.test_cli_runner().invoke(args=["resume-retention", "--delete-applications"])
        self.assertIn("applications_deleted=1", result.output)
        with self.app.app_context():
            self.assertEqual(sorted(db.session.scalars(db.select(JobApplication.id))), ["app-live", "app-recent"])


    def test_account_deletion_on_request_removes_personal_data(self):
        headers = self.seeker()
        employer = self.register("hire@example.invalid", "employer").json["user"]["id"]
        with self.app.app_context():
            applicant = db.session.scalar(db.select(User.id).where(User.email == "seeker@example.invalid"))
            db.session.add(Placement(id="held", owner_id=employer, plan="standard", amount=2900, days=30, status="active",
                                     title="Held", company="Fixture", description="x", created_at=1))
            db.session.add(JobApplication(id="app-held", placement_id="held", applicant_id=applicant, name="A",
                                          email="seeker@example.invalid", filename="cv.pdf", document=b"%PDF-", created_at=1))
            db.session.commit()
        self.assertEqual(self.client.post(f"/api/jobs/{self.gated}/apply", headers=headers).status_code, 200)
        runner = self.app.test_cli_runner()
        preview = runner.invoke(args=["delete-account", "Seeker@Example.invalid"])
        self.assertEqual(preview.exit_code, 0, preview.output)
        for line in ("applicant_resume=1", "job_application=1", "application_handoff=1", "account_terms=1", "account_residence=1", "Nothing deleted"):
            self.assertIn(line, preview.output)
        done = runner.invoke(args=["delete-account", "seeker@example.invalid", "--yes"])
        self.assertIn("account_deleted=1", done.output)
        with self.app.app_context():
            self.assertIsNone(db.session.get(User, applicant))
            for model, column in ((ApplicantResume, ApplicantResume.owner_id), (JobApplication, JobApplication.applicant_id),
                                  (ApplicationHandoff, ApplicationHandoff.applicant_id), (AccountTerms, AccountTerms.user_id),
                                  (AccountResidence, AccountResidence.user_id), (AccountActivity, AccountActivity.user_id)):
                self.assertEqual(db.session.scalar(db.select(db.func.count()).select_from(model).where(column == applicant)), 0)
        self.assertEqual(self.client.get("/api/me/resume", headers=headers).status_code, 401)
        # An employer with purchases keeps its billing records and is handled by hand.
        refused = runner.invoke(args=["delete-account", "hire@example.invalid", "--yes"])
        self.assertNotEqual(refused.exit_code, 0)
        self.assertIn("Billing records must be kept", refused.output)
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(User, employer))

    def test_accounts_made_before_the_country_question_state_it_before_applying(self):
        # John left the EU, the UK and Vietnam out of applicant signup. Accounts made before signup
        # asked where people live answer once; nothing in them is deleted.
        def earlier_account(email):
            headers = self.seeker(email)
            with self.app.app_context():
                user = db.session.scalar(db.select(User.id).where(User.email == email))
                db.session.execute(db.delete(AccountResidence).where(AccountResidence.user_id == user))
                db.session.commit()
            return headers

        def detail(headers):
            return self.client.get(f"/api/jobs/{self.gated}", headers=headers).json

        earlier = earlier_account("earlier@example.invalid")
        waiting = detail(earlier)
        self.assertEqual((waiting["apply_gate"], waiting["apply_url"], waiting["residence_required"]),
                         ("account_resume", None, True))
        refused = self.client.post(f"/api/jobs/{self.gated}/apply", headers=earlier)
        self.assertEqual((refused.status_code, refused.json["code"]), (412, "residence_required"))
        self.assertEqual(self.client.get("/api/me/residence", headers=earlier).json,
                         {"residence_country": None, "applying_available": False})
        self.assertEqual(self.client.put("/api/me/residence", headers=earlier, json={"residence_country": "ZZ"}).status_code, 400)
        stated = self.client.put("/api/me/residence", headers=earlier, json={"residence_country": "us"})
        self.assertEqual(stated.json, {"residence_country": "US", "applying_available": True})
        ready = detail(earlier)
        self.assertEqual((ready["apply_url"], "residence_required" in ready), (APPLY, False))
        self.assertEqual(self.client.post(f"/api/jobs/{self.gated}/apply", headers=earlier).status_code, 200)
        # The answer is recorded once; a change goes through support.
        self.assertEqual(self.client.put("/api/me/residence", headers=earlier, json={"residence_country": "CA"}).status_code, 409)

        # Someone who lives where applying is closed is treated like a visitor from there.
        closed = earlier_account("closed@example.invalid")
        self.assertEqual(self.client.put("/api/me/residence", headers=closed, json={"residence_country": "DE"}).json,
                         {"residence_country": "DE", "applying_available": False})
        publisher = detail(closed)
        self.assertEqual((publisher["application_method"], publisher["apply_url"]), ("publisher", APPLY))
        self.assertNotIn("apply_gate", publisher)
        refused = self.client.post(f"/api/jobs/{self.gated}/apply", headers=closed)
        self.assertEqual((refused.status_code, refused.json["code"]), (403, "region_unavailable"))
        # Browsing, the profile résumé and the account itself stay.
        self.assertEqual(self.client.get("/api/jobs?page=1", headers=closed).status_code, 200)
        self.assertEqual(self.client.get("/api/me/resume", headers=closed).status_code, 200)
        self.assertIsNotNone(self.client.get("/api/me/resume", headers=closed).json["resume"])

    def test_privacy_notice_is_public_and_matches_day_one(self):
        page = self.client.get("/privacy")
        self.assertEqual((page.status_code, page.headers["Content-Language"]), (200, "en"))
        self.assertNotIn("Set-Cookie", page.headers)
        text = page.get_data(as_text=True)
        for fact in ("CodeDiggs LLC, PO Box 52, Bloomfield, NJ 07003", "the country where you live",
                     "Iceland, Liechtenstein, Norway, the United Kingdom or Vietnam", "12 months after the listing ends",
                     "We never delete it without that email", "16 or older", "Stripe", "Render", "Cloudflare", "Zoho ZeptoMail",
                     "It never receives an applicant’s name", "Delivery records of emails we send",
                     "Your request to stop application alerts and listing reminders",
                     "Backup copies of our database", "Up to 7 days. Anything we delete"):
            self.assertIn(fact, text)
        with self.app.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 0)

    def test_job_details_are_not_shared_through_caches(self):
        response = self.client.get(f"/api/jobs/{self.gated}")
        self.assertEqual(response.headers["Cache-Control"], "private, no-store")


    def test_logs_once_whether_the_visitor_country_header_arrives(self):
        import utils.application_policy as policy
        policy._HEADER_SEEN.clear()
        with self.assertLogs(self.app.logger, "WARNING") as logged:
            for headers in ({}, {}, {"CF-IPCountry": "US"}, {"CF-IPCountry": "DE"}, {"CF-IPCountry": "XX"}):
                self.client.get(f"/api/jobs/{self.gated}", headers=headers)
        notes = [r.getMessage() for r in logged.records if "Visitor country header" in r.getMessage()]
        self.assertEqual([n.split(" on ")[0] for n in notes], ["Visitor country header missing", "Visitor country header present"])
        self.assertFalse(any("US" in n or "DE" in n for n in notes))


if __name__ == "__main__":
    unittest.main()
