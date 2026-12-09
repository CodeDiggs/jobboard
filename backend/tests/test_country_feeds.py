import unittest
from datetime import date, datetime, timezone
from unittest.mock import MagicMock, patch

from utils.euskadi import fetch_euskadi, visesa_deadline
from utils.jersey import fetch_jersey
from utils.feed_common import end_of_day


def job_item(ref):
    url = f"https://www.gov.je/Working/JobCareerAdvice/Pages/JobDetails.aspx?JobID={ref}"
    return (f"<item><title>Engineer at Wharf Ltd</title><link>{url}</link><guid>{url}</guid>"
            "<description>Unlicensed employer copy</description><pubDate>Mon, 23 Nov 2026 12:00:00 GMT</pubDate></item>")


def euskadi(ref="puesto", **changes):
    host = "https://www.gazteaukera.euskadi.eus"
    return {"rrhhStartDate": "01/11/2026", "rrhhEndDate": "30/11/2026", "rrhhTerritory": "Bizkaia",
            "countrycode": "", "documentName": "Técnico de administración", "rrhhSponsor": "Ayuntamiento",
            "physicalUrl": f"{host}/contenidos/empleo_publico/{ref}/es_def/index.shtml", "friendlyUrl": "",
            **changes}


class CountryFeedTests(unittest.TestCase):
    def test_jersey_uses_current_feed_membership_and_serves_only_listing_metadata(self):
        now = datetime(2026, 11, 30, 22, tzinfo=timezone.utc)
        feed = "<rss><channel><title>Jobs In Jersey</title>{}</channel></rss>"
        with patch("utils.jersey.fetch_response") as get, patch("utils.jersey.datetime") as clock:
            clock.now.return_value = now
            response = get.return_value.__enter__.return_value
            response.content = feed.format(job_item(14)).encode()
            jobs = list(fetch_jersey())
            self.assertEqual([(j["country"], j["title"], j["company"], j["id"]) for j in jobs],
                             [("Jersey", "Engineer", "Wharf Ltd", "14")])
            self.assertNotIn("description", jobs[0])
            self.assertEqual(jobs[0]["expires_at"], int(now.timestamp()) + 3 * 3600)
            for bad in [job_item(9) * 2, job_item(3).replace("www.gov.je", "example.com"), job_item("X")]:
                response.content = feed.format(bad).encode()
                with self.assertRaises(ValueError):
                    list(fetch_jersey())
            response.content = feed.format(job_item(8)).encode()[:-4]
            with self.assertRaises(ValueError):
                list(fetch_jersey())

    def test_euskadi_requires_open_domestic_call_and_keeps_official_permanent_link(self):
        day = date(2026, 11, 30)
        response = MagicMock()
        response.__enter__.return_value = response
        response.json.return_value = [euskadi(), euskadi("closed", rrhhEndDate="29/11/2026"),
                                      euskadi("foreign", countrycode="110"), euskadi("unknown", rrhhTerritory=""),
                                      euskadi("pool", documentName="Bolsa de trabajo"),
                                      euskadi("future", rrhhStartDate="01/12/2026"),
                                      euskadi("unreviewed", physicalUrl="https://example.net/job")]
        with patch("utils.euskadi.today", return_value=day), patch("utils.euskadi.fetch_response", return_value=response):
            jobs = list(fetch_euskadi())
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual((job["country"], job["region"], job["expires_at"]),
                         ("Spain", "Bizkaia", end_of_day(day, "Europe/Madrid")))
        self.assertEqual(job["apply_url"], euskadi()["physicalUrl"])

    def test_visesa_matches_the_official_notice_and_uses_its_closing_hour(self):
        host = "https://www.visesa.euskadi.eus"
        path = "/contenidos/empleo_publico/test/es_def/"
        url = host + "/webvis00-result/es" + path + "index.shtml"
        row = euskadi(physicalUrl=url, dataXML=host + path + "data/es_notice.xml",
                      rrhhEndDate="14/12/2026", documentName="Legal Officer")
        end = date(2026, 12, 14)
        xml = ("<rrhh><title>Legal Officer</title><endDate>14/12/2026</endDate>"
               "<admision_electronica>El plazo será hasta el 14 de diciembre a las 14:00.</admision_electronica></rrhh>")
        with patch("utils.euskadi.fetch_response") as fetch:
            fetch.return_value.__enter__.return_value.content = xml.encode()
            self.assertEqual(visesa_deadline(row, url, end), datetime(2026, 12, 14, 13, tzinfo=timezone.utc).timestamp())
            fetch.return_value.__enter__.return_value.content = xml.replace("a las 14:00", "").encode()
            self.assertEqual(visesa_deadline(row, url, end), datetime(2026, 12, 13, 23, tzinfo=timezone.utc).timestamp())
            fetch.return_value.__enter__.return_value.content = xml.replace("Legal Officer", "Other").encode()
            self.assertIsNone(visesa_deadline(row, url, end))
            fetch.reset_mock()
            self.assertIsNone(visesa_deadline({**row, "dataXML": "https://example.org/notice.xml"}, url, end))
            fetch.assert_not_called()
