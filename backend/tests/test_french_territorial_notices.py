import json
import unittest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

import requests

from agreed_client import agreed_client, ready_applicant
from app import create_app
from extensions import db
from models import Job, JobOrigin
from utils import french_territorial_notices as notices

NOW = datetime(2026, 12, 3, 10, tzinfo=timezone.utc)
REF = "AGRI_2026-REF"
JOB = {"id": REF, "country": "Wallis and Futuna", "region": "Wallis et Futuna (986)", "locations": set()}


def response(html, code=200, headers=None):
    r = requests.Response()
    r.status_code = code
    r._content = html.encode("utf-8")
    r._content_consumed = True
    r.headers.update(headers or {})
    return r


def notice(ref=REF, dept="986", deadline="13/12/2026", apply="https://recrutement.agriculture.gouv.fr/poste"):
    data = {"@type": "JobPosting", "title": "Publication mise à jour", "jobLocation": {"address": {"addressLocality": f"District ({dept}), France"}}}
    return f'''<main><p class="number">Réf. Référence : {ref}</p><p>Date limite de candidature : {deadline}</p>
        <script type="application/ld+json">{json.dumps(data)}</script>
        <a href="{apply}">Postuler sur le site employeur</a></main>'''


class TerritorialNoticeTests(unittest.TestCase):
    def check(self, reply, job=JOB):
        session = MagicMock()
        session.get.return_value = reply
        return notices.check_notice(session, job, "986", NOW)

    def test_live_notice_requires_matching_reference_workplace_and_application(self):
        for apply in ("https://recrutement.agriculture.gouv.fr/poste", "mailto:jobs@example.org?subject=job"):
            valid = self.check(response(notice(apply=apply)))
            self.assertEqual(valid["title"], "Publication mise à jour")
            self.assertEqual(valid["apply_url"], f"{notices.PORTAL}/offre-emploi/{REF}/")
            self.assertEqual(valid["expires_at"], int(NOW.timestamp()) + 48 * 3600)
        for html in (notice(ref="ANOTHER"), notice(dept="975"), notice(apply=""), notice(apply="mailto:https://example.org")):
            self.assertIsNone(self.check(response(html)))
        short = self.check(response(notice(deadline="04/12/2026")))
        self.assertEqual(short["expires_at"], int(datetime(2026, 12, 4, tzinfo=ZoneInfo("Pacific/Wallis")).timestamp()))

    def test_distinguishes_withdrawal_from_unknown_reference_and_publisher_error(self):
        self.assertTrue(self.check(response("", 302, {"Location": "/offre-depubliee/"}))["withdrawn"])
        self.assertTrue(self.check(response(notice(deadline="02/12/2026")))["withdrawn"])
        self.assertIsNone(self.check(response("", 404)))
        self.assertIsNone(self.check(response(notice()), dict(JOB, id="../wrong")))
        with self.assertRaises(requests.HTTPError):
            self.check(response("", 429))

    def test_bulk_refresh_leaves_unchecked_references_and_limits_provider_requests(self):
        jobs = {str(n): dict(JOB, id=str(n)) for n in range(12)}
        jobs["mainland"] = dict(JOB, country="France")
        jobs["multi"] = dict(JOB, locations={("France", "Paris (75)")})
        def status(session, job, code, now):
            if job["id"] == "11":
                return {"withdrawn": True}
            return {"apply_url": "https://choisirleservicepublic.gouv.fr/offre-emploi/" + job["id"] + "/", "expires_at": 900}
        with patch.object(notices, "check_notice", side_effect=status) as calls:
            notices.verify_territorial_links(jobs, NOW)
        self.assertEqual(calls.call_count, 4)
        self.assertNotIn("11", jobs)
        self.assertEqual({j["id"] for j in jobs.values() if "apply_url" in j}, {"10", "9", "8"})
        with patch.object(notices, "check_notice", return_value=None) as calls:
            notices.verify_territorial_links(jobs, NOW)
        self.assertEqual(calls.call_count, notices.MAX_ATTEMPTS)

    def test_country_page_offers_the_verified_original_to_signed_out_visitors(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        with app.app_context():
            original = "https://choisirleservicepublic.gouv.fr/offre-emploi/" + REF + "/"
            linked = Job(title="Agriculture", country=JOB["country"], region=JOB["region"], apply_url=original,
                         origin=JobOrigin(source="choisirpublic", external_id=REF))
            fallback = Job(title="Reference only", country=JOB["country"], region=JOB["region"],
                           origin=JobOrigin(source="choisirpublic", external_id="pending"))
            db.session.add_all([linked, fallback])
            db.session.commit()
            client = agreed_client(app)
            listing = client.get("/api/jobs?country=WF&page=1&page_size=1").get_json()
            self.assertEqual(listing["jobs"][0]["id"], linked.id)
            self.assertIsNone(client.get(f"/api/jobs/{linked.id}").get_json()["apply_url"])
            with ready_applicant():
                detail = client.get(f"/api/jobs/{linked.id}").get_json()
            self.assertEqual((detail["application_method"], detail["apply_url"]), ("publisher", original))


class TerritoryWithoutDepartmentCodeTests(unittest.TestCase):
    def test_postal_codes_and_names_find_the_territory(self):
        cases = {
            "Mata-Utu 98600 Wallis-et-Futuna": "986", "Wallis et Futuna": "986", "98620 Sigave": "986",
            "Gustavia 97133": "977", "97133 Saint-Barthélemy, Guadeloupe": "977", "Saint-Barthélemy": "977",
            "Collectivité de Saint-Martin": "978", "Marigot 97150": "978", "97500 Saint-Pierre": "975",
            "Mamoudzou 97600": "976", "Papeete 98714 Polynésie française": "987", "Nouméa 98800": "988",
            "Saint-Denis 97400 La Réunion": "974", "Cayenne, Guyane": "973", "Pointe-à-Pitre 97110": "971",
        }
        for text, code in cases.items():
            with self.subTest(text=text):
                self.assertEqual(notices.territory_code(text), code)

    def test_mainland_and_unclear_places_stay_out(self):
        for text in ("Saint-Martin-d'Hères 38400", "Saint-Barthélemy-d'Anjou", "Saint-Martin-de-Ré",
                     "Saint-Barthélemy, Isère", "Paris 75015", "Monaco 98000", "Saint-Denis 93200",
                     "Saint-Denis", "Paris (75)", "Wallis et Futuna (75)", "98600 Paris 75015",
                     "Guadeloupe et Martinique", "Mata-Utu", "", None):
            with self.subTest(text=text):
                self.assertIsNone(notices.territory_code(text))

    def test_notice_check_accepts_a_postal_address_for_the_same_territory_only(self):
        def page(locality, postal):
            data = {"@type": "JobPosting", "title": "Conseiller", "jobLocation": {"address": {"addressLocality": locality, "postalCode": postal}}}
            return f'''<main><p class="number">Réf. Référence : {REF}</p>
                <script type="application/ld+json">{json.dumps(data)}</script>
                <a href="mailto:jobs@example.org">Postuler par mail</a></main>'''
        session = MagicMock()
        session.get.return_value = response(page("Mata-Utu", "98600"))
        self.assertEqual(notices.check_notice(session, JOB, "986", NOW)["title"], "Conseiller")
        for locality, postal in (("Gustavia", "97133"), ("Paris", "75015"), ("Mata-Utu", "")):
            session.get.return_value = response(page(locality, postal))
            self.assertIsNone(notices.check_notice(session, JOB, "986", NOW))


class FrenchExportPlacementTests(unittest.TestCase):
    def test_export_places_uncoded_territorial_rows_and_still_skips_unknown_places(self):
        from utils import public_datasets
        day = datetime.now(ZoneInfo("Europe/Paris")).date().strftime("%d/%m/%Y")
        def row(ref, place):
            return {"Référence": ref, "Intitulé du poste": "Agent " + ref, "Localisation du poste": place,
                    "Statut du poste": "Vacant", public_datasets.FR_START: day, public_datasets.FR_END: day,
                    "Employeur": "État"}
        rows = [row("WF", "Mata-Utu 98600 Wallis-et-Futuna"), row("BL", "Saint-Barthélemy"),
                row("CODED", "Wallis et Futuna (986)"), row("PARIS", "Paris (75)"),
                row("HERES", "Saint-Martin-d'Hères 38400"), row("ABROAD", "Ambassade de France à Rabat"),
                row("MONACO", "Monaco 98000")]
        with patch.object(public_datasets, "french_resource", return_value=("u", 1, NOW.date())), \
                patch.object(public_datasets, "french_rows", return_value=rows), \
                patch.object(public_datasets, "verify_territorial_links"):
            jobs = {job["id"]: job["country"] for job in public_datasets.fetch_france()}
        self.assertEqual(jobs, {"WF": "Wallis and Futuna", "BL": "Saint Barthélemy",
                                "CODED": "Wallis and Futuna", "PARIS": "France"})
