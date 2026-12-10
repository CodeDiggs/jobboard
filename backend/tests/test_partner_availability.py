from datetime import datetime, timezone
import time
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

from agreed_client import agreed_client
from app import create_app
from routes.job_routes import directory_boards
from utils.listing_version import listing_version
from utils.partner_availability import UN, refresh, widget_routes, widget_until


class PartnerAvailabilityTests(unittest.TestCase):
    def test_scoped_frame_requires_an_open_local_vacancy(self):
        html = ('<h1>Latest UN jobs in Ghana</h1><a class="job" href="https://unvacancies.org/jobs/one">'
                '<span class="t">Finance Associate</span><span class="m">Employer · Accra, Ghana</span>'
                '<span class="dl" title="Closes 22 Dec 2026"></span></a>')
        deadline = datetime(2026, 12, 22, tzinfo=timezone.utc).timestamp()
        def until(body):
            return widget_until(BeautifulSoup(body, "html.parser"), "GH", UN, "ghana", deadline - 600)
        self.assertEqual(until(html), deadline)
        for source, replacement in (("Latest UN jobs in Ghana", "Latest UN jobs"), ("Accra, Ghana", "Lagos, Nigeria"),
                                    ("Accra, Ghana", "Remote (Worldwide)"), ("Finance Associate", "Request for proposals"),
                                    ("Closes 22 Dec 2026", "Deadline not listed")):
            self.assertEqual(until(html.replace(source, replacement)), 0)

    def test_no_probes_for_referrals_or_unverified_publishers(self):
        routes = list(widget_routes(directory_boards()))
        pairs = [(code, publisher) for code, publisher, _, _ in routes]
        self.assertIn(("KE", "AjiraPlex"), pairs)
        self.assertIn(("HK", "Jobee"), pairs)
        self.assertIn(("GH", UN), pairs)
        self.assertFalse(any(code in ("IR", "LK", "BF", "GL") for code, *_ in routes))

    def test_partner_and_website_visibility_tracks_expiry_and_withdrawal(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        def rows(extra=""):
            return {r["code"]: r for r in client.get("/api/countries?view=directory" + extra).json}
        before = rows()
        self.assertEqual(len(before), 250)
        self.assertIsNone(before["GH"]["available_collection"])
        until = time.time() + 90
        future = datetime.fromtimestamp(until, timezone.utc)
        app.extensions.update(partner_widgets={("GH", UN): until}, workinbelize=(time.monotonic(), [{"expires": future}]),
                              acer_vacancies=(future, time.monotonic() + 60, [{"deadline": future}]))
        active = rows()
        for code, name in (("GH", UN), ("BZ", "Work in Belize"), ("SI", "ACER")):
            self.assertEqual((active[code]["count"], active[code]["available_collection"]), (0, name))
        self.assertIsNone(rows("&visa=sponsored")["GH"]["available_collection"])
        self.assertEqual(client.get("/api/jobs?country=GH&page=1").json["jobs"], [])
        with app.app_context():
            previous = listing_version()
            with patch("requests.Session.get") as get:
                response = get.return_value.__enter__.return_value
                response.status_code, response.content = 200, b"<p>No current openings</p>"
                refresh(app, {"GH": [{"url": "https://unvacancies.org/jobs/location/ghana"}]})
                self.assertFalse(get.call_args.kwargs["allow_redirects"])
            self.assertNotEqual(listing_version(), previous)
        self.assertIsNone(rows()["GH"]["available_collection"])
        app.extensions["workinbelize"] = (0, [{"expires": future}])
        app.extensions["acer_vacancies"] = (future, 0, [{"deadline": future}])
        self.assertFalse(any(r["available_collection"] for r in rows().values()))

    def test_jobee_global_and_employer_names_cannot_qualify_a_country(self):
        template = ('<main><h1>Jobs in Hong Kong SAR China</h1><li><h2><a href="/jobs/example">Technician</a></h2>'
                    '<p>Hong Kong Company · {location}</p></li></main>')
        for location, visible in (("Remote (Worldwide)", False), ("Hkg, Hong Kong", True), ("London", False)):
            page = BeautifulSoup(template.format(location=location), "html.parser")
            self.assertEqual(widget_until(page, "HK", "Jobee", "", 100) > 100, visible)
