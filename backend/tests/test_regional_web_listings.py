import json
import time
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from agreed_client import agreed_client, ready_applicant
from app import create_app
from extensions import db
from models import SolidOffer, SolidPlace, SourceRefresh
from utils import karriere_nrw as nrw, solid_jobs as solid
from utils.import_jobs import publish_snapshot
from utils.listing_version import listing_version
from utils.polish_workplaces import registered_workplace
from utils.source_policy import authorized


def response(payload):
    result = MagicMock(status_code=200)
    result.__enter__.return_value = result
    result.json.return_value = payload
    return result


class RegionalListingsTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = agreed_client(self.app)
        self.key = str(uuid4())
        self.link = "https://solid.jobs/o/testoffer/ijoboard"
        self.row = dict(key=self.key, title="Engineer <onsite>", company="Employer", link=self.link,
                        starts=int(time.time()) - 30, ends=int(time.time()) + 3600, signature="first")

    def test_nrw_page_completeness_deadlines_attribution_and_guest_link(self):
        item = dict(uuid=self.key, published="2001-01-01", deadline="2099-12-01", jobtype="apprenticeship",
                    title="Apprenticeship", contracting_authority="Stadt Köln", authority="", location="Köln")
        expired = dict(item, uuid=str(uuid4()), deadline="2001-03-01")
        pages = [response(dict(count=2, pages=2, items=[r])) for r in (item, expired)]
        with patch.object(nrw.requests, "Session") as factory:
            get = factory.return_value.__enter__.return_value.get
            get.side_effect = pages
            rows = list(nrw.fetch_karriere_nrw())
            self.assertEqual([r["id"] for r in rows], [self.key])
            get.side_effect = [pages[0], pages[0]]
            with self.assertRaisesRegex(ValueError, "repeated"):
                list(nrw.fetch_karriere_nrw())
        with self.app.app_context():
            publish_snapshot("karrierenrw", rows, 1)
        job, = self.client.get("/api/jobs", query_string={"country":"DE", "region":nrw.REGION}).json
        self.assertEqual((job["region"], job["apply_url"], job["application_method"]), (nrw.REGION, None, "publisher"))
        with ready_applicant():
            self.assertEqual(self.client.get(f"/api/jobs/{job['id']}").json["apply_url"], nrw.NOTICE + self.key)
        self.assertIn("Open.NRW", job["credit"])
        self.assertEqual(job["terms_url"], "https://www.govdata.de/dl-de/by-2-0")

    def test_solid_divisions_dedupe_and_exclude_remote_and_expired(self):
        job = dict(jobOfferKey=self.key, isRemote=False, title="Engineer", company="Employer", locations=["Wrocław"],
                   validFrom="2001-01-01T00:00:00+01:00", validTo="2099-12-01T00:00:00+01:00",
                   url=self.link, updatedAt="2026-11-30T00:00:00+01:00")
        remote = dict(job, jobOfferKey=str(uuid4()), isRemote=True)
        expired = dict(job, jobOfferKey=str(uuid4()), validTo=job["validFrom"])
        rows = [job, remote, expired]
        session = MagicMock()
        session.get.return_value = response(dict(pageIndex=0, totalPages=1, totalCount=len(rows), jobs=rows))
        self.assertEqual(list(solid.inventory(session)), [self.key])
        self.assertEqual(session.get.call_count, len(solid.DIVISIONS))

    def test_workplaces_require_original_country_and_notice_id(self):
        url = "https://solid.jobs/offer/12/engineer"
        places = [{"address": {"addressCountry": c, "addressLocality": p}} for c,p in
                  [("DE", "Berlin"), ("PL", "Kraków"), ("PL", "Kraków"), ("CZ", "Praga"), ("PL", "Rotterdam")]]
        job = {"@type":"JobPosting", "identifier":{"value":"12"}, "jobLocation":places}
        def markup(data):
            return '<script type="application/ld+json">' + json.dumps(data) + '</script>'
        self.assertEqual(solid.polish_places(markup(job), url), ["Kraków"])
        self.assertEqual(solid.polish_places(markup(dict(job, jobLocationType="TELECOMMUTE")), url), [])
        self.assertEqual(solid.polish_places(markup(job), url.replace("/12/", "/13/")), [])
        self.assertFalse(solid.offer_link("https://solid.jobs.example.org/offer/12/engineer"))

    def test_city_labels_and_recruiter_offices_need_workplace_evidence(self):
        for label in ("Pass", "Sosnowiec 41-200", "okolice Poznania", "Przylep, Zielona Góra"):
            self.assertTrue(registered_workplace(label), label)
        for label in ("Rotterdam", "Kraków, Rotterdam", "War", "Polska"):
            self.assertFalse(registered_workplace(label), label)
        def offer(company, description):
            return dict(jobOfferKey=str(uuid4()), title="Technician", company=company, description=description,
                        isRemote=False, locations=["Kraków"], validFrom="2001-01-01T00:00:00+01:00",
                        validTo="2099-12-01T00:00:00+01:00", updatedAt="2026-11-30T01:00:00+01:00", url=self.link)
        abroad = offer("Recruitment office", "Praca w Holandii w miejscowości Rotterdam.")
        unclear = offer("Recruitment office", "Zakres obowiązków: obsługa maszyn.")
        local = offer("Recruitment office", "Miejsce pracy: Kraków. Kontakt z klientami w Niemczech.")
        foreign_client = offer("Software company", "Współpraca z klientem z Belgii.")
        fixed_term = offer("H2B Group", "Lokalizacja: Niemcy, okolice Hamburga.")
        accommodation = offer("Agency", "Praca zmianowa oraz ubezpieczenie na terenie Holandii.")
        jobs = [unclear, local, foreign_client, abroad, fixed_term, accommodation]
        session = MagicMock()
        session.get.return_value = response(dict(pageIndex=0,totalPages=1,totalCount=len(jobs),jobs=jobs))
        self.assertEqual(set(solid.inventory(session)), {local["jobOfferKey"], foreign_client["jobOfferKey"]})

    def test_old_workplaces_are_hidden_until_an_independent_location_review(self):
        with self.app.app_context():
            job = SolidOffer(**self.row, checked=int(time.time()))
            job.places.extend([SolidPlace(city="Rotterdam"), SolidPlace(city="Poznań")])
            db.session.add_all([job, SourceRefresh(source=solid.SOURCE, started_ns=time.time_ns())])
            db.session.commit()
            self.assertEqual(solid.country_count(), 0)
            solid.reconcile({self.key:self.row})
            self.assertEqual(solid.country_count(), 1)
            self.assertEqual(solid.country_count("Rotterdam"), 0)
            self.assertEqual(solid.country_count("Poznań"), 1)

    def test_website_offers_visible_only_in_html_and_withdrawals_survive_refresh(self):
        with self.app.app_context():
            solid.reconcile({self.key:self.row})
            job = db.session.get(SolidOffer, self.key)
            job.places.extend([SolidPlace(city="Warszawa"), SolidPlace(city="Poznań")])
            job.checked = int(time.time())
            db.session.commit()
        html = self.client.get("/boards/poland/solid-jobs", query_string={"region":"Poznań"})
        self.assertEqual(html.mimetype, "text/html")
        self.assertIn(b"Engineer &lt;onsite&gt;", html.data)
        self.assertIn(self.link.encode(), html.data)
        self.assertNotIn(self.link.encode(), self.client.get("/boards/poland/solid-jobs?region=Berlin").data)
        self.assertIn("Poznań", self.client.get("/api/regions?country=PL").json)
        self.assertEqual(next(r["count"] for r in self.client.get("/api/countries?view=directory").json if r["code"]=="PL"), 1)
        self.assertFalse(authorized(solid.SOURCE))
        for url in ("/api/jobs?country=PL", "/api/aggregate/all?country=PL", "/api/jobs"):
            self.assertNotIn(b"Engineer", self.client.get(url).data)
        self.assertEqual(self.client.get("/api/collections/solidjobs/download").status_code, 404)
        with self.app.app_context():
            solid.reconcile({self.key:dict(self.row, signature="edited")})
            self.assertEqual(solid.country_count(), 0)
            solid.reconcile({})
            self.assertIsNone(db.session.get(SolidOffer, self.key))

    def test_pending_workplaces_are_distinct_from_published_and_signal_completion(self):
        url = "/boards/poland/solid-jobs"
        with self.app.app_context():
            solid.reconcile({self.key: self.row})
            version = listing_version()
            self.assertIn(b"Checking workplace locations for 1 more offer.", self.client.get(url).data)
            self.assertNotIn(b"Checking workplace", self.client.get(url + "?region=Warszawa").data)
            self.assertEqual(solid.country_count(), 0)
            with patch.object(solid, "verify_offer", return_value=[]), patch.object(solid.time, "sleep"):
                self.assertTrue(solid.verify_batch(MagicMock()))
            self.assertNotEqual(listing_version(), version)
            self.assertNotIn(b"Checking workplace", self.client.get(url).data)
            self.assertEqual(solid.country_count(), 0)
