"""Signed-out visitors see an excerpt of a job without contact details; any account sees the full job.

John, Dec 25, 2026: cards show the title, the location and the start of the description, fading out; opening a
job asks the visitor to log in or create an account. Where job seeker signup is closed, the visitor gets a note
and a link to the original posting instead.
"""
import time
import unittest

import test_apply_gate
from extensions import db
from models import Job, JobDeadline, JobOrigin, Placement, User
from utils.job_preview import EXCERPT_CHARS, excerpt

CONTACT = ("Warehouse work in Stockholm with forklift training. Questions: jobb@lager.example or call "
           "+46 8 123 456 78, www.lager.example/jobb. Salary SEK 28,000 - 32,000 a month for 2027-2028. ") + "More text. " * 60


class ExcerptTests(unittest.TestCase):
    def test_contact_details_are_removed_and_amounts_kept(self):
        text = excerpt(CONTACT)
        for secret in ("@", "lager.example", "123 456", "+46"):
            self.assertNotIn(secret, text)
        self.assertIn("SEK 28,000 - 32,000", text)
        self.assertIn("2027-2028", text)
        self.assertLessEqual(len(text), EXCERPT_CHARS + 1)
        self.assertTrue(text.endswith("…"))

    def test_obfuscated_addresses_and_bare_numbers(self):
        self.assertEqual(excerpt("Email hr [at] osce [dot] org or phone 0912 345 678. Ref 2026/123."), "Email or. Ref 2026/123.")
        self.assertEqual(excerpt(""), "")


class SignedOutDetailTests(unittest.TestCase):
    register = test_apply_gate.ApplyGateTests.register
    seeker = test_apply_gate.ApplyGateTests.seeker

    def setUp(self):
        test_apply_gate.ApplyGateTests.setUp(self)
        with self.app.app_context():
            job = db.session.get(Job, self.gated)
            job.description = CONTACT
            open_source = Job(title="Teacher", country="Moldova", region="Chișinău", description=CONTACT,
                              apply_url="https://cariere.example/1",
                              origin=JobOrigin(source="carieremd", external_id="md", active=True))
            db.session.add(open_source)
            db.session.commit()
            self.open = open_source.id

    def test_guests_get_only_the_excerpt_and_the_public_credit(self):
        guest = self.client.get(f"/api/jobs/{self.gated}").json
        self.assertEqual(guest["details_gate"], "account")
        self.assertEqual(guest["description"], excerpt(CONTACT))
        self.assertIsNone(guest["apply_url"])
        self.assertNotIn("original_url", guest)
        self.assertTrue(guest["source_url"] and guest["credit"])
        # The whole-array feed and the card summaries carry no more than the excerpt either.
        feed = next(j for j in self.client.get("/api/jobs").json if j["id"] == self.gated)
        self.assertEqual((feed["description"], feed["apply_url"], feed["details_gate"]), (excerpt(CONTACT), None, "account"))
        card = next(j for j in self.client.get("/api/jobs?page=1").json["jobs"] if j["id"] == self.gated)
        self.assertEqual(card["excerpt"], excerpt(CONTACT))
        self.assertNotIn("description", card)
        # A forged token is still a guest.
        forged = self.client.get(f"/api/jobs/{self.gated}", headers={"Authorization": "Bearer forged"}).json
        self.assertEqual(forged["description"], excerpt(CONTACT))

    def test_any_account_reads_the_full_job(self):
        seeker = self.seeker()
        full = self.client.get(f"/api/jobs/{self.gated}", headers=seeker).json
        self.assertEqual(full["description"], CONTACT)
        self.assertNotIn("details_gate", full)
        employer = {"Authorization": "Bearer " + self.register("hire@example.invalid", "employer").json["access_token"]}
        full = self.client.get(f"/api/jobs/{self.gated}", headers=employer).json
        self.assertEqual(full["description"], CONTACT)
        self.assertIsNone(full["apply_url"])  # Applying still needs a job seeker account with a résumé.

    def test_sources_without_reuse_terms_for_excerpts_stay_open(self):
        guest = self.client.get(f"/api/jobs/{self.open}").json
        self.assertEqual(guest["description"], CONTACT)
        self.assertNotIn("details_gate", guest)

    def test_closed_regions_get_the_original_posting_and_employer_listings_a_note_only(self):
        here = {"CF-IPCountry": "VN"}
        detail = self.client.get(f"/api/jobs/{self.gated}", headers=here).json
        self.assertEqual((detail["details_gate"], detail["original_url"], detail["description"]),
                         ("signup_closed", "https://arbetsformedlingen.example/apply/1", excerpt(CONTACT)))
        with self.app.app_context():
            owner = User(email="owner@example.invalid", role="employer", password="x")
            db.session.add(owner)
            db.session.flush()
            now = int(time.time())
            listing = Job(title="Summer staff", country="United States", region="Montana", description=CONTACT,
                          deadline=JobDeadline(expires_at=now + 86400))
            db.session.add(listing)
            db.session.flush()
            db.session.add(Placement(id="preview-order", owner_id=owner.id, job_id=listing.id, plan="standard", status="active",
                                     title="Summer staff", company="Ranch", country="US", region="Montana", created_at=now,
                                     description=CONTACT, amount=2900, days=30, starts_at=now - 60, ends_at=now + 86400))
            db.session.commit()
            placement_job = listing.id
        guest = self.client.get(f"/api/jobs/{placement_job}").json
        self.assertEqual((guest["details_gate"], guest["description"]), ("account", excerpt(CONTACT)))
        closed = self.client.get(f"/api/jobs/{placement_job}", headers=here).json
        self.assertEqual(closed["details_gate"], "signup_closed")
        self.assertNotIn("original_url", closed)


if __name__ == "__main__":
    unittest.main()
