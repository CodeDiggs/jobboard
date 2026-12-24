from datetime import datetime, timezone
from io import BytesIO
import time
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from bs4 import BeautifulSoup
from click import ClickException

from agreed_client import agreed_client, ready_applicant
from app import create_app
from extensions import db
from models import JobDeadline, SourceRefresh
from utils import eeas_delegations as eeas
from utils.feed_common import PublisherHTTPError
from utils.import_jobs import refresh_source

SOURCE = "eeasgn"
PATH = "/delegations/guinea/funded-traineeship_en"
FORM = "/sites/default/files/2099/documents/application.docx"
TITLE = "Stage subventionné pour jeunes diplômés au sein de la Délégation de l’UE en République de Guinée"
CUTOFF = int(datetime(2099, 12, 21, tzinfo=timezone.utc).timestamp())
INDEX = (f'<h1>Vacancies</h1><div class="view-filterpage-vacancies"><div class="node--type-vacancy">'
         f'<h3 class="card-title"><a href="{PATH}">{TITLE}</a></h3><span class="vacancy new_opportunity"></span>'
         '<div class="field--name-field-category"><div class="field__item">Trainee</div></div></div></div>')
EMPTY = '<h1>Vacancies</h1><div class="view-filterpage-vacancies"><div class="view-empty">No vacancies</div></div>'
NOTICE = (f'<html><head><link rel="canonical" href="{eeas.HOST}{PATH}"></head><body class="page-node-123">'
          f'<article class="node--type-vacancy node--view-mode-full"><h1>{TITLE}</h1>'
          '<span class="vacancy new_opportunity"></span><div class="field--name-field-category"><div class="field__item">Trainee</div></div>'
          '<div class="field--name-field-text-teaser">Délai pour l’envoi des candidatures : 21/12/2099</div>'
          '<div class="field--name-field-text"><p>Stage au sein de la section politique à la Délégation de l’UE.</p>'
          '<p>Chaque stagiaire recevra une subvention mensuelle. Seuls les citoyens guinéens seront pris en compte.</p>'
          '<p>Veuillez envoyer votre candidature à <a href="mailto:guinea-recruitment-example-only@eeas.europa.eu">notre bureau</a>.</p>'
          f'<a href="{FORM}">Formulaire de candidature pour stage subventionné</a></div>'
          '<div class="field--name-field-deadline"><time datetime="2099-12-21T12:00:00Z">21.12.2099</time></div>'
          '</article></body></html>')


def html(text):
    return BeautifulSoup(text, "html.parser")


class GuineaTraineeshipTests(unittest.TestCase):
    def setUp(self):
        # The official mailbox is matched by digest; the fixture uses a made-up one.
        mailbox = patch.object(eeas, "GUINEA_MAILBOX", eeas.mailbox_digest("guinea-recruitment-example-only@eeas.europa.eu"))
        mailbox.start()
        self.addCleanup(mailbox.stop)

    def test_scope_eligibility_and_local_deadline(self):
        def read(notice, now=CUTOFF - 1):
            return eeas.detail(html(notice), "GN", eeas.HOST + PATH, now)

        job = read(NOTICE)
        self.assertEqual((job["country"], job["region"], job["expires_at"]), ("Guinea", "", CUTOFF))
        self.assertIn("citoyens guinéens", job["description"])
        self.assertEqual(read(NOTICE.replace("<p>Stage", "<p>Lieu du stage : Conakry.</p><p>Stage"))["region"], "Conakry")
        self.assertIsNone(read(NOTICE, CUTOFF))
        for before, after in (("République de Guinée", "République de Guinée-Bissau"),
                              ("<p>Stage", "<p>Lieu du stage : Dakar.</p><p>Stage"), ("<p>Stage", "<p>Offre retirée.</p><p>Stage"),
                              ("new_opportunity", "expired"), ("Trainee", "Local Agent"), ("21/12/2099", "20/12/2099"),
                              ("subvention mensuelle", "indemnité à confirmer"), ("citoyens guinéens", "employeurs guinéens"),
                              ("mailto:guinea-recruitment-", "mailto:guyana-recruitment-"), (FORM, "https://example.org/form.docx")):
            with self.subTest(after=after):
                self.assertIsNone(read(NOTICE.replace(before, after)))

    def test_rechecks_the_blank_application_document(self):
        with patch.object(eeas, "fetch_response") as get:
            response = get.return_value.__enter__.return_value
            word_document = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>{}</w:t></w:r></w:p></w:body></w:document>'
            form_text = "Candidature pour un stage. Citoyen(ne) du pays hôte."
            for contents, available in ((word_document.format(form_text), True), (word_document.format("Expired"), False),
                                        (word_document.format("Candidature pour un stage à l'étranger"), False),
                                        (f"<form>{form_text}</form>", False)):
                data = BytesIO()
                with ZipFile(data, "w") as doc:
                    doc.writestr("word/document.xml", contents)
                response.iter_content.return_value = [data.getvalue()]
                self.assertEqual(eeas.current_traineeship_form(eeas.HOST + FORM), available)
            response.iter_content.return_value = [b"<html>Document unavailable</html>"]
            self.assertFalse(eeas.current_traineeship_form(eeas.HOST + FORM))
            response.iter_content.return_value = [b"x" * (2 * 1024 * 1024 + 1)]
            self.assertFalse(eeas.current_traineeship_form(eeas.HOST + FORM))

    def test_withdrawal_expiry_and_restoration_through_the_public_api(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)

        def jobs():
            return client.get("/api/jobs?country=GN&page=1").json["jobs"]

        def check_directory(expected):
            row = next(c for c in client.get("/api/countries?view=directory").json if c["code"] == "GN")
            self.assertEqual((row["count"], row["available_collection"]), (expected, None))

        def pages(url):
            return html(INDEX if url == eeas.CATALOG[SOURCE]["site"] else NOTICE)

        def refresh():
            with app.app_context():
                refresh_source(SOURCE)

        with patch.object(eeas, "page", side_effect=pages) as get_page, \
                patch.object(eeas, "paced_read", side_effect=lambda url, reader: reader(url)), \
                patch.object(eeas, "current_traineeship_form", return_value=True) as form:
            refresh()
            opening, = jobs()
            with ready_applicant():
                detail = client.get(f"/api/jobs/{opening['id']}").json
            self.assertEqual(detail["apply_url"], eeas.HOST + PATH)
            form.assert_called_once_with(eeas.HOST + FORM)
            check_directory(1)
            form.side_effect = PublisherHTTPError("www.eeas.europa.eu", 503)
            with self.assertRaises(ClickException):
                refresh()
            self.assertEqual(jobs()[0]["id"], opening["id"])
            for status in (410, 302):
                form.side_effect = PublisherHTTPError("www.eeas.europa.eu", status)
                refresh()
                self.assertEqual(jobs(), [])
                check_directory(0)
                form.side_effect = None
                refresh()
                self.assertEqual(jobs()[0]["id"], opening["id"])
            with app.app_context():
                db.session.get(JobDeadline, opening["id"]).expires_at = int(time.time())
                db.session.commit()
            self.assertEqual(jobs(), [])
            refresh()
            with app.app_context():
                db.session.get(SourceRefresh, SOURCE).started_ns = time.time_ns() - 86401 * 1_000_000_000
                db.session.commit()
            check_directory(0)
            refresh()
            check_directory(1)
            get_page.side_effect = None
            get_page.return_value = html(EMPTY)
            refresh()
            check_directory(0)
