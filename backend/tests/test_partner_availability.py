from datetime import datetime, timedelta, timezone
import time
import unittest
from unittest.mock import patch

import requests
from bs4 import BeautifulSoup

from agreed_client import agreed_client
from app import create_app
from routes.job_routes import directory_boards
from routes.workinbelize_website import REFRESH_SECONDS as BELIZE_REFRESH_SECONDS
from utils.listing_version import listing_version
from utils.partner_availability import MAX_AGE, UN, available_collections, refresh, widget_routes, widget_until


class PartnerAvailabilityTests(unittest.TestCase):
    def un_frame(self, heading, workplace, deadline, agency="Employer", title="Finance Officer"):
        html = (f'<h1>Latest UN jobs in {heading}</h1><a class="job" href="https://unvacancies.org/jobs/example">'
                f'<span class="t">{title}</span><span class="m">{agency} · {workplace}</span>'
                f'<span class="dl" title="{deadline}"></span></a>')
        return BeautifulSoup(html, "html.parser")

    def test_un_country_alias_and_city_spelling_keep_the_requested_scope(self):
        now = datetime(2026, 12, 11, 14, tzinfo=timezone.utc).timestamp()
        cases = (
            ("CD", "dr-congo", "Democratic Republic of the Congo", "Kinshasa, DR Congo", True),
            ("CD", "dr-congo", "Republic of the Congo", "Kinshasa, DR Congo", False),
            ("CD", "dr-congo", "Democratic Republic of the Congo", "Brazzaville, Republic of the Congo", False),
            ("TD", "ndjamena", "N'Djamena", "Ndjamena, Chad", True),
            ("TD", "ndjamena", "N’Djamena", "N’Djamena", True),
            ("TD", "ndjamena", "Chad", "Ndjamena, Chad", False),
            ("TD", "ndjamena", "Abéché", "Ndjamena, Chad", False),
            ("TD", "ndjamena", "N'Djamena", "Ndjamena, Nigeria", False),
            ("TD", "ndjamena", "N'Djamena", "Remote (Worldwide), Chad", False),
        )
        for code, slug, heading, workplace, visible in cases:
            with self.subTest(code=code, heading=heading, workplace=workplace):
                page = self.un_frame(heading, workplace, "Closes 23 Dec 2026")
                self.assertEqual(widget_until(page, code, UN, slug, now) > now, visible)

    def test_un_countdown_requires_an_absolute_date_and_expires_at_utc_midnight(self):
        closes = datetime(2026, 12, 15, tzinfo=timezone.utc).timestamp()
        for title in ("Closes 15 Dec 2026", "Closes in 4 days: closes 15 Dec 2026",
                      "Closes in 1 day: closes 15 Dec 2026", "Closes tomorrow, 15 Dec 2026 at 23:59 UTC",
                      "Closes today, 15 Dec 2026 at 23:59 UTC"):
            with self.subTest(title=title):
                page = self.un_frame("Ghana", "Accra, Ghana", title)
                self.assertEqual(widget_until(page, "GH", UN, "ghana", closes - 1), closes)
                self.assertLessEqual(widget_until(page, "GH", UN, "ghana", closes), closes)
        for title in ("Closes in 4 days", "Closes today", "Closes 31 Feb 2027",
                      "Closes tomorrow, 15 Dec 2026 at 29:59 UTC"):
            with self.subTest(title=title):
                page = self.un_frame("Ghana", "Accra, Ghana", title)
                self.assertEqual(widget_until(page, "GH", UN, "ghana", closes - 1), 0)

    def test_un_volunteer_assignments_cannot_extend_a_staff_vacancy(self):
        closes = datetime(2026, 12, 23, tzinfo=timezone.utc).timestamp()
        city = "Dakar, Senegal"
        staff = self.un_frame("Dakar", city, "Closes 23 Dec 2026", "UNDP", "Volunteer Programme Officer")
        assignment = self.un_frame("Dakar", city, "Closes 30 Dec 2026", "UNV", "Project Support Associate")
        staff.append(assignment.select_one("a.job"))
        self.assertEqual(widget_until(staff, "SN", UN, "dakar", closes - 60), closes)
        self.assertLessEqual(widget_until(staff, "SN", UN, "dakar", closes), closes)

    def test_un_volunteer_only_refresh_clears_confirmation_but_keeps_directory(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        boards = {"MU": directory_boards()["MU"]}
        now = datetime(2026, 12, 17, tzinfo=timezone.utc).timestamp()
        frame = self.un_frame("Mauritius", "Port Louis, Mauritius", "Closes 30 Dec 2026",
                              "UNV", "Project Support Associate")
        app.extensions["partner_widgets"] = {("MU", UN): now + MAX_AGE, ("BW", UN): now + MAX_AGE}
        with patch("requests.Session.get") as get, patch("utils.partner_availability.time.time", return_value=now):
            response = get.return_value.__enter__.return_value
            response.status_code, response.content = 200, frame.encode()
            refresh(app, boards)
            self.assertEqual(available_collections(app), {"BW": UN})
        rows = client.get("/api/countries?view=directory").json
        country = next(row for row in rows if row["code"] == "MU")
        self.assertEqual((country["count"], country["available_collection"]), (0, None))
        self.assertIn("https://unvacancies.org/jobs/location/mauritius", [b["url"] for b in country["boards"]])

    def test_un_widget_refresh_expires_and_withdraws_without_creating_native_jobs(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        boards = {"CD": directory_boards()["CD"]}
        now = datetime.now(timezone.utc)
        label = (now + timedelta(days=4)).strftime("Closes in 4 days: closes %d %b %Y")
        page = self.un_frame("Democratic Republic of the Congo", "Kinshasa, DR Congo", label)
        with patch("requests.Session.get") as get:
            response = get.return_value.__enter__.return_value
            response.status_code, response.content = 200, page.encode()
            with patch("utils.partner_availability.time.time", return_value=now.timestamp()):
                refresh(app, boards)
            self.assertEqual(app.extensions["partner_widgets"]["CD", UN], now.timestamp() + MAX_AGE)
            rows = client.get("/api/countries?view=directory").json
            cd = next(row for row in rows if row["code"] == "CD")
            self.assertEqual((cd["count"], cd["available_collection"]), (0, UN))
            self.assertEqual(client.get("/api/jobs?country=CD&page=1").json["jobs"], [])
            with patch("utils.partner_availability.time.time", return_value=now.timestamp() + MAX_AGE):
                self.assertNotIn("CD", available_collections(app))
            response.content = b"<h1>Latest UN jobs in Democratic Republic of the Congo</h1>"
            refresh(app, boards)
            self.assertNotIn("CD", available_collections(app))

    def test_botswana_collection_needs_a_current_local_result(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        guest = app.test_client()
        # Guests browse the directory without the visitor agreement.
        self.assertEqual(guest.get("/api/countries?view=directory").status_code, 200)
        self.assertEqual(guest.get("/api/jobs?country=BW&page=1").status_code, 200)
        client = agreed_client(app)
        boards = {"BW": directory_boards()["BW"]}
        url = "https://unvacancies.org/embed/jobs/limit/5/location/botswana/ref/ijobboard/theme/light"
        self.assertEqual(list(widget_routes(boards)), [("BW", UN, "botswana", url)])

        def botswana(filters=""):
            rows = client.get("/api/countries?view=directory" + filters).json
            return next(row for row in rows if row["code"] == "BW")

        self.assertIsNone(botswana()["available_collection"])
        future = (datetime.now(timezone.utc) + timedelta(days=4)).strftime("Closes %d %b %Y")
        local = self.un_frame("Botswana", "Gaborone, Botswana", future).encode()
        with patch("requests.Session.get") as get:
            response = get.return_value.__enter__.return_value
            response.status_code, response.content = 200, local
            refresh(app, boards)
            self.assertEqual(get.call_args.args[0], url)
            row = botswana()
            self.assertEqual((row["count"], row["available_collection"]), (0, UN))
            self.assertIn("https://www.botswajob.com/", [board["url"] for board in row["boards"]])
            self.assertIsNone(botswana("&visa=sponsored")["available_collection"])
            self.assertEqual(client.get("/api/jobs?country=BW&page=1").json["jobs"], [])

            response.content = b"<h1>Latest UN jobs in Botswana</h1>"
            refresh(app, boards)
            self.assertIsNone(botswana()["available_collection"])
            self.assertEqual(botswana()["count"], 0)

    def test_botswana_refresh_clears_previous_confirmation_on_failure_or_mismatch(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        boards = {"BW": directory_boards()["BW"]}
        now = datetime(2026, 12, 16, 12, tzinfo=timezone.utc).timestamp()
        local = self.un_frame("Botswana", "Gaborone, Botswana", "Closes 30 Dec 2026").encode()
        cases = {
            "other heading": local.replace(b"in Botswana", b"in Namibia"),
            "other workplace": local.replace(b"Gaborone, Botswana", b"Windhoek, Namibia"),
            "conflicting country": local.replace(b"Gaborone, Botswana", b"Gaborone, Botswana, Namibia"),
            "remote": local.replace(b"Gaborone", b"Remote"),
            "expired": local.replace(b"30 Dec", b"15 Dec"),
            "closing day": local.replace(b"30 Dec", b"16 Dec"),
            "relative date only": local.replace(b"30 Dec 2026", b"tomorrow"),
            "procurement": local.replace(b"Finance Officer", b"Request for proposals"),
        }
        with patch("requests.Session.get") as get, patch("utils.partner_availability.time.time", return_value=now) as clock:
            response = get.return_value.__enter__.return_value

            def confirm():
                response.status_code, response.content = 200, local
                refresh(app, boards)
                self.assertEqual(available_collections(app).get("BW"), UN)

            confirm()
            with patch.dict(app.config, {"PUBLIC_PREVIEW": True}):
                self.assertNotIn("BW", available_collections(app))
            clock.return_value = now + 7199
            self.assertEqual(available_collections(app).get("BW"), UN)
            clock.return_value = now + 7200
            self.assertNotIn("BW", available_collections(app))
            clock.return_value = now
            for name, body in cases.items():
                with self.subTest(reason=name):
                    confirm()
                    response.content = body
                    refresh(app, boards)
                    self.assertNotIn("BW", available_collections(app))
            for status in (403, 429, 500):
                with self.subTest(status=status):
                    confirm()
                    response.status_code = status
                    refresh(app, boards)
                    self.assertNotIn("BW", available_collections(app))
            confirm()
            get.side_effect = requests.Timeout()
            refresh(app, boards)
            self.assertNotIn("BW", available_collections(app))

    def test_un_widget_comma_format_keeps_the_same_workplace_rules(self):
        # Since December 2026 the publisher writes "Organization, City, Country" without a middle dot.
        deadline = datetime(2027, 1, 5, tzinfo=timezone.utc).timestamp()
        html = ('<h1>Latest UN jobs in Kabul</h1><a class="job" href="https://unvacancies.org/jobs/driver-N-1">'
                '<span class="t">Driver</span><span class="m">UN Secretariat, Kabul, Afghanistan</span>'
                '<span class="dl" title="Closes 5 Jan 2027">Closes 5 Jan</span></a>')
        def until(body):
            return widget_until(BeautifulSoup(body, "html.parser"), "AF", UN, "kabul", deadline - 600)
        self.assertEqual(until(html), deadline)
        for source, replacement in (("Kabul, Afghanistan", "Islamabad, Pakistan"), ("Kabul, Afghanistan", "Remote (Worldwide)"),
                                    ("UN Secretariat, Kabul", "UNV, Kabul"), ("UN Secretariat, Kabul, Afghanistan", "Kabul")):
            with self.subTest(replacement=replacement):
                self.assertEqual(until(html.replace(source, replacement)), 0)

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

    def test_country_referrals_stay_out_of_refresh_without_tracking_parameters(self):
        # A link's status must protect it even if its URL matches the widget pattern.
        boards = directory_boards()
        for code, entries in boards.items():
            referrals = [dict(board, url=board["url"].split("?", 1)[0])
                         for board in entries if board.get("referral_only")]
            if not referrals:
                continue
            with self.subTest(country=code):
                self.assertEqual(list(widget_routes({code: referrals})), [])
        # Mali has a national referral and a separate, approved city widget.
        routes = widget_routes({"ML": boards["ML"]})
        self.assertEqual([(publisher, slug) for _, publisher, slug, _ in routes], [(UN, "bamako")])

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
        expired_check = time.monotonic() - BELIZE_REFRESH_SECONDS - 1
        app.extensions["workinbelize"] = (expired_check, [{"expires": future}])
        app.extensions["acer_vacancies"] = (future, 0, [{"deadline": future}])
        self.assertFalse(any(r["available_collection"] for r in rows().values()))

    def test_jobee_global_and_employer_names_cannot_qualify_a_country(self):
        template = ('<main><h1>Jobs in Hong Kong SAR China</h1><li><h2><a href="/jobs/example">Technician</a></h2>'
                    '<p>Hong Kong Company · {location}</p></li></main>')
        for location, visible in (("Remote (Worldwide)", False), ("Hkg, Hong Kong", True), ("London", False)):
            page = BeautifulSoup(template.format(location=location), "html.parser")
            self.assertEqual(widget_until(page, "HK", "Jobee", "", 100) > 100, visible)
