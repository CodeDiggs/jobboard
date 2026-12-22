import unittest
from datetime import datetime, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from utils import dfat_vacancies as dfat
from utils import eeas_delegations as eeas
from utils import peace_corps_jobs as peace


def soup(markup):
    return BeautifulSoup(markup, "html.parser")


class LocalMissionTests(unittest.TestCase):
    def test_nairobi_uses_one_notice_and_the_local_closing_time(self):
        markup = ('<div id="main"><p>Roles available: Visa officers</p><p>Expected vacancies: Multiple</p>'
                  '<p>Positions at the Department of Home Affairs in Nairobi.</p><p>How to apply:</p>'
                  '<p>The closing date for applications is Wednesday 9 December 2026, 4.30pm (Nairobi Time).</p>'
                  '<table><tr><td>Position:</td><td>Senior Visa Processing Officer</td></tr>'
                  '<tr><td>Place of Work:</td><td>Australian High Commission, Nairobi, Kenya</td></tr></table></div>'
                  f'<a href="{dfat.TERMS}">Copyright</a>')
        deadline = int(datetime(2026, 12, 9, 13, 30, tzinfo=timezone.utc).timestamp())

        def jobs(html, now=deadline - 1):
            with patch.object(dfat, "page", return_value=soup(html)), patch.object(dfat.time, "time", return_value=now):
                return list(dfat.fetch_dfat("dfatke"))

        job, = jobs(markup)
        self.assertEqual((job["title"], job["region"], job["country"], job["expires_at"]),
                         ("Senior Visa Processing Officer", "Nairobi", "Kenya", deadline))
        self.assertEqual(job["company"], "Australian Government Department of Home Affairs")
        self.assertEqual(job["apply_url"], dfat.CATALOG["dfatke"]["site"])
        self.assertEqual(jobs(markup, deadline), [])
        self.assertEqual(jobs(markup.replace("Nairobi, Kenya", "Kampala, Uganda")), [])
        self.assertEqual(jobs(markup.replace("at the Department of Home Affairs", "for a private employer")), [])
        self.assertEqual(jobs(markup.replace("How to apply:", "How to apply: All rights reserved")), [])
        self.assertEqual(list(dfat.nairobi(soup('<main id="main">Currently no vacancies.</main>'), "")), [])
        for incomplete in (markup.replace("4.30pm", "TBC"), markup.replace("Roles available:", "Careers"),
                           markup.replace("Place of Work:", "Contact:"), markup.replace(dfat.TERMS, "/other")):
            with self.assertRaises(ValueError):
                jobs(incomplete)

    def test_singapore_accepts_publisher_zero_with_a_blank_heading(self):
        header = "<h3>Employment Opportunities - Locally Engaged Staff</h3>"
        subtotal = "<p>Position currently open for recruitment: 0</p>"
        footer = "<h3>Frequently Asked Questions (FAQs)</h3><h2>Job application closed</h2>"
        self.assertEqual(list(dfat.singapore(soup(header + subtotal + "<h2>&nbsp;</h2>" + footer), "")), [])
        for content in (subtotal + "<h2>Research Officer</h2>", subtotal.replace("0", "1") + "<h2></h2>",
                        subtotal.replace("0", "1") + "<h2>Research Officer</h2>"):
            with self.subTest(content=content), self.assertRaisesRegex(ValueError, "Incomplete Singapore"):
                list(dfat.singapore(soup(header + content + footer), ""))

    def test_embassy_tables_only_advertised_dfat_roles_in_the_named_city(self):
        key = "d5a7bda2-0282-4717-811f-ed7c8938e044"
        heading = "<h3>Status of current selection exercises</h3><p>Current selection exercises in Hanoi</p>"
        titles = "<tr><th>Closing date</th><th>Position title</th><th>Department</th><th>Status</th></tr>"
        def row(status, department):
            return (f'<tr><td>Sunday, 6 December 2026 11:30 PM (Vietnam Time)</td><td><a href="https://dfatcareers.nga.net.au/?jati={key}">Consular Officer</a></td>'
                    f'<td>{department}</td><td>{status}</td></tr>')
        html = heading + "<table>" + titles + row("Advertised", dfat.DEPARTMENT) + row("Referee Feedback", dfat.DEPARTMENT) + row("Advertised", "Other") + "</table>"
        original, = dfat.table_rows(soup(html), "Asia/Ho_Chi_Minh", "Hanoi")
        self.assertEqual(original[:3], (key, "Consular Officer", "Hanoi"))
        self.assertEqual(original[-1], int(datetime(2026,12,6,16,30,tzinfo=timezone.utc).timestamp()))
        with self.assertRaises(ValueError):
            list(dfat.table_rows(soup(html.replace("in Hanoi", "overseas")), "Asia/Ho_Chi_Minh", "Hanoi"))

    def test_brunei_reviewed_clock_requires_the_same_live_vacancy_and_application(self):
        key = "8fec4fb1-9579-478e-a05a-ed7e66236aad"
        title = "Public Diplomacy and Political Engagement Officer (Temporary Fixed-Term)"
        date = "Sunday, 13 December 2026"
        cutoff = int(datetime(2026, 12, 13, 15, 30, tzinfo=timezone.utc).timestamp())
        original = f"https://dfatcareers.nga.net.au/?jati={key}"
        site = dfat.CATALOG["dfatbn"]["site"]
        heading = "<h2>Current vacancies</h2>"
        header = "<tr><th>Closing date</th><th>Position title</th><th>Department</th><th>Status</th></tr>"
        row = (f'<tr><td>{date}</td><td><a href="{original}">{title}</a></td>'
               f'<td>{dfat.DEPARTMENT}</td><td>Advertised</td></tr>')
        guide = ('<h2>Guidelines for applicants</h2><p>Applications should be submitted through the '
                 '<a href="https://dfatcareers.nga.net.au/cp/index.cfm">online portal</a>.</p>')
        markup = heading + "<table>" + header + row + "</table>" + guide

        def collect(html, now=cutoff - 1):
            page = soup(html + f'<a href="{dfat.TERMS}">Copyright</a>')
            with patch.object(dfat, "page", return_value=page), patch.object(dfat.time, "time", return_value=now):
                return list(dfat.fetch_dfat("dfatbn"))

        job, = collect(markup)
        self.assertEqual((job["id"], job["region"], job["expires_at"], job["apply_url"]),
                         (key, "Bandar Seri Begawan", cutoff, site))
        self.assertEqual(collect(markup, cutoff), [])
        earlier = markup.replace(date, date + " 10:15 PM (Brunei Time)")
        self.assertEqual(collect(earlier, cutoff - 4501)[0]["expires_at"], cutoff - 4500)
        for excluded in (earlier, markup.replace(date, date + " 12:00 AM (Brunei Time)"),
                         markup.replace(date, "Saturday, 12 December 2026"),
                         markup.replace("Advertised", "Withdrawn"), markup.replace(row, ""),
                         markup.replace(title, "Other post"), markup.replace(key, "eaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"),
                         markup.replace(guide, ""), markup.replace("https://dfatcareers.nga.net.au/cp/", "https://example.com/cp/"),
                         heading + "<p>There are currently no vacancies.</p>"):
            with self.subTest(excluded=excluded):
                self.assertEqual(collect(excluded), [])
        self.assertEqual(collect(markup.replace(date, "Monday, 14 December 2026"), cutoff), [])
        other, = collect(markup.replace(title, "Other post").replace(guide, ""), cutoff - 86400)
        self.assertEqual((other["region"], other["apply_url"], other["expires_at"]),
                         ("", original, cutoff - (23 * 3600 + 30 * 60)))
        with self.assertRaisesRegex(ValueError, "recruitment"):
            collect("<h2>Service temporarily unavailable</h2>")

    def test_eeas_uses_explicit_deadline_and_withholds_wrong_place_or_owner(self):
        url = eeas.HOST + "/delegations/aotearoa-new-zealand/example_en"
        html = (f'<html><head><link rel="canonical" href="{url[:-3]}?s=173"></head><body class="page-node-123">'
                '<article class="node--type-vacancy node--view-mode-full"><h1>Secretary</h1>'
                '<div class="field--name-field-category"><span class="field__item">Local Agent</span></div>'
                '<div class="field--name-field-location-text"><span class="field__item">Wellington, New Zealand</span></div>'
                '<div class="field--name-field-deadline"><time datetime="2026-12-18T12:00:00Z">18.12.2026</time></div>'
                '<p>Friday 18 December 2026 at 18:00 New Zealand Standard Time (UTC+12:00).</p></article></body></html>')
        until = int(datetime(2026,12,18,6,tzinfo=timezone.utc).timestamp())
        job = eeas.detail(soup(html), "NZ", url, until-1)
        self.assertEqual((job['id'],job['region'],job['expires_at']),("123","Wellington",until))
        for document in (html.replace("Local Agent", "EU Project"), html.replace("Wellington, New Zealand", "Fiji"), html.replace("Secretary", "All rights reserved")):
            self.assertIsNone(eeas.detail(soup(document),"NZ",url,until-1))
        self.assertIsNone(eeas.detail(soup(html),"NZ",url,until))

    def test_geneva_missions_are_separate_and_remove_closed_placements(self):
        for source, namespace, mailbox in (
            ("eeasungeneva", "un-geneva", "delegation-geneva-internship"),
            ("eeaswto", "world-trade-organization-wto", "DELEGATION-GENEVA-INTERNSHIP-WTO"),
        ):
            with self.subTest(source=source):
                self.check_geneva_mission(source, namespace, mailbox)

    def check_geneva_mission(self, source, namespace, mailbox):
        index_url = eeas.CATALOG[source]["site"]
        path = f"/delegations/{namespace}/traineeships_en"
        url = eeas.HOST + path
        cutoff = int(datetime(2026, 12, 12, 23, tzinfo=timezone.utc).timestamp())
        index = ('<h1>Vacancies</h1><div class="view-filterpage-vacancies"><div class="node--type-vacancy">'
                 f'<h3 class="card-title"><a href="{path}">Traineeships</a></h3>'
                 '<span class="vacancy expiring_soon"></span>'
                 '<div class="field--name-field-category"><div class="field__item">Trainee</div></div></div></div>')
        article = (f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-469633">'
                   '<article class="node--type-vacancy node--view-mode-full"><h1>Funded traineeships in Geneva</h1>'
                   '<span class="vacancy expiring_soon"></span><p>Each selected trainee receives a monthly grant.</p>'
                   '<div class="field--name-field-category"><div class="field__item">Trainee</div></div>'
                   '<div class="field--name-field-location-text"><div class="field__item">Geneva</div></div>'
                   '<div class="field--name-field-deadline"><time datetime="2026-12-13">13.12.2026</time></div>'
                   '<a href="/sites/default/files/documents/wto.docx">Application form</a>'
                   f'<a href="mailto:{mailbox}@eeas.europa.eu">Apply</a></article></body></html>')

        def collect(index_html=index, notice=article, now=cutoff - 1):
            def read(request_url):
                if request_url == index_url:
                    return soup(index_html)
                self.assertEqual(request_url, url)
                if isinstance(notice, Exception):
                    raise notice
                return soup(notice)

            with patch.object(eeas, "page", side_effect=read), patch.object(eeas.time, "time", return_value=now):
                return list(eeas.fetch_delegation(source))

        job, = collect()
        self.assertEqual((job["country"], job["region"], job["apply_url"], job["expires_at"]),
                         ("Switzerland", "Geneva", url, cutoff))
        self.assertIsNone(eeas.detail(soup(article), "CH", url, cutoff - 1))
        self.assertEqual(collect(index.replace(f"/{namespace}/", "/switzerland/")), [])
        self.assertEqual(collect(index.replace("expiring_soon", "expired")), [])
        for status in (404, 410):
            self.assertEqual(collect(notice=eeas.PublisherHTTPError("www.eeas.europa.eu", status)), [])
        with self.assertRaises(eeas.PublisherHTTPError):
            collect(notice=eeas.PublisherHTTPError("www.eeas.europa.eu", 503))
        for changed in (article.replace(">Geneva<", ">Geneva, New York<"), article.replace("monthly grant", "certificate"),
                        article.replace("mailto:", ""), article.replace("expiring_soon", "expired")):
            self.assertEqual(collect(notice=changed), [])
        self.assertEqual(collect(now=cutoff), [])
        empty_index = '<h1>Vacancies</h1><div class="view-filterpage-vacancies"><div class="view-empty"></div></div>'
        self.assertEqual(collect(index_html=empty_index), [])
        if source == "eeaswto":
            for changed in (article.replace(mailbox, "delegation-geneva-other"),
                            article.replace("/sites/default/files/", "https://example.org/sites/default/files/")):
                self.assertEqual(collect(notice=changed), [])

    def test_washington_local_agent_requires_the_hiring_office_and_original_apply_route(self):
        url = eeas.HOST + "/delegations/united-states-america/office-role_en"
        cutoff = int(datetime(2026, 12, 17, 17, tzinfo=timezone.utc).timestamp())
        article = (f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-102">'
                   '<article class="node--type-vacancy node--view-mode-full"><h1>Secretary</h1>'
                   '<div class="field--name-field-category"><div class="field__item">Local Agent</div></div>'
                   '<div class="field--name-field-deadline"><time datetime="2026-12-17">17.12.2026</time></div>'
                   '<p>The EU Delegation to the United States of America, Washington D.C. works with others.</p>'
                   '<p>The post of Secretary (Local Agent Job Profile of Secretary) in the Delegation’s Trade Section.</p>'
                   '<p>Work location: In person</p>'
                   '<p>Send your completed application to eeasjobs-123@eeas.europa.eu by noon (EST) '
                   'Thursday 17 December 2026.</p></article></body></html>')
        job = eeas.detail(soup(article), "US", url, cutoff - 1)
        self.assertEqual((job["region"], job["apply_url"], job["expires_at"]), ("Washington, D.C.", url, cutoff))
        for changed in (article.replace("America, Washington D.C.", "America, New York"),
                        article.replace("in the Delegation’s Trade", "working with the Delegation’s Trade"),
                        article.replace("@eeas.europa.eu", "@example.org"),
                        article.replace("</article>", "<p>Duty station: New York</p></article>"),
                        article.replace("</article>", '<div class="field--name-field-location-text">'
                                                      '<div class="field__item">Paris</div></div></article>')):
            self.assertIsNone(eeas.detail(soup(changed), "US", url, cutoff - 1))
        self.assertIsNone(eeas.detail(soup(article), "US", url, cutoff))

    def test_guyana_funded_placement_requires_matching_country_and_host(self):
        url = eeas.HOST + "/delegations/guyana/example_en"
        html = (f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-321">'
                '<article class="node--type-vacancy node--view-mode-full"><h1>Funded traineeship for graduates</h1>'
                '<div class="field--name-field-category"><div class="field__item">Trainee</div></div>'
                '<div class="field--name-field-location-text"><div class="field__item">GUYANA</div></div>'
                '<div class="field--name-field-deadline"><time datetime="2026-12-18">18.12.2026</time></div>'
                '<p>A placement within the Political Section of the EU Delegation in Guyana.</p>'
                '<p>Each trainee receives a monthly grant.</p></article></body></html>')
        deadline = int(datetime(2026, 12, 18, 4, tzinfo=timezone.utc).timestamp())
        job = eeas.detail(soup(html), "GY", url, deadline - 1)
        self.assertEqual((job["country"], job["region"], job["expires_at"]), ("Guyana", "", deadline))
        for outside in (html.replace(">GUYANA<", ">SURINAME<"),
                        html.replace("Delegation in Guyana", "Delegation in Suriname"),
                        html.replace("monthly grant", "certificate")):
            self.assertIsNone(eeas.detail(soup(outside), "GY", url, deadline - 1))
        self.assertIsNone(eeas.detail(soup(html), "GY", url, deadline))

    def test_cabo_verde_uses_the_funded_host_notice_and_one_application_for_both_intakes(self):
        path = "/delegations/cabo-verde/trainee_en"
        url = eeas.HOST + path
        cutoff = int(datetime(2027, 1, 15, 1, tzinfo=timezone.utc).timestamp())
        index = ('<h1>Vacancies</h1><div class="view-filterpage-vacancies"><div class="node--type-vacancy">'
                 f'<h3 class="card-title"><a href="{path}">Trainee</a></h3><span class="vacancy new_opportunity"></span>'
                 '<div class="field--name-field-category"><div class="field__item">Trainee</div></div></div></div>')
        article = (f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-123">'
                   '<article class="node--type-vacancy node--view-mode-full"><span class="vacancy new_opportunity"></span>'
                   '<h1>Trainee at the Policy section of the EU Delegation to Cabo Verde</h1>'
                   '<div class="field--name-field-category"><div class="field__item">Trainee</div></div>'
                   '<div class="field--name-field-location-text"><div class="field__item">Cabo Verde</div></div>'
                   '<div class="field--name-field-deadline"><time datetime="2027-01-15">15.01.2027</time></div>'
                   '<div class="field--name-field-text"><p>Funded traineeships for young graduates at the EU Delegation to Cabo Verde.</p>'
                   '<p>April or October intake. The trainee receives a monthly grant.</p>'
                   '<p>Candidates must submit their application by email to <a href="mailto:delegation-cabo-verde-test@eeas.europa.eu">the office</a>.</p>'
                   '<a href="/sites/default/files/2026/documents/form.docx">Application form for funded traineeships</a>'
                   '</div></article></body></html>')
        with patch.object(eeas, "page", side_effect=[soup(index), soup(article)]) as pages, patch.object(eeas.time, "time", return_value=cutoff - 1):
            job, = eeas.fetch_delegation("eeascv")
        self.assertEqual([call.args[0] for call in pages.call_args_list], [eeas.CATALOG["eeascv"]["site"], url])
        self.assertEqual((job["id"], job["region"], job["country"], job["expires_at"], job["apply_url"]),
                         ("123", "", "Cabo Verde", cutoff, url))
        for changed in (article.replace(">Cabo Verde<", ">Brussels<"), article.replace("section of", "applicants from"),
                        article.replace("graduates at", "graduates from"), article.replace("monthly grant", "certificate"),
                        article.replace("April or October intake", "Duty station: Brussels"),
                        article.replace("mailto:delegation-cabo-verde-", "mailto:delegation-geneva-"),
                        article.replace("submit their application", "request information"),
                        article.replace("/sites/default/files/", "https://example.org/sites/default/files/"),
                        article.replace("form.docx", "form.jpg"), article.replace("new_opportunity", "expired"),
                        article.replace("field--name-field-text", "related-vacancies")):
            with self.subTest(changed=changed):
                self.assertIsNone(eeas.detail(soup(changed), "CV", url, cutoff - 1))
        self.assertIsNone(eeas.detail(soup(article), "CV", url, cutoff))
        empty = '<h1>Vacancies</h1><div class="view-filterpage-vacancies"><div class="view-empty"></div></div>'
        with patch.object(eeas, "page", return_value=soup(empty)):
            self.assertEqual(list(eeas.fetch_delegation("eeascv")), [])

    def test_macedonian_traineeship_needs_host_evidence_when_the_city_is_missing(self):
        url = eeas.HOST + "/delegations/north-macedonia/example_en"
        html = (f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-470067">'
                '<article class="node--type-vacancy node--view-mode-full">'
                '<h1>Funded traineeship at the EU Delegation to North Macedonia</h1>'
                '<div class="field--name-field-category"><div class="field__item">Trainee</div></div>'
                '<p>A placement within the Political, Press and Information Section of the EU Delegation to North Macedonia.</p>'
                '<p>Each selected trainee receives a monthly grant.</p>'
                '<div class="field--name-field-deadline"><time datetime="2026-12-16">16.12.2026</time></div>'
                '</article></body></html>')
        cutoff = int(datetime(2026, 12, 15, 23, tzinfo=timezone.utc).timestamp())
        job = eeas.detail(soup(html), "MK", url, cutoff - 1)
        self.assertEqual((job["country"], job["region"], job["apply_url"], job["expires_at"]),
                         ("North Macedonia", "", url, cutoff))
        other_location = '<div class="field--name-field-location-text"><div class="field__item">Brussels</div></div>'
        for changed in (html.replace("Information Section of the EU Delegation to North Macedonia", "Information Section in Brussels"),
                        html.replace("at the EU Delegation to North Macedonia", "for applicants from North Macedonia"),
                        html.replace("</article>", other_location + "</article>"),
                        html.replace("</article>", "<p>Location: Brussels</p></article>"),
                        html.replace("monthly grant", "certificate")):
            self.assertIsNone(eeas.detail(soup(changed), "MK", url, cutoff - 1))
        self.assertIsNone(eeas.detail(soup(html), "MK", url, cutoff))

    def test_lao_traineeship_needs_host_residency_and_grant_when_the_city_is_missing(self):
        url = eeas.HOST + "/delegations/lao-pdr/example_en"
        html = (f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-470763">'
                '<article class="node--type-vacancy node--view-mode-full"><span class="vacancy new_opportunity"></span>'
                '<h1>Funded traineeship for young graduates at the EU Delegation to Lao PDR</h1>'
                '<div class="field--name-field-category"><div class="field__item">Trainee</div></div>'
                '<div class="field--name-field-location-text"><div class="field__item">Laos</div></div>'
                '<div class="field--name-field-deadline"><time datetime="2027-01-22T12:00:00Z">22.01.2027</time></div>'
                '<p>A traineeship of up to 6 months within the Political, Press and Information Section (PPI) of the EU Delegation to Lao PDR.</p>'
                '<p>Only applicants currently residing in LAO PDR and holding a residential permit will be considered.</p>'
                '<p>Each selected trainee will receive a monthly grant to cover living expenses.</p>'
                '<p>The deadline for submitting applications is 22 January 2027</p></article></body></html>')
        cutoff = int(datetime(2027, 1, 22, tzinfo=ZoneInfo("Asia/Vientiane")).timestamp())
        job = eeas.detail(soup(html), "LA", url, cutoff - 1)
        self.assertEqual((job["country"], job["region"], job["apply_url"], job["expires_at"]),
                         ("Laos", "", url, cutoff))
        self.assertIn("residing in Lao PDR", job["description"])
        for changed in (html.replace("(PPI) of the EU Delegation to Lao PDR", "(PPI) in Bangkok"),
                        html.replace("at the EU Delegation to Lao PDR", "for applicants from Lao PDR"),
                        html.replace(">Laos<", ">Bangkok<"),
                        html.replace("</article>", "<p>Location: Bangkok</p></article>"),
                        html.replace("currently residing in LAO PDR", "from any country"),
                        html.replace("monthly grant", "certificate"),
                        html.replace("new_opportunity", "expired")):
            with self.subTest(changed=changed):
                self.assertIsNone(eeas.detail(soup(changed), "LA", url, cutoff - 1))
        self.assertIsNone(eeas.detail(soup(html), "LA", url, cutoff))

    def test_asuncion_local_agent_needs_the_named_office_when_the_location_is_blank(self):
        url = eeas.HOST + "/delegations/paraguay/example_en"
        html = (f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-470686">'
                '<article class="node--type-vacancy node--view-mode-full"><span class="vacancy new_opportunity"></span>'
                '<h1>Secretary in the Political, Press and Information Section</h1>'
                '<div class="field--name-field-category"><div class="field__item">Local Agent</div></div>'
                '<div class="field--name-field-deadline"><time datetime="2027-01-08T12:00:00Z">08.01.2027</time></div>'
                '<p>The EU Delegation to Paraguay in Asunción works in close coordination with the Embassies of the Member States.</p>'
                '<p>no later than 21:00 Paraguay time (UTC+00:00) 08/January/2027*</p></article></body></html>')
        cutoff = int(datetime(2027, 1, 8, tzinfo=ZoneInfo("America/Asuncion")).timestamp())
        job = eeas.detail(soup(html), "PY", url, cutoff - 1)
        self.assertEqual((job["country"], job["region"], job["apply_url"], job["expires_at"]),
                         ("Paraguay", "Asunción", url, cutoff))
        other_location = '<div class="field--name-field-location-text"><div class="field__item">Brussels</div></div>'
        for changed in (html.replace("Paraguay in Asunción", "Argentina in Buenos Aires"),
                        html.replace("</article>", other_location + "</article>"),
                        html.replace("</article>", "<p>Location: Brussels</p></article>"),
                        html.replace(">Local Agent<", ">Contract Agent<")):
            with self.subTest(changed=changed):
                self.assertIsNone(eeas.detail(soup(changed), "PY", url, cutoff - 1))
        wrong_office = html.replace("/delegations/paraguay/", "/delegations/uruguay/")
        self.assertIsNone(eeas.detail(soup(wrong_office), "PY", eeas.HOST + "/delegations/uruguay/example_en", cutoff - 1))
        self.assertIsNone(eeas.detail(soup(html), "PY", url, cutoff))

    def test_habana_accepts_publisher_heading_only_for_open_funded_local_placement(self):
        url = eeas.HOST + "/delegations/cuba/example_en"
        html = (f'<html><head><link rel="canonical" href="{url}"></head><body class="page-node-123">'
                '<article class="node--type-vacancy node--view-mode-full">'
                '<h1>EEAS Vacancy: Funded traineeship for graduates</h1>'
                '<div class="field--name-field-category"><div class="field__item">Trainee</div></div>'
                '<div class="field--name-field-location-text"><div class="field__item">Habana, Cuba</div></div>'
                '<div class="field--name-field-deadline"><time datetime="2026-12-10">10.12.2026</time></div>'
                '<p>Each selected trainee will receive a monthly grant.</p></article></body></html>')
        # A date-only notice expires at Havana midnight, whose UTC offset depends on tzdata.
        cutoff = int(datetime(2026, 12, 10, tzinfo=ZoneInfo("America/Havana")).timestamp())
        job = eeas.detail(soup(html), "CU", url, cutoff - 1)
        self.assertIsNotNone(job)
        self.assertEqual((job["country"], job["region"], job["apply_url"], job["expires_at"]),
                         ("Cuba", "Habana", url, cutoff))
        for updated in (html.replace("Habana, Cuba", "Brussels"), html.replace("monthly grant", "certificate"),
                        html.replace("Funded traineeship", "Unfunded traineeship")):
            self.assertIsNone(eeas.detail(soup(updated), "CU", url, cutoff - 1))
        self.assertIsNone(eeas.detail(soup(html), "CU", url, cutoff))

    def test_peace_corps_requires_job_status_own_advert_and_physical_workplace(self):
        markup = ('<div><h2>REF NO: PC 27-01 Example (1 Position)</h2><p>POSITION: Manager</p>'
                  '<p>OPENING DATE : November 23, 2026</p><p>CLOSING DATE: December 7, 2026 (17:00pm Tanzania Time)</p>'
                  '<p>to be based at Peace Corps’ office in Oysterbay, Dar es Salaam.</p>'
                  '<ul><li><a href="https://files.peacecorps.gov/documents/sample.pdf">Full Advert</a></li></ul>'
                  '<h2>Procurement opportunities</h2><p>Supply contract</p></div>')
        now = datetime(2026,12,1,tzinfo=timezone.utc).timestamp()
        advertised, = peace.tanzania(soup(markup).div, "https://www.peacecorps.gov/tanzania/about/contracts/", now)
        self.assertEqual(advertised[:3], ("PC 27-01","Manager","Dar es Salaam"))
        self.assertEqual(advertised[-1],int(datetime(2026,12,7,14,tzinfo=timezone.utc).timestamp()))
        self.assertEqual(list(peace.tanzania(soup(markup.replace("Oysterbay, Dar es Salaam", "Nairobi")).div, "", now)), [])
        self.assertEqual(list(peace.tanzania(soup(markup).div, "", advertised[-1])), [])
