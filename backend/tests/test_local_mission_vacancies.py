import unittest
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from utils import dfat_vacancies as dfat
from utils import eeas_delegations as eeas
from utils import peace_corps_jobs as peace


def soup(markup):
    return BeautifulSoup(markup, "html.parser")


class LocalMissionTests(unittest.TestCase):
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
