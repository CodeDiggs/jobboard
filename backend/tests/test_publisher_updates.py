import json
import time
import unittest
from contextlib import nullcontext
from datetime import datetime
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from agreed_client import agreed_client, ready_applicant
from app import create_app
from extensions import db
from models import JobDeadline, SourcePublication, SourceRefresh
from utils import irish_hea, queensland, werken_nederland
from utils.feed_common import PublisherHTTPError
from utils.import_jobs import publish_snapshot, refresh_source, source_rows
from utils.source_policy import BASE_FIELDS, PUBLIC_SCOPES, authorized


class PublisherUpdatesTests(unittest.TestCase):
    def test_decline_blocks_even_a_formerly_valid_grant(self):
        old = {"topcv": {"reference": "former approval", "scopes": sorted(PUBLIC_SCOPES),
                         "fields": sorted(BASE_FIELDS), "method": "snapshot", "markets": ["VN"]}}
        self.assertFalse(authorized("topcv", old))
        with patch("utils.source_policy.grants", return_value=old), self.assertRaises(ValueError):
            source_rows("topcv")

    def test_dutch_cache_cannot_show_changed_or_withdrawn_notices(self):
        url = werken_nederland.SITE + "/vacatures/example"
        head = f'<link rel="canonical" href="{url}"><script type="application/ld+json">'
        item = {"@type": "JobPosting", "title": "Advisor", "identifier": {"value": "12"},
                "hiringOrganization": {"name": "Government"}, "datePosted": "2000-01-01", "validThrough": "2099-07-15",
                "jobLocation": [{"address": {"addressCountry": "BE", "addressLocality": "Brussels"}},
                                {"address": {"addressCountry": "NL", "addressLocality": "Den Haag"}}]}
        html = head + json.dumps(item) + "</script>"
        job = werken_nederland.listing(html, url)
        self.assertEqual(job["region"], "Den Haag")
        self.assertEqual(job["expires_at"], int(datetime(2099, 7, 15, tzinfo=ZoneInfo("Europe/Amsterdam")).timestamp()))
        self.assertIsNone(werken_nederland.listing(html + "Alle rechten voorbehouden", url))
        self.assertIsNone(werken_nederland.listing(html, url + "-redirected"))
        cached = {url: ("edition", json.dumps(job)), "withdrawn": ("edition", json.dumps(job))}
        self.assertEqual([j["id"] for j in werken_nederland.verified_jobs({url: "edition"}, cached)], ["12"])
        self.assertEqual(list(werken_nederland.verified_jobs({url: "edited"}, cached)), [])

    def test_dutch_cached_workplaces_require_domestic_localities(self):
        workplaces = ["Ankara", "Tokio", "Curaçao", "Sint Maarten", "Willemstad", "Woonplaats",
                      "Amsterdam (United States)", "Utrecht (ILT)", "Rijnstraat 8 te Den Haag", "Bergen (NH)"]
        manifest, cached = {}, {}
        for key, place in enumerate(workplaces):
            row = {"id": str(key), "region": place, "opens": "2000-01-01", "expires_at": 4102444800}
            if place == "Ankara":
                row["locations"] = [("Netherlands", "Breda / Den Haag"), ("Netherlands", "'s-Gravenhage")]
            manifest[str(key)] = "edition"
            cached[str(key)] = ("edition", json.dumps(row))
        verified = [(row["region"], row["locations"]) for row in werken_nederland.verified_jobs(manifest, cached)]
        self.assertEqual(verified, [("Breda", [("Netherlands", "Den Haag")]), ("Utrecht", []),
                                    ("Den Haag", []), ("Bergen (NH)", [])])

    def test_public_board_requires_rechecked_dutch_edition(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        current = {"id": "NL-12", "title": "Planner", "company": "Public service", "country": "Netherlands",
                   "region": "Utrecht", "apply_url": werken_nederland.SITE + "/vacatures/test"}
        with app.app_context():
            publish_snapshot("werkennl", [{**current, "region": "Ankara"}], 1)
            db.session.get(SourcePublication, "werkennl").digest = None
            db.session.commit()
        self.assertEqual(client.get("/api/jobs?country=NL&page=1").json["total"], 0)
        with app.app_context():
            publish_snapshot("werkennl", [current], 2)
        self.assertEqual(client.get("/api/jobs?country=NL&region=Utrecht&page=1").json["total"], 1)
        self.assertEqual(client.get("/api/jobs?country=NL&region=Ankara&page=1").json["total"], 0)

    def test_curacao_requires_a_verified_base_in_the_original_job(self):
        url = werken_nederland.SITE + "/vacatures/adviseur-curacao-123"
        item = {"@type": "JobPosting", "title": "Adviseur", "identifier": {"value": "123"},
                "hiringOrganization": {"name": "Public employer"}, "datePosted": "2000-01-01",
                "validThrough": "2099-06-30", "jobLocation": {"address": {"addressCountry": "NL", "addressLocality": "Curacao"}}}
        base = "Je werkt vanuit onze locatie op Curaçao."
        def notice(text=base, data=None):
            return (f'<link rel="canonical" href="{url}"><script type="application/ld+json">'
                    + json.dumps(item if data is None else data) + '</script>'
                    + f'<section id="bijzonderheden_anchor"><p>{text}</p></section>'
                    + f'<aside><p>{base}</p></aside>')
        row = werken_nederland.listing(notice(), url, market="CW")
        self.assertEqual((row["country"], row["region"], row["locations"]), ("Curaçao", "", []))
        with patch.object(werken_nederland, "inventory", return_value={url: "1", url.replace("curacao", "utrecht"): "2"}), \
             patch.object(werken_nederland, "download", return_value=(True, row.copy())) as download:
            published, = source_rows("werkencw")
            download.assert_called_once_with(url, market="CW")
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        with app.app_context():
            publish_snapshot("werkencw", [published], 1)
        client = agreed_client(app)
        self.assertEqual(client.get("/api/jobs?country=CW&page=1").json["total"], 1)
        self.assertEqual(client.get("/api/jobs?country=NL&page=1").json["total"], 0)
        with app.app_context():
            publish_snapshot("werkencw", [], 2)
        self.assertEqual(client.get("/api/jobs?country=CW&page=1").json["total"], 0)
        for html in (notice("Je werkt in Den Haag en reist soms naar Curaçao."),
                     notice().replace('"addressLocality": "Curacao"', '"addressLocality": "Willemstad"'),
                     notice(data=dict(item, jobLocationType="TELECOMMUTE")), notice() + "Alle rechten voorbehouden"):
            self.assertIsNone(werken_nederland.listing(html, url, market="CW"))
        with self.assertRaisesRegex(ValueError, "employer text"):
            werken_nederland.listing(notice().replace("bijzonderheden_anchor", "related"), url, market="CW")

    def test_sint_maarten_ministry_reference_requires_the_island_as_workplace(self):
        url = werken_nederland.SINT_MAARTEN_SEED
        item = {"@type": "JobPosting", "title": "Policy Officer", "identifier": {"value": "SXM/99/1"},
                "hiringOrganization": {"name": "Ministry"}, "datePosted": "2000-01-01", "validThrough": "2099-06-30",
                "jobLocation": {"address": {"addressCountry": "NL", "addressLocality": "Sint Maarten"}}}
        def notice(duties):
            return (f'<link rel="canonical" href="{url}"><script type="application/ld+json">'
                    + json.dumps(item) + f'</script><section id="dit_ga_je_doen_anchor">{duties}</section>')
        html = notice("You will work on the small island of Sint Maarten.")
        job = werken_nederland.listing(html, url, market="SX")
        self.assertEqual((job["country"], job["region"], job["id"]), ("Sint Maarten (Dutch part)", "", "SXM/99/1"))
        self.assertIsNone(werken_nederland.listing(notice("Based in the village in North Holland."), url, market="SX"))
        self.assertIsNone(werken_nederland.listing(html.replace('"addressLocality": "Sint Maarten"',
                                                               '"addressLocality": "Den Haag"'), url, market="SX"))
        with patch.object(werken_nederland, "inventory", return_value={url: "1", url.replace("BZK", "RVB"): "2"}), \
             patch.object(werken_nederland, "download", return_value=(True, job.copy())) as download:
            result, = source_rows("werkensx")
            download.assert_called_once_with(url, market="SX")
        self.assertEqual(result["apply_url"], url)

    def test_sint_maarten_real_estate_workplace_and_application_lifecycle(self):
        url = werken_nederland.SITE + "/vacatures/objectmanager-sint-maarten-RVB-2099-1234"
        form_url = "https://bzk.career.emply.com/apply/objectmanager-sint-maarten/example/nl"
        title = "Objectmanager Sint Maarten"
        data = {"@type": "JobPosting", "title": title, "identifier": {"value": "6192"},
                "hiringOrganization": {"name": "Rijksvastgoedbedrijf (Ministerie van BZK)"},
                "datePosted": "2000-01-01", "validThrough": "2099-01-10",
                "jobLocation": {"address": {"addressCountry": "NL", "addressLocality": "Sint Maarten"}}}
        duties = "Je werkt in een klein team op Sint Maarten. Je reist ook naar Saba en Sint Eustatius."
        button = f'<button data-govan-action="apply-external" onclick="applyExternClick(\'{form_url}\')">Solliciteren</button>'
        notice = (f'<link rel="canonical" href="{url}"><script type="application/ld+json">{json.dumps(data)}</script>'
                  f'<section id="dit_ga_je_doen_anchor">{duties}</section>{button}')
        form = BeautifulSoup(f'<div class="csa_jobapply"><h1>Solliciteren voor "{title}"</h1></div>', "html.parser")
        for old, new in ((duties, "Je werkt in een klein team in Den Haag en reist naar Sint Maarten."),
                         (duties, "Je onderhoudt contact met een klein team op Sint Maarten."),
                         ('"addressLocality": "Sint Maarten"', '"addressLocality": "Den Haag"'),
                         (button, ""), ("data-govan-action=", "disabled data-govan-action="),
                         (form_url, form_url.replace("bzk.career.emply.com", "example.org")),
                         (form_url, form_url.replace("objectmanager-sint-maarten", "other-job"))):
            with self.subTest(value=new):
                self.assertIsNone(werken_nederland.listing(notice.replace(old, new), url, market="SX"))

        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        def visible():
            with app.app_context():
                return client.get("/api/jobs?country=SX&page=1").json["jobs"]
        def download(address, *, market):
            return True, werken_nederland.listing(notice, address, market=market)
        with app.app_context(), patch.object(werken_nederland, "inventory", return_value={url: "1"}) as inventory, \
                patch.object(werken_nederland, "download", side_effect=download), patch.object(werken_nederland, "page") as get_form:
            get_form.return_value = form
            refresh_source("werkensx")
            get_form.assert_called_once_with(form_url)
            job, = visible()
            self.assertEqual((job["title"], job["country"]), (title, "Sint Maarten (Dutch part)"))
            self.assertEqual(client.get("/api/jobs?country=BQ&page=1").json["total"], 0)
            self.assertEqual(client.get("/api/jobs?country=NL&page=1").json["total"], 0)
            deadline = db.session.get(JobDeadline, job["id"])
            self.assertEqual(deadline.expires_at, int(datetime(2099, 1, 10, tzinfo=werken_nederland.ZONE).timestamp()))
            deadline.expires_at = int(time.time())
            db.session.commit()
            self.assertEqual(visible(), [])
            refresh_source("werkensx")
            db.session.get(SourceRefresh, "werkensx").started_ns = time.time_ns() - 86_401 * 1_000_000_000
            db.session.commit()
            self.assertEqual(visible(), [])
            get_form.return_value = BeautifulSoup("<h1>Closed</h1>", "html.parser")
            refresh_source("werkensx")
            self.assertEqual(visible(), [])
            get_form.return_value = form
            refresh_source("werkensx")
            self.assertEqual(visible()[0]["id"], job["id"])
            get_form.side_effect = PublisherHTTPError("bzk.career.emply.com", 410)
            refresh_source("werkensx")
            self.assertEqual(visible(), [])
            get_form.side_effect = None
            refresh_source("werkensx")
            self.assertEqual(visible()[0]["id"], job["id"])
            inventory.return_value = {}
            refresh_source("werkensx")
            self.assertEqual(visible(), [])

    def test_curacao_excludes_closed_and_future_notices_and_rejects_incomplete_checks(self):
        first = werken_nederland.SITE + "/vacatures/example-curacao-1"
        second = werken_nederland.SITE + "/vacatures/example-cura%C3%A7ao-2"
        with patch.object(werken_nederland, "inventory", return_value={first: "1", second: "2"}), \
             patch.object(werken_nederland, "download") as download:
            download.side_effect = [(True, {"opens": "2000-01-01", "expires_at": 1}),
                                    (True, {"opens": "2099-01-01", "expires_at": 4102444800})]
            self.assertEqual(list(source_rows("werkencw")), [])
            download.side_effect = [(True, None), (False, None)]
            with self.assertRaisesRegex(ValueError, "Incomplete Curaçao"):
                list(source_rows("werkencw"))

    def test_dutch_embassy_internship_requires_matching_workplace_allowance_terms_and_form(self):
        title = "Stage bij de Nederlandse Ambassade te Maputo"
        url = werken_nederland.SITE + "/vacatures/stage-maputo-BZ-2026-7025"
        ats = "https://minbuza.career.emply.com/apply/stage-maputo/ab123/nl"
        data = {"@type": "JobPosting", "title": title, "employmentType": "INTERN",
                "identifier": {"value": "3093"}, "hiringOrganization": {"name": "Ministerie van Buitenlandse Zaken"},
                "datePosted": "2026-01-01", "validThrough": "2099-01-16",
                "jobLocation": {"address": {"addressLocality": "Maputo", "addressCountry": "NL"}},
                "baseSalary": {"currency": "EUR", "value": {"unitText": "MONTH", "value": 800}}}
        html = f"""<link rel="canonical" href="{url}"><script type="application/ld+json">{json.dumps(data)}</script>
            <section id="dit_ga_je_doen_anchor">De Nederlandse ambassade te Maputo zoekt een stagiair.</section>
            <section id="hier_kom_je_te_werken_anchor">De ambassade in Mozambique.</section>
            <a href="{werken_nederland.INTERNSHIP_TERMS}">Voorwaarden en vergoedingen</a>
            <button data-govan-action="apply-external" onclick="applyExternClick('{ats}')">Solliciteren</button>"""
        job = werken_nederland.listing(html, url, market="MZ")
        self.assertEqual((job["id"], job["region"], job["salary_text"]),
                         ("BZ-2026-7025", "Maputo", "EUR 800 per month (internship allowance)"))
        for old, new in (('"addressLocality": "Maputo"', '"addressLocality": "Kampala"'),
                         ("ambassade te Maputo zoekt", "ambassade te Kampala zoekt"),
                         ("in Mozambique.", "in Nederland."), ('"value": 800', '"value": 0'),
                         (ats, ats.replace("stage-maputo", "stage-kampala")),
                         (ats, ats.replace("minbuza.", "third-party.")),
                         (werken_nederland.INTERNSHIP_TERMS, "https://example.com/"),
                         ('"INTERN"', '"FULL_TIME"'), ('"INTERN"', '"INTERN", "jobLocationType": "TELECOMMUTE"')):
            with self.subTest(new=new):
                self.assertIsNone(werken_nederland.listing(html.replace(old, new), url, market="MZ"))
        form = BeautifulSoup(f'<h1>Solliciteren voor "{title}"</h1>', "html.parser")
        terms = BeautifulSoup("<p>Géén Nederlandse nationaliteit: niet bij een Nederlandse vertegenwoordiging "
                              "in het buitenland. Gedurende de gehele stageperiode ingeschreven.</p>", "html.parser")
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        with patch.object(werken_nederland, "inventory", return_value={url: "today"}), \
                patch.object(werken_nederland, "download", side_effect=lambda *a, **kw: (True, job.copy())), \
                patch.object(werken_nederland, "page", side_effect=[form, terms]) as pages:
            rows = source_rows("werkenstages")
            self.assertEqual([call.args[0] for call in pages.call_args_list], [ats, werken_nederland.INTERNSHIP_TERMS])
        self.assertNotIn("form_url", rows[0])
        with app.app_context():
            publish_snapshot("werkenstages", rows, time.time_ns())
        client = agreed_client(app)
        first, = client.get("/api/jobs?country=MZ&page=1").json["jobs"]
        with ready_applicant():
            detail = client.get(f"/api/jobs/{first['id']}").json
        self.assertEqual((detail["country"], detail["application_method"], detail["apply_url"]),
                         ("Mozambique", "publisher", url))
        self.assertIn("Dutch nationality", detail["description"])
        self.assertEqual(detail["support_facts"], ["dutch-nationals"])
        with patch.object(werken_nederland, "inventory", return_value={url: "today"}), \
                patch.object(werken_nederland, "download", return_value=(True, job.copy())), \
                patch.object(werken_nederland, "page", return_value=BeautifulSoup("<h1>Closed</h1>", "html.parser")):
            withdrawn = source_rows("werkenstages")
        self.assertEqual(withdrawn, [])
        with app.app_context():
            publish_snapshot("werkenstages", withdrawn, time.time_ns())
        self.assertEqual(client.get("/api/jobs?country=MZ&page=1").json["total"], 0)
        expired = {**job, "expires_at": 1}
        with patch.object(werken_nederland, "inventory", return_value={url: "today"}), \
                patch.object(werken_nederland, "download", return_value=(True, expired)), \
                patch.object(werken_nederland, "page", side_effect=AssertionError("Expired posting fetched")):
            self.assertEqual(source_rows("werkenstages"), [])

    def test_queensland_workplace_agency_and_portal_links(self):
        def card(org, location, link):
            return BeautifulSoup(f'<li><h3><a href="{link}"><span class="result-title"><strong>Teacher</strong>, {org}</span></a></h3>'
                                 f'<ul class="location"><li class="locality">{location}</li></ul>'
                                 '<time class="date-closes" datetime="2099-02-26T23:59:59+10:00"></time></li>', "html.parser")
        href = "jncustomsearch.viewFullSingle?in_organid=14904&amp;in_jnCounter=123"
        _, row = queensland.parse_card(card("Education", "Flexible,Townsville region", href), "Education", 0)
        self.assertEqual(row["id"], "123")
        self.assertIn("in_jnCounter=123", row["apply_url"])
        self.assertEqual(row["locations"], [("Australia", "Townsville region")])
        for org, loc in [("Other employer", "Wide Bay"), ("Education", "Other - Outside Qld")]:
            self.assertIsNone(queensland.parse_card(card(org, loc, "/jobs/QLD-123"), "Education", 0)[1])
        with self.assertRaises(ValueError):
            queensland.parse_card(card("Education", "Wide Bay", "https://example.org/jobs/QLD-123"), "Education", 0)

    def test_euskadi_applicant_follows_the_original_application_after_signing_in(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", "PUBLIC_PREVIEW": False})
        target = "https://www.visesa.euskadi.eus/empleo_publico/tecnicoa-del-area-juridica/webvis00-result/es/"
        item = {"id": "legal", "title": "Técnico/a del área jurídica", "country": "Spain",
                "region": "Álava", "apply_url": target}
        with app.app_context():
            publish_snapshot("euskadiope", [item], 1)
        client = agreed_client(app)
        jobs = client.get("/api/jobs?country=ES&page=1").get_json()["jobs"]
        guest = client.get(f"/api/jobs/{jobs[0]['id']}").get_json()
        self.assertEqual((guest["application_method"], guest["apply_url"], guest["apply_gate"]), ("publisher", None, "account_resume"))
        with ready_applicant():
            detail = client.get(f"/api/jobs/{jobs[0]['id']}").get_json()
        self.assertEqual((detail["application_method"], detail["apply_url"]), ("publisher", target))

    def test_queensland_recovers_cards_after_a_broken_closing_list_tag(self):
        def tile(key):
            return (f'<li><h3><a href="/jobs/QLD-{key}"><span class="result-title">'
                    '<strong>Teacher</strong>, Education</span></a></h3><ul class="location">'
                    '<li class="locality">Wide Bay</li></ul><time class="date-closes" '
                    'datetime="2099-02-26T23:59:59+10:00"></time></li>')
        body = ('<a rel="license" href="http://creativecommons.org/licenses/by/3.0/au/"></a>'
                '<h2 class="resultset-title">Displaying search results 1–2 of 2 matching jobs</h2>'
                + '<ol class="jobs">' + tile(1) + '</ol>' + tile(2))
        with patch.object(queensland, "fetch_response") as fetch:
            fetch.return_value.__enter__.return_value.content = body.encode()
            self.assertEqual([row["id"] for row in queensland.agency_rows("15067", "Education", 0)],
                             ["QLD-1", "QLD-2"])
            fetch.return_value.__enter__.return_value.content = body.replace("1–2 of 2", "1–3 of 3").encode()
            with self.assertRaisesRegex(ValueError, "pagination"):
                list(queensland.agency_rows("15067", "Education", 0))

    def test_queensland_paginates_outside_the_form_with_the_original_filters(self):
        def page(number):
            return (f'<h2 class="resultset-title">{number}–{number} of 2 matching jobs</h2>'
                    '<a rel="license" href="https://creativecommons.org/licenses/by/3.0/au/"></a>'
                    f'<li><h3><a href="/jobs/QLD-{number}"><span class="result-title">'
                    '<strong>Teacher</strong>, Education</span></a></h3><ul class="location">'
                    '<li class="locality">Wide Bay</li></ul><time class="date-closes" '
                    'datetime="2099-02-26T23:59:59+10:00"></time></li>')

        form = ('<form name="resultsform" action="jncustomsearch.searchAction">'
                '<input name="in_multi02" type="hidden" value="15067 ~ 15146">'
                '<input name="in_organid" type="hidden" value="14904"></form>')
        navigation = ('<input type="hidden" name="in_pg" value="1">'
                      '<div id="pagination"><ul><li class="next"><input type="submit" '
                      'name="in_storeNextBut" value="Next"></li></ul></div>')

        def response(html):
            return nullcontext(MagicMock(content=html.encode()))

        with patch.object(queensland, "fetch_response") as fetch, patch.object(queensland.time, "sleep"):
            fetch.side_effect = [response(page(1) + form + navigation), response(page(2))]
            self.assertEqual([row["id"] for row in queensland.agency_rows("15067 ~ 15146", "Education", 0)],
                             ["QLD-1", "QLD-2"])
            self.assertEqual(fetch.call_args.args, (queensland.NEXT,))
            self.assertEqual(fetch.call_args.kwargs["params"],
                             {"in_multi02": "15067 ~ 15146", "in_organid": "14904", "in_pg": "1",
                              "in_storeNextBut": "Next"})
            for bad in [form + navigation.replace('id="pagination"', 'id="synopsis"'),
                        form + navigation.replace('value="1"', 'value="0"'),
                        form.replace('value="14904"', 'value="0"') + navigation]:
                fetch.side_effect = [response(page(1) + bad)]
                with self.assertRaises(ValueError):
                    list(queensland.agency_rows("15067 ~ 15146", "Education", 0))

    def test_hea_requires_an_explicit_workplace_on_the_candidate_booklet(self):
        with patch.object(irish_hea, "fetch_response") as fetch, patch.object(irish_hea, "PdfReader") as reader:
            fetch.return_value.__enter__.return_value.iter_content.return_value = [b"booklet"]
            page = MagicMock()
            reader.return_value.pages = [page]
            page.extract_text.return_value = "Contact us in Dublin 4\nLocation: Dublin 4"
            self.assertEqual(irish_hea.booklet_workplace("https://hea.ie/opening.pdf"), "Dublin")
            page.extract_text.return_value = "Contact us in Dublin 4"
            self.assertIsNone(irish_hea.booklet_workplace("https://hea.ie/opening.pdf"))

    def test_standalone_publisher_page_uses_the_shared_theme(self):
        app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        page = BeautifulSoup(client.get("/boards/poland/solid-jobs").data, "html.parser")
        self.assertIsNone(page.select_one("[data-appearance-choice]"))
        self.assertIsNotNone(page.select_one('select[name="lang"] option[value="auto"]'))
        self.assertIsNotNone(page.select_one('script[src="/theme/appearance.js"]'))
        for tag, attr in [("script[src]", "src"), ('link[rel="stylesheet"]', "href")]:
            for asset in page.select(tag):
                with client.get(asset[attr]) as response:
                    self.assertEqual(response.status_code, 200)
