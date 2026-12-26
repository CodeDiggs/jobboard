"""Signed-out visitors see an excerpt of a job without contact details; any account sees the full job.

John, Dec 25, 2026: cards show the title, the location and the start of the description, fading out; opening a
job asks the visitor to log in or create an account. Where job seeker signup is closed, the visitor gets a note
and a link to the original posting instead.
"""
import time
import unittest

import test_apply_gate
from extensions import db
from models import Job, JobDeadline, JobOrigin, Placement, SourceRefresh, User
from utils.job_preview import EXCERPT_CHARS, excerpt, excerpt_language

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

    def test_pay_dates_and_references_stay_in_the_largest_markets(self):
        # Methodology, Dec 25: Czech pay ranges and Vietnamese amounts were being removed as phone numbers.
        cases = {
            "Mzda 37 000 - 45 000 Kč měsíčně, nástup 1. 2. 2027.": "Mzda 37 000 - 45 000 Kč měsíčně, nástup 1. 2. 2027.",
            "Mzda od 32 000 Kč. Kontakt: 603 123 456, p. Novák.": "Mzda od 32 000 Kč. Kontakt: p. Novák.",
            "Informace: tel. 950 123 456 nebo +420 950 123 457.": "Informace",
            "Č.j. MPSV-2026/12345, pracovní doba 7:00 - 15:30, 37,5 hod týdně.":
                "Č.j. MPSV-2026/12345, pracovní doba 7:00 - 15:30, 37,5 hod týdně.",
            "Volejte 775 123 456. Mzdové rozpětí 25000 - 30000 Kč.": "Mzdové rozpětí 25000 - 30000 Kč.",
            "Doba určitá do 31. 12. 2027. Volná místa: 2.": "Doba určitá do 31. 12. 2027. Volná místa: 2.",
            "Lương 150.000.000 VND/năm. SĐT: 0912 345 678. Hotline 0912.345.678.": "Lương 150.000.000 VND/năm.",
            "Mức lương 8 - 12 triệu. Liên hệ 0987654321.": "Mức lương 8 - 12 triệu. Liên hệ.",
            "月給 250,000円. TEL 03-1234-5678. 2027年4月入社.": "月給 250,000円. 2027年4月入社.",
            "Salary $45,000 - $55,000 a year. Call (555) 123-4567 or 555-123-4567.": "Salary $45,000 - $55,000 a year.",
            "Lön 28 000 kr per månad. Ring 08-123 456 78 för frågor. Mer.": "Lön 28 000 kr per månad. För frågor. Mer.",
            "0912345678 liên hệ ngay.": "Liên hệ ngay.",
            "Lön 28 000 kr per månad. Ring 08-123 456 78. Tillträde 2027-01-15.":
                "Lön 28 000 kr per månad. Tillträde 2027-01-15.",
            "£30,000 per annum. Phone 020 7946 0958. Closing 15/01/2027.": "£30,000 per annum. Closing 15/01/2027.",
            "Tel. 030 12345678. Gehalt 4.200 € brutto. Bewerbung bis 31.01.2027.":
                "Gehalt 4.200 € brutto. Bewerbung bis 31.01.2027.",
            "Wynagrodzenie 6 500 - 8 000 zł brutto. Tel. 600 700 800.": "Wynagrodzenie 6 500 - 8 000 zł brutto.",
            "Contact 6123 4567 (Singapore office). Pay SGD 4,500.": "Contact (Singapore office). Pay SGD 4,500.",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(excerpt(text), expected)

    def test_ambiguous_numbers_go(self):
        # Without a currency, a number shaped like a phone number is removed (John: contact details don't show).
        for text in ("Volejte 603.123.456 dnes.", "Staff 123 456 789 here.", "Budget 150.000.000."):
            with self.subTest(text=text):
                self.assertNotRegex(excerpt(text), r"\d")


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


class ExcerptLanguageTests(unittest.TestCase):
    """Excerpts are not machine-translated: they carry their language, or reviewed wording where it exists."""
    register = test_apply_gate.ApplyGateTests.register
    seeker = test_apply_gate.ApplyGateTests.seeker
    BODY = "Stage réservé aux citoyens guinéens. Une subvention mensuelle est prévue."

    def setUp(self):
        test_apply_gate.ApplyGateTests.setUp(self)
        with self.app.app_context():
            job = Job(title="Stage en Guinée", country="Guinea", region="Conakry", description=self.BODY,
                      apply_url="https://eeas.example/gn", origin=JobOrigin(source="eeasgn", external_id="gn", active=True),
                      deadline=JobDeadline(expires_at=int(time.time()) + 86400))
            db.session.add_all([job, SourceRefresh(source="eeasgn", started_ns=time.time_ns())])
            db.session.commit()
            self.stage = job.id

    def test_original_excerpts_carry_their_language(self):
        self.assertEqual(excerpt_language("Mzda 37 000 Kč měsíčně, práce na směny ve skladu v Praze.", "uradprace"), "cs")
        self.assertIsNone(excerpt_language(""))
        card = next(j for j in self.client.get("/api/jobs?page=1&country=GN").json["jobs"] if j["id"] == self.stage)
        self.assertEqual(card["excerpt_language"], "fr")
        guest = self.client.get(f"/api/jobs/{self.stage}").json
        self.assertEqual((guest["details_gate"], guest["excerpt_language"]), ("account", "fr"))

    def test_reviewed_wording_is_used_for_excerpts(self):
        card = next(j for j in self.client.get("/api/jobs?page=1&country=GN&lang=en").json["jobs"] if j["id"] == self.stage)
        self.assertIn("only to Guinean citizens", card["translation"]["fields"]["excerpt"])
        guest = self.client.get(f"/api/jobs/{self.stage}?lang=en").json
        self.assertEqual(guest["description"], excerpt(self.BODY))
        self.assertIn("only to Guinean citizens", guest["translation"]["fields"]["description"])
        self.assertNotIn("original_description_ranges", guest["translation"])
