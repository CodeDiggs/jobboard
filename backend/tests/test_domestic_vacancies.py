import json
import unittest
from datetime import datetime, timezone
from email.utils import format_datetime
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import click
from bs4 import BeautifulSoup

from agreed_client import agreed_client, ready_applicant
from app import create_app
from utils.cariere import fetch_cariere
from utils.chile import fetch_chile
from utils.edmonton import fetch_edmonton
from utils.eu_careers import fetch_eu_careers, parse_card
from utils.helsinki import _workplace, fetch_helsinki
from utils.icmr import ZONE, _notice
from utils.import_jobs import publish_snapshot, refresh_source
from utils.teaching_vacancies import JOBS, collect
from utils.source_policy import BASE_FIELDS, PUBLIC_SCOPES


def response(*, data=None, body="", headers=None):
    r = MagicMock(status_code=200, content=body.encode(), headers=headers or {})
    r.__enter__.return_value = r
    r.json.return_value = data
    return r


class DomesticVacancyTests(unittest.TestCase):
    def test_teaching_recovers_missing_tied_dates_and_drops_withdrawn_urls(self):
        def job(slug):
            return {"@type": "JobPosting", "url": JOBS + slug, "title": slug,
                    "validThrough": "2099-01-01T09:00:00+00:00", "jobLocation": {"address": {"addressCountry": "GB"}}}

        ids = [f"school-{n}" for n in range(102)]
        manifest = dict.fromkeys(ids, "edition")
        bulk = [job(slug) for slug in ids[:100]]
        pages = [{"meta": {"totalPages": 2, "count": 102}, "data": batch} for batch in (bulk, bulk[-2:])]
        with patch("utils.teaching_vacancies.fetch_json", side_effect=[*pages, job(ids[100]), None]) as fetch:
            rows = collect(None, manifest, {"withdrawn": ["edition", job("withdrawn")]})
            self.assertEqual(set(rows), set(ids[:-1]))
            self.assertEqual(rows[ids[100]][1]["apply_url"], JOBS + ids[100])
            self.assertEqual(fetch.call_count, 4)
        with patch("utils.teaching_vacancies.fetch_json") as fetch:
            self.assertEqual(collect(None, dict.fromkeys(rows, "edition"), rows), rows)
            fetch.assert_not_called()

    def test_moldovan_feed_reconciles_offsets_extensions_and_repetitions(self):
        def vacancy(n, end, extension=None):
            return {"id": n, "vacancy_link": f"https://cariere.gov.md/job/*/{n}", "post_vacant": "Inspector",
                    "authority": "Authority", "locality_id": 1, "localitatea": "MUN. CHISINAU",
                    "publication_date": "2000-01-01 12:00:00", "expiration_date": end, "extended_date": extension}

        expired, future = "2001-01-01 12:00:00", "2099-01-01 12:00:00"
        first = {"total": 3, "filters": {"offset": 0}, "data": [vacancy(1, expired, future), vacancy(2, expired)]}
        second = {"total": 0, "filters": {"offset": 2}, "data": [vacancy(3, future)]}
        with patch("utils.cariere.fetch_response") as fetch:
            fetch.side_effect = [response(data=first), response(data=second)]
            self.assertEqual([r["id"] for r in fetch_cariere()], ["1", "3"])
            self.assertEqual(fetch.call_args.kwargs["params"]["offset"], 2)
            second["data"] = [vacancy(1, future)]
            fetch.side_effect = [response(data=first), response(data=second)]
            with self.assertRaises(ValueError):
                list(fetch_cariere())

    def test_eu_careers_reads_all_pages_and_only_reviewed_employers(self):
        def card(slug, company, town):
            return f'''<div class="eujmp-vacancy-result"><a class="eujmp-vacancy-result__title" href="/jobs/{slug}_en">Job</a>
                <ul class="eujmp-vacancy-result__top-meta"><li>{company}</li><li><time datetime="2099-01-01T09:00:00Z"></time></li></ul>
                <ul><li><span class="eujmp-vacancy-result__location-icon"></span>{town}</li></ul></div>'''

        first = card("one", "European Commission", "Luxembourg, Luxembourg") + '<div>Showing results 1 to 1</div>'
        next_page = '<nav class="ecl-pagination"><a href="?page=1" aria-label="Go to next page">Next</a></nav>'
        second = card("two", "Unreviewed publisher", "Tallinn, Estonia") + '<div>Showing results 1 to 2</div>'
        with patch("utils.eu_careers.fetch_response") as fetch, patch("utils.eu_careers.time.sleep") as sleep:
            fetch.side_effect = [response(body=first + next_page), response(body=second)]
            job, = fetch_eu_careers()
            self.assertEqual((job["country"], job["region"]), ("Luxembourg", "Luxembourg"))
            self.assertEqual(fetch.call_count, 2)
            # Only the request for a later page waits.
            sleep.assert_called_once_with(3)
            fetch.side_effect = [response(body=first + next_page), response(body=second.replace("to 2", "to 4"))]
            with self.assertRaises(ValueError):
                list(fetch_eu_careers())

        app = create_app({"TESTING": True, "PUBLIC_PREVIEW": False, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        with app.app_context():
            publish_snapshot("eucareers", [job], 1)
        client = agreed_client(app)
        card, = client.get("/api/jobs?country=LU&page=1").json["jobs"]
        self.assertIsNone(client.get(f"/api/jobs/{card['id']}").json["apply_url"])
        with ready_applicant():
            detail = client.get(f"/api/jobs/{card['id']}").json
        self.assertEqual(detail["application_method"], "publisher")
        self.assertEqual(detail["apply_url"], "https://eu-careers.europa.eu/jobs/one_en")

    def test_eu_careers_reads_the_deadline_from_the_lower_list(self):
        # December 2026 layout: the labelled deadline moved below the title.
        card = BeautifulSoup('''<div class="eujmp-vacancy-result">
            <ul class="eujmp-vacancy-result__top-meta"><li>European Commission</li><li>DG DIGIT</li></ul>
            <a class="eujmp-vacancy-result__title" href="/jobs/officer-0_en">Officer</a>
            <ul class="eujmp-vacancy-result__bottom-meta"><li>Contract staff</li>
            <li><span class="eujmp-vacancy-result__location-icon"></span>Brussels, Belgium</li>
            <li>Application deadline: <time datetime="2099-01-01T11:00:00+00:00">1 January 2099</time></li></ul></div>''',
                             "html.parser").div
        path, job = parse_card(card, 0)
        self.assertEqual((path, job["country"], job["region"], job["expires_at"]),
                         ("/jobs/officer-0_en", "Belgium", "Brussels", 4070948400))
        unlabelled = BeautifulSoup(str(card).replace("Application deadline:", "Published:"), "html.parser").div
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            parse_card(unlabelled, 0)

    def test_eu_careers_accepts_agencies_whose_terms_allow_reuse(self):
        def card(employer):
            return BeautifulSoup(f'''<div class="eujmp-vacancy-result">
                <ul class="eujmp-vacancy-result__top-meta"><li>{employer}</li></ul>
                <a class="eujmp-vacancy-result__title" href="/jobs/officer-1_en">Officer</a>
                <ul class="eujmp-vacancy-result__bottom-meta">
                <li><span class="eujmp-vacancy-result__location-icon"></span>Lisbon, Portugal</li>
                <li>Application deadline: <time datetime="2099-01-01T11:00:00+00:00">1 January 2099</time></li></ul></div>''',
                                 "html.parser").div
        self.assertEqual(parse_card(card("European Maritime Safety Agency (EMSA)"), 0)[1]["country"], "Portugal")
        self.assertEqual(parse_card(card("European Union Agency for Cybersecurity (ENISA)"), 0)[1]["region"], "Lisbon")
        self.assertEqual(parse_card(card("Court of Justice of the European Union (CJEU)"), 0)[1]["company"],
                         "Court of Justice of the European Union (CJEU)")
        for employer in ("European Defence Agency (EDA)", "European Banking Authority (EBA)", "Fusion for Energy (F4E)",
                         "European Centre for Disease Prevention and Control (ECDC)",
                         "European Union Agency for the Space Programme (EUSPA)",
                         "European Data Protection Board (EDPB)"):
            self.assertEqual(parse_card(card(employer), 0)[1]["company"], employer)
        for employer in ("European Union Agency for Law Enforcement Training (CEPOL)",
                         "Agency for the Cooperation of Energy Regulators (ACER)", "European Parliament",
                         "European Food Safety Authority (EFSA)",
                         "European Securities and Markets Authority (ESMA)",
                         "European Insurance and Occupational Pensions Authority (EIOPA)",
                         "European Central Bank (ECB)", "European Union Agency for Criminal Justice Cooperation (Eurojust)",
                         "European Training Foundation (ETF)",
                         "Authority for Anti-Money Laundering and Countering the Financing of Terrorism (AMLA)",
                         "Translation Centre for the Bodies of the European Union (CdT)"):
            self.assertIsNone(parse_card(card(employer), 0)[1])
        # Frontex asks for permission before any non-private reuse.
        self.assertIsNone(parse_card(card("European Border and Coast Guard Agency (FRONTEX)"), 0)[1])

    def test_eu_careers_short_visible_page_does_not_hide_later_vacancies(self):
        def catalogue(slug, place, summary, *, more=False):
            pager = ('<nav class="ecl-pagination"><a aria-label="Go to next page" href="?page=1">Next</a></nav>'
                     if more else "")
            return f'''<section id="eujmp-vacancy-listing"><h4>Jobs <span>(3)</span></h4>
                <p>Showing results {summary}</p><div class="ecl-layout-wrapper__content">
                <div class="ecl-layout-item ecl-layout-item--1"><div class="eujmp-vacancy-result">
                <a class="eujmp-vacancy-result__title" href="/jobs/{slug}_en">Officer</a>
                <ul class="eujmp-vacancy-result__top-meta"><li>European Commission</li>
                <li><time datetime="2099-01-01T12:00:00Z"></time></li></ul>
                <p><span class="eujmp-vacancy-result__location-icon"></span>{place}</p>
                </div></div></div>{pager}</section>'''

        first = catalogue("one", "Brussels, Belgium", "1 to 2", more=True)
        last = catalogue("two", "Kyiv, Ukraine", "2 to 3")
        with patch("utils.eu_careers.fetch_response") as fetch, patch("utils.eu_careers.time.sleep"):
            fetch.side_effect = [response(body=first), response(body=last)]
            self.assertEqual([j["country"] for j in fetch_eu_careers()], ["Belgium", "Ukraine"])
            missing_card = first.replace('<div class="ecl-layout-item ', '<div></div><div class="ecl-layout-item ')
            for pages in ([missing_card], [first, last.replace("2 to 3", "4 to 5")],
                          [first, last.replace("(3)", "(4)")], [first, last.replace("/two_en", "/one_en")]):
                fetch.side_effect = [response(body=html) for html in pages]
                with self.assertRaises(ValueError):
                    list(fetch_eu_careers())

    def test_chile_requires_permission_before_requesting_the_export(self):
        with patch("utils.chile.grants", return_value={}), patch("utils.chile.fetch_response") as fetch:
            with self.assertRaisesRegex(ValueError, "disabled"):
                list(fetch_chile())
            fetch.assert_not_called()

    def test_chile_filters_cancelled_calls_and_uses_the_original_application(self):
        grant = {"reference": "unit-test", "markets": ["CL"], "method": "api", "fields": list(BASE_FIELDS),
                 "scopes": list(PUBLIC_SCOPES), "deadline_timezone": "America/Santiago"}
        header = "ID Convocatoria,Estado,Fecha Inicio Convocatoria,Fecha Cierre Convocatoria,Región del Cargo,URL Base,Cargo,Servicio,Fecha_Actualizacion\n"
        url = "https://www.empleospublicos.cl/pub/convocatorias/convFicha.aspx?i=123"
        row = f"123,Aprobado,2000-01-01,2099-01-01 17:00:00,Región de Coquimbo,{url},Analista,Servicio,2026-11-30\n"
        feed = response()
        feed.raw = BytesIO((header + row + row.replace("Aprobado", "Empleo sin Efecto")).encode())
        with patch("utils.chile.grants", return_value={"clserviciocivil": grant}), patch("utils.chile.fetch_response", return_value=feed):
            job, = fetch_chile()
            self.assertEqual((job["id"], job["region"], job["apply_url"]), ("123", "Región de Coquimbo", url))

    def test_edmonton_checks_count_original_id_and_edition_freshness(self):
        now = datetime.now(timezone.utc).replace(microsecond=0)
        header = "Job Title,Job Number,Posted Date,Closing Date,URL\n"
        row = "Mechanic,123,2025-01-01,,https://recruitment.edmonton.ca/job/CITYA000C123EXTERNALENUS/Mechanic\n"
        count = response(data=[{"total": "1"}], headers={"Last-Modified": format_datetime(now)})
        with patch("utils.edmonton.fetch_response") as get, patch("utils.edmonton.time.sleep"):
            get.side_effect = [count, response(body=header + row)]
            job, = fetch_edmonton()
            self.assertEqual((job["country"], job["region"], job["expires_at"]), ("Canada", "Alberta", int(now.timestamp()) + 48 * 3600))
            self.assertTrue(job["apply_url"].endswith("&job=123"))
            for bad in [header, header + row.replace("C123EXTERNAL", "C999EXTERNAL")]:
                get.side_effect = [count, response(body=bad)]
                with self.assertRaises(ValueError):
                    list(fetch_edmonton())
            count.headers["Last-Modified"] = "Mon, 20 Jan 2025 16:00:00 GMT"
            get.side_effect = [count, response(body=header + row)]
            self.assertEqual(list(fetch_edmonton()), [])

    def test_helsinki_pages_translations_start_and_expiry(self):
        def hit(num, ref, lang="fi", start=100, end=300):
            path = "/sv/lediga-jobb/lediga-jobb/" if lang == "sv" else "/fi/avoimet-tyopaikat/avoimet-tyopaikat/"
            return {"_id": f"{num}:{lang}", "sort": [num, lang], "_source": {
                "_language": [lang], "url": [path + ref], "field_recruitment_id": [ref], "title": ["Role " + lang],
                "field_publication_starts": [start], "unpublish_on": [end], "field_postal_code": ["00580"]}}

        def page(items):
            return response(data={"timed_out": False, "_shards": {"failed": 0, "total": 1, "successful": 1},
                                  "hits": {"total": {"relation": "eq", "value": 5}, "hits": items}})

        first = page([hit(1, "a", "sv"), hit(2, "b", "sv")])
        last = page([hit(3, "a"), hit(4, "c", end=200), hit(5, "d", start=201)])
        with patch("utils.helsinki.time.time", return_value=200), patch("utils.helsinki.requests.post") as post:
            post.side_effect = [first, last]
            self.assertEqual([(j["id"], j["title"], j["region"]) for j in fetch_helsinki()],
                             [("a", "Role fi", "Helsinki"), ("b", "Role sv", "Helsinki")])
            self.assertEqual(post.call_args.kwargs["json"]["search_after"], [2, "sv"])
            post.side_effect = [first, first]
            with self.assertRaises(ValueError):
                list(fetch_helsinki())

    def test_helsinki_ambiguous_postcodes_need_publisher_confirmation(self):
        url = "https://www.hel.fi/fi/avoimet-tyopaikat/avoimet-tyopaikat/ref-26"
        with patch("utils.helsinki.requests.get") as get:
            for country, expected in [("Finland", ""), ("Sweden", None)]:
                job = {"@type": "JobPosting", "identifier": {"value": "REF-26"},
                       "jobLocation": {"address": {"addressCountry": country}}}
                get.return_value = response(body=f'<script type="application/ld+json">{json.dumps(job)}</script>')
                self.assertEqual(_workplace(url, "ref-26", {"field_postal_code": ["not provided"]}), expected)

    def test_icmr_official_notice_uses_original_ad_and_local_clock(self):
        original = "https://www.icmr.gov.in/icmrobject/uploads/Recruitment/1.pdf"
        def cells(title, institute="ICMR-Hqrs New Delhi"):
            return BeautifulSoup(f"""<tr><td>1</td><td>{title}</td><td>{institute}</td><td>Open</td>
                <td>Permanent Posts</td><td>Dec. 8, 2026</td><td>
                <a href="https://other.example/file.pdf">Advertisement (English)</a>
                <a href="{original}">Advertisement (English)</a></td></tr>""", "html.parser").select("td")
        closes = datetime(2026, 12, 8, 17, 30, tzinfo=ZONE)
        title = "Position of Scientist at ICMR-NIRBI, Kolkata. Last Date (Extended): December 8 till 5:30 PM."
        job = _notice(cells(title), closes.timestamp() - 1)
        self.assertEqual((job["region"], job["apply_url"], job["expires_at"]), ("Kolkata", original, closes.timestamp()))
        self.assertIsNone(_notice(cells(title), closes.timestamp()))
        self.assertIsNone(_notice(cells(title, "Other"), 0))
        self.assertIsNone(_notice(cells("Shortlisted candidates for interview, Kolkata"), 0))
        self.assertIsNone(_notice(cells("Scientist at Kolkata"), datetime(2026, 12, 8, 0, 0, tzinfo=ZONE).timestamp()))

    def test_confirmed_empty_withdraws_jobs_and_failed_fetch_preserves_them(self):
        with TemporaryDirectory() as tmp:
            app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(Path(tmp) / "jobs.db")})
            api = agreed_client(app)
            with app.app_context():
                publish_snapshot("edmonton", [{"id": "123", "country": "Canada", "region": "Alberta", "title": "Mechanic"}], 1)
                with patch("utils.import_jobs.source_rows", side_effect=ValueError("Unexpected export")):
                    with self.assertRaises(click.ClickException):
                        refresh_source("edmonton")
            self.assertEqual(api.get("/api/jobs?country=CA&page=1").json["total"], 1)
            with app.app_context(), patch("utils.import_jobs.source_rows", return_value=[]):
                refresh_source("edmonton")
            self.assertEqual(api.get("/api/jobs?country=CA&page=1").json["total"], 0)
