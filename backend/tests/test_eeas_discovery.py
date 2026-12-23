import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from app import create_app
from extensions import db
from models import EeasOffice
from utils import eeas_delegations as eeas

SOURCE = "eeasdelegations"


def soup(markup):
    return BeautifulSoup(markup, "html.parser")


def card(path, category="Local Agent", status="new_opportunity"):
    return (f'<div class="node--type-vacancy"><h3 class="card-title"><a href="{path}">Post</a></h3>'
            f'<span class="vacancy {status}"></span>'
            f'<div class="field--name-field-category"><div class="field__item">{category}</div></div></div>')


def index(*cards, pager=""):
    body = "".join(cards) or '<div class="view-empty"></div>'
    return soup(f'<h1>Vacancies</h1><div class="view-filterpage-vacancies">{body}{pager}</div>')


def notice(path, node, *, title, category="Local Agent", location="", text="", deadline="08.01.2027", site=193):
    url = eeas.HOST + path
    day, month, year = deadline.split(".")
    place = (f'<div class="field--name-field-location-text"><div class="field__item">{location}</div></div>'
             if location else "")
    return soup(f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-{node}">'
                '<article class="node--type-vacancy node--view-mode-full"><span class="vacancy new_opportunity"></span>'
                f'<h1>{title}</h1><div class="field--name-field-category"><div class="field__item">{category}</div></div>'
                f'{place}<div class="field--name-field-deadline"><time datetime="{year}-{month}-{day}T12:00:00Z">{deadline}</time></div>'
                f'<p>{text}</p></article><a href="/vacancies/site/{site}_en?s={site}">More</a></body></html>')


PARAGUAY = "/delegations/paraguay/secretary_en"
PARAGUAY_NOTICE = dict(title="Secretary in the Political Section",
                       text="The EU Delegation to Paraguay in Asunción works with the Member States.")
LAOS = "/delegations/lao-pdr/trainee_en"
LAOS_NOTICE = dict(title="Funded traineeship for young graduates at the EU Delegation to Lao PDR", category="Trainee",
                   location="Laos", deadline="22.01.2027", site=183,
                   text="Each selected trainee will receive a monthly grant to cover living expenses.")


class EeasDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        context = self.app.app_context()
        context.push()
        self.addCleanup(context.pop)
        seeds = patch.dict(eeas.CATALOG[SOURCE], {"eeas_seed_sites": {}})
        seeds.start()
        self.addCleanup(seeds.stop)

    def test_generic_rules_place_a_notice_only_where_it_names_its_office(self):
        cutoff = int(datetime(2027, 1, 8, tzinfo=ZoneInfo("America/Asuncion")).timestamp())
        job = eeas.discovered_detail(notice(PARAGUAY, 1, **PARAGUAY_NOTICE), "paraguay", eeas.HOST + PARAGUAY, cutoff - 1)
        self.assertEqual((job["id"], job["country"], job["region"], job["expires_at"]), ("1", "Paraguay", "", cutoff))
        self.assertIsNone(eeas.discovered_detail(notice(PARAGUAY, 1, **PARAGUAY_NOTICE), "paraguay", eeas.HOST + PARAGUAY, cutoff))
        laos_cutoff = int(datetime(2027, 1, 22, tzinfo=ZoneInfo("Asia/Vientiane")).timestamp())
        job = eeas.discovered_detail(notice(LAOS, 2, **LAOS_NOTICE), "lao-pdr", eeas.HOST + LAOS, laos_cutoff - 1)
        self.assertEqual((job["country"], job["expires_at"]), ("Laos", laos_cutoff))
        for changes in ({"text": "The EU Delegation to Argentina in Buenos Aires."},
                        {"text": PARAGUAY_NOTICE["text"] + " LOCATION: Brussels"},
                        {"location": "Brussels"},
                        {"location": "Montevideo, Uruguay"},
                        {"category": "Contract Agent"},
                        {"category": "Trainee"}):
            with self.subTest(changes=changes):
                self.assertIsNone(eeas.discovered_detail(notice(PARAGUAY, 1, **{**PARAGUAY_NOTICE, **changes}),
                                                         "paraguay", eeas.HOST + PARAGUAY, cutoff - 1))
        unpaid = {**LAOS_NOTICE, "text": "A certificate is provided."}
        self.assertIsNone(eeas.discovered_detail(notice(LAOS, 2, **unpaid), "lao-pdr", eeas.HOST + LAOS, laos_cutoff - 1))
        city = eeas.discovered_detail(notice(PARAGUAY, 1, **{**PARAGUAY_NOTICE, "location": "Asunción, Paraguay"}),
                                      "paraguay", eeas.HOST + PARAGUAY, cutoff - 1)
        self.assertEqual(city["region"], "Asunción")

    def test_new_office_is_learned_from_the_global_list_and_kept_after_it_scrolls_off(self):
        pages = {eeas.CATALOG[SOURCE]["site"]: index(card(PARAGUAY), card("/delegations/cuba/x_en"),
                                                     card("/eeas/headquarters_en", "Contract Agent"),
                                                     pager='<li class="pager__item--next"><a href="?page=1">Next</a></li>'),
                 eeas.HOST + "/vacancies/site/193_en": index(card(PARAGUAY)),
                 eeas.HOST + PARAGUAY: notice(PARAGUAY, 1, **PARAGUAY_NOTICE)}
        fetched = []

        def read(url):
            fetched.append(url)
            return pages[url]

        now = int(datetime(2027, 1, 1).timestamp())
        with patch.object(eeas, "page", side_effect=read), patch.object(eeas.time, "time", return_value=now):
            jobs = list(eeas.fetch_delegation(SOURCE))
        self.assertEqual([j["country"] for j in jobs], ["Paraguay"])
        self.assertNotIn(eeas.HOST + "/delegations/cuba/x_en", fetched)  # Cuba has its own reviewed source.
        self.assertEqual(fetched.count(eeas.HOST + PARAGUAY), 1)
        self.assertEqual(db.session.get(EeasOffice, "paraguay").site, 193)

        pages[eeas.CATALOG[SOURCE]["site"]] = index()
        with patch.object(eeas, "page", side_effect=read), patch.object(eeas.time, "time", return_value=now + 3600):
            self.assertEqual([j["id"] for j in eeas.fetch_delegation(SOURCE)], ["1"])

        pages[eeas.HOST + "/vacancies/site/193_en"] = index()
        later = now + 3600 + eeas.FORGET_AFTER + 1
        with patch.object(eeas, "page", side_effect=read), patch.object(eeas.time, "time", return_value=later):
            self.assertEqual(list(eeas.fetch_delegation(SOURCE)), [])
        self.assertIsNone(db.session.get(EeasOffice, "paraguay"))

    def test_an_office_without_a_qualifying_notice_is_not_remembered(self):
        pages = {eeas.CATALOG[SOURCE]["site"]: index(card(PARAGUAY)),
                 eeas.HOST + PARAGUAY: notice(PARAGUAY, 1, **{**PARAGUAY_NOTICE, "text": "Based in Brussels."})}
        with patch.object(eeas, "page", side_effect=pages.__getitem__):
            self.assertEqual(list(eeas.fetch_delegation(SOURCE)), [])
        self.assertIsNone(db.session.get(EeasOffice, "paraguay"))

    def test_seeded_offices_are_checked_without_a_global_listing(self):
        pages = {eeas.CATALOG[SOURCE]["site"]: index(),
                 eeas.HOST + "/vacancies/site/183_en": index(card(LAOS, "Trainee")),
                 eeas.HOST + LAOS: notice(LAOS, 2, **LAOS_NOTICE)}
        now = int(datetime(2027, 1, 1).timestamp())
        with patch.dict(eeas.CATALOG[SOURCE], {"eeas_seed_sites": {"lao-pdr": 183}}), \
                patch.object(eeas, "page", side_effect=pages.__getitem__), patch.object(eeas.time, "time", return_value=now):
            self.assertEqual([j["country"] for j in eeas.fetch_delegation(SOURCE)], ["Laos"])


if __name__ == "__main__":
    unittest.main()
