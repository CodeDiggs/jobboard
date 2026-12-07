import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from agreed_client import agreed_client
from app import create_app
from utils.browse_filters import country_geography
from utils.countries import COUNTRIES
from utils.import_jobs import publish_snapshot
from utils.teaching_vacancies import JOBS, fetch_teaching_vacancies, sponsored_vacancies


class BrowseFiltersTests(unittest.TestCase):
    def test_every_directory_market_has_geography_including_split_locations(self):
        for code in COUNTRIES:
            fields = country_geography(code)
            self.assertTrue(fields["continents"], code)
            self.assertTrue(set(fields["hemispheres"]) & {"north", "south"}, code)
            self.assertTrue(set(fields["hemispheres"]) & {"east", "west"}, code)
        self.assertEqual(set(country_geography("TR")["continents"]), {"asia", "europe"})
        self.assertEqual(set(country_geography("KE")["hemispheres"]), {"north", "south", "east"})
        self.assertEqual(set(country_geography("FJ")["hemispheres"]), {"south", "east", "west"})
        self.assertEqual(country_geography("CW")["continents"], ["north-america"])

    def test_combined_filters_agree_across_counts_pages_and_publisher_changes(self):
        app = create_app({"TESTING": True, "JOBBOARD_ENV": "production", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        template = {"country": "Czechia", "region": "Prague", "title": "Mechanik"}
        both = ["employee-card", "housing-offered"]
        rows = [dict(template, id=i, support_facts=facts) for i, facts in enumerate([both, both, ["employee-card"], []], 1)]
        rows[0]["locations"] = [("Czechia", "Brno"), ("Slovakia", "Bratislava")]
        rows.append(dict(template, id="expired", support_facts=both, expires_at=1))
        with app.app_context():
            publish_snapshot("uradprace", rows, 1)
        filters = "visa=employee-card&housing=offered"
        def counts(extra):
            return {r["code"]: r["count"] for r in client.get("/api/countries?view=directory" + extra).json}
        self.assertEqual(counts("")["CZ"], 4)
        self.assertEqual(counts("&visa=employee-card")["CZ"], 3)
        self.assertEqual(counts("&" + filters)["SK"], 1)
        def page(country, number=1):
            return client.get(f"/api/jobs?country={country}&{filters}&page={number}&page_size=1").json
        first, second = page("CZ"), page("CZ", 2)
        self.assertEqual((first["pages"], first["total"], counts("&" + filters)["CZ"]), (2, 2, 2))
        self.assertNotEqual(first["jobs"][0]["id"], second["jobs"][0]["id"])
        self.assertEqual(first["jobs"][0]["support_facts"], both)
        self.assertEqual(page("SK")["jobs"][0]["region"], "Bratislava")
        self.assertEqual(client.get("/api/jobs?country=CZ&visa=sponsored&page=1").json["total"], 0)
        # The source can withdraw an offer while keeping the job open.
        rows[0]["support_facts"] = []
        with app.app_context():
            publish_snapshot("uradprace", rows, 2)
        self.assertEqual((page("CZ")["total"], counts("&" + filters)["CZ"], counts("")["CZ"]), (1, 1, 4))
        self.assertEqual(counts("&" + filters)["SK"], 0)
        self.assertNotIn("collections", page("BE"))
        self.assertEqual(client.get("/api/countries?view=directory&housing=free").status_code, 400)
        self.assertEqual(client.get("/api/jobs?visa=unknown&page=1").status_code, 400)

    def test_uk_index_outage_keeps_jobs_and_only_recent_unchanged_disclosures(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(directory / "jobs.db")})
        self.enterContext(app.app_context())
        session = self.enterContext(patch("utils.teaching_vacancies.requests.Session")).return_value.__enter__.return_value
        response = session.get.return_value.__enter__.return_value
        response.status_code = 200
        def sitemap(stamp):
            return (f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{JOBS}job</loc>'
                    f'<lastmod>{stamp}</lastmod></url></urlset>').encode()
        response.content = sitemap("first")
        self.enterContext(patch("utils.teaching_vacancies.fetch_json", return_value={
            "@type": "JobPosting", "url": JOBS + "job", "title": "Teacher", "validThrough": "2099-01-01T00:00:00Z",
            "jobLocation": {"address": {"addressCountry": "GB"}}}))
        index = self.enterContext(patch("utils.teaching_vacancies.sponsored_vacancies", return_value={"job"}))
        clock = self.enterContext(patch("utils.teaching_vacancies.time.time", return_value=200000))
        def facts():
            row, = fetch_teaching_vacancies()
            self.assertNotIn("sponsorship_checked_at", row)
            return row["support_facts"]
        self.assertEqual(facts(), ["sponsored"])
        index.side_effect = ValueError("temporarily unavailable")
        with self.assertLogs("utils.teaching_vacancies", level="WARNING"):
            clock.return_value += 3600
            self.assertEqual(facts(), ["sponsored"])
            clock.return_value += 86400
            self.assertEqual(facts(), [])
        index.side_effect = None
        self.assertEqual(facts(), ["sponsored"])
        index.return_value = set()
        self.assertEqual(facts(), [])
        index.return_value = {"job"}
        self.assertEqual(facts(), ["sponsored"])
        index.side_effect = ValueError("temporarily unavailable")
        response.content = sitemap("edited")
        with self.assertLogs("utils.teaching_vacancies", level="WARNING"):
            self.assertEqual(facts(), [])

    def test_uk_sponsorship_requires_a_checked_complete_index(self):
        def response(count, slug="", next_page=False, checked=True):
            control = '<input name="visa_sponsorship_availability[]" value="true"' + (' checked' if checked else '') + '>'
            anchor = f'<a class="view-vacancy-link" href="/jobs/{slug}"></a>' if slug else ""
            nav = '<a rel="next"></a>' if next_page else ''
            result = MagicMock(status_code=200, content=f'<main>{control}<h1>Jobs ({count})</h1>{anchor}{nav}</main>'.encode())
            result.__enter__.return_value = result
            return result
        session = MagicMock()
        session.get.side_effect = [response(2, "one", True), response(2, "two")]
        self.assertEqual(sponsored_vacancies(session), {"one", "two"})
        for pages in ([response(1, "one", checked=False)], [response(2, "one")],
                      [response(2, "one", True), response(2, "one")]):
            session.get.side_effect = pages
            with self.assertRaises(ValueError):
                sponsored_vacancies(session)
        session.get.side_effect = [response(0)]
        self.assertEqual(sponsored_vacancies(session), set())
