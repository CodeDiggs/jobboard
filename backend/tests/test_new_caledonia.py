import time
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from bs4 import BeautifulSoup
from click import ClickException

from agreed_client import agreed_client, ready_applicant
from app import create_app
from extensions import db
from models import SourceRefresh
from utils import new_caledonia as nc
from utils.feed_common import PublisherHTTPError, PublisherRateLimit
from utils.import_jobs import refresh_source

SOURCE = "drhfpnc"
KEY = "a" * 32
PDF = nc.NOTICES + "avp_12345-c1.pdf"
FORM_TEXT = "Fiche de renseignements. Poste sur lequel vous candidatez."


def notice(day):
    row = {"id": 12345, "numero": "26-12345/MPRH", "libelleposte": "Archiviste", "libellecollectivite": "Nouvelle-Calédonie",
           "acronymedirection": "DRHFPNC", "lieutravail": "Nouméa", "statut": "PUBLIE", "communique": 0,
           "datemiseenligne": (day - timedelta(days=7)).isoformat(), "datecloture": day.isoformat(),
           "url_pdf": {"id": KEY, "url": nc.API + "/files/" + KEY, "filename": "Avp-12345-c1.pdf"}}
    portal = f'''<div id="avp-list"><table><tr><th>Date de clôture</th></tr></table>
        <table><tr><th>Date de clôture</th></tr>
        <tr class="items-row" data-pdf="12345-c1"><td class="col-intitule">Archiviste</td><td class="col-direction">DRHFPNC</td>
        <td class="col-employeur">GNC NC</td><td class="col-dateCloture">{day:%d/%m/%Y}</td></tr></table></div><a href="{nc.FORM}">Formulaire</a>'''
    doc = (f"Archiviste Référence : 26-12345/MPRH du 1 décembre. Lieu de travail : Nouméa Date de dépôt "
           f"Date limite de candidature : vendredi {day.day} {nc.MONTHS[day.month - 1]} {day.year} "
           "POUR RÉPONDRE À CETTE OFFRE - mail : recrutement-example-only@drhfpnc.invalid. CV et fiche de renseignements.")
    return row, portal, doc


class NewCaledoniaTests(unittest.TestCase):
    def setUp(self):
        # The official mailbox is matched by digest; the fixture uses a made-up one.
        mailbox = patch.object(nc, "MAILBOX", nc.mailbox_digest("recrutement-example-only@drhfpnc.invalid"))
        mailbox.start()
        self.addCleanup(mailbox.stop)

    def test_requires_workplace_matching_notice_date_and_application_section(self):
        now = datetime(2026, 12, 15, tzinfo=nc.ZONE)
        row, portal, doc = notice((now + timedelta(days=3)).date())
        original = BeautifulSoup(portal, "html.parser").select_one("tr.items-row")
        originals = {"Avp-12345-c1.pdf": original}

        def check(candidate, at=now):
            return nc.verified_job(candidate, originals, at)

        with patch.object(nc, "active_document", return_value=doc) as content:
            self.assertEqual(check(row)["expires_at"], int(datetime(2026, 12, 18, tzinfo=nc.ZONE).timestamp()))
            self.assertIsNone(check(row, datetime(2026, 12, 18, tzinfo=nc.ZONE)))
            for changes in ({"lieutravail": "Paris"}, {"statut": "CLOS"}, {"communique": 1}, {"acronymedirection": "OTHER"},
                            {"url_pdf": dict(row["url_pdf"], url="https://example.org/file")}, {"numero": "26-76543"}):
                self.assertIsNone(check(dict(row, **changes)))
            for old, new in (("Lieu de travail : Nouméa", "Adresse postale : Nouméa"), ("18 décembre", "17 décembre"),
                             ("POUR RÉPONDRE À CETTE OFFRE", "CONTACT"), ("26-12345", "26-76543"),
                             ("recrutement-example-only@drhfpnc.invalid", "information@example.org")):
                content.return_value = doc.replace(old, new)
                self.assertIsNone(check(row))

    def test_incomplete_inventory_and_document_failures(self):
        row, _, _ = notice(datetime.now(nc.ZONE).date())
        with patch.object(nc, "fetch_response") as get:
            reply = get.return_value.__enter__.return_value
            for total, rows in ((2, [row]), (2, [row, row]), (1, [])):
                reply.json.return_value = {"total_count": total, "results": rows}
                with self.assertRaises(ValueError):
                    list(nc.published_rows())
        with patch.object(nc, "pdf_text") as read:
            for error in (PublisherHTTPError("data.gouv.nc", 410), ValueError("Publisher did not return a vacancy PDF")):
                read.side_effect = error
                self.assertEqual(nc.active_document(PDF), "")
            for error in (PublisherHTTPError("data.gouv.nc", 503), PublisherRateLimit("data.gouv.nc", 60)):
                read.side_effect = error
                with self.assertRaises(type(error)):
                    nc.active_document(PDF)

    def test_indexed_lifecycle_and_applicant_route(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        row, html, doc = notice((datetime.now(nc.ZONE) + timedelta(days=4)).date())
        meta = {"dataset_id": nc.DATASET, "metas": {"default": {"license": "Licence Ouverte v2.0", "modified": "2026-12-12T08:12:20+00:00"}}}

        def refresh():
            with app.app_context():
                refresh_source(SOURCE)

        def count():
            return next(r["count"] for r in client.get("/api/countries?view=directory").json if r["code"] == "NC")

        def details():
            job, = client.get("/api/jobs?country=NC&page=1").json["jobs"]
            return client.get(f"/api/jobs/{job['id']}").json

        with (patch.object(nc, "fetch_response") as get, patch.object(nc, "page") as portal,
              patch.object(nc, "published_rows", return_value=[row]) as rows,
              patch.object(nc, "active_document") as document):
            get.return_value.__enter__.return_value.json.return_value = meta
            portal.return_value = BeautifulSoup(html, "html.parser")
            document.side_effect = lambda url: FORM_TEXT if url == nc.FORM else doc
            refresh()
            with ready_applicant():
                original = details()
            self.assertEqual((original["application_method"], original["source_date"], original["apply_url"]), ("publisher", "2026-12-12", PDF))
            document.side_effect = PublisherHTTPError("data.gouv.nc", 503)
            with self.assertRaises(ClickException):
                refresh()
            self.assertEqual(count(), 1)
            with app.app_context():
                db.session.get(SourceRefresh, SOURCE).started_ns = time.time_ns() - 86401 * 1_000_000_000
                db.session.commit()
            self.assertEqual(count(), 0)
            document.side_effect = lambda url: FORM_TEXT if url == nc.FORM else doc
            refresh()
            self.assertEqual(details()["id"], original["id"])
            portal.return_value.select_one("tr.items-row").decompose()
            refresh()
            self.assertEqual(count(), 0)
            portal.return_value = BeautifulSoup(html, "html.parser")
            refresh()
            self.assertEqual(count(), 1)
            document.side_effect = lambda url: "" if url == nc.FORM else doc
            refresh()
            self.assertEqual(count(), 0)
            rows.return_value = []
            refresh()
            self.assertEqual(count(), 0)
            rows.return_value = [row]
            document.side_effect = lambda url: FORM_TEXT if url == nc.FORM else doc
            refresh()
            meta["metas"]["default"]["license"] = "Restricted"
            refresh()
            self.assertEqual(count(), 0)
