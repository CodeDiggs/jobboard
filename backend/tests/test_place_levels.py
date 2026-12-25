"""Narrow by every place level a country uses (US: state, county, town), before or after searching."""
import json
import unittest
from pathlib import Path

from app import create_app
from extensions import db
from models import JobArea
from tests.agreed_client import agreed_client
from utils import job_search
from utils.import_jobs import publish_snapshot, stated_areas
from utils.locations import PLACE_LEVELS


class PlaceLevelTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "JOBBOARD_ENV": "production", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = agreed_client(self.app)
        nurse = {"country": "USA", "title": "Staff Nurse"}
        self.rows = [
            # County and town stated (or mapped exactly from one Census place in one county).
            dict(nurse, id="1", region="California", areas=[["Los Angeles County", "Pasadena"]]),
            dict(nurse, id="2", region="California", areas=[["Los Angeles County", "Long Beach"]]),
            dict(nurse, id="3", region="California", title="Cook", areas=[["Alameda County", "Oakland"]]),
            # A town in several counties: county left out, so no deeper place at all is listed.
            dict(nurse, id="4", region="California", areas=[None]),
            # A second workplace with its own county.
            dict(nurse, id="5", region="Texas", locations=[("USA", "California")], areas=[["Travis County"], ["Alameda County"]]),
            # No areas at all, as every source sends today.
            dict(nurse, id="6", region="California"),
            # A city in several counties: the town is kept, the county is not guessed.
            dict(nurse, id="7", region="California", title="Clerk", areas=[[None, "Los Angeles"]]),
        ]
        with self.app.app_context():
            publish_snapshot("usajobs", self.rows, 1)
            job_search.sync()

    def places(self, **params):
        result = self.client.get("/api/jobs/places", query_string=params)
        self.assertEqual(result.status_code, 200)
        return result.json

    def ids(self, **params):
        page = self.client.get("/api/jobs", query_string={"page": 1, "page_size": 20, **params})
        self.assertEqual(page.status_code, 200)
        return sorted(job["id"] for job in page.json["jobs"])

    def test_stored_only_as_stated(self):
        self.assertEqual(stated_areas("USA", "Texas", [("USA", "California")], [["Travis County"], None]),
                         {("USA", "Texas", "Travis County", "")})
        self.assertEqual(stated_areas("USA", "", [], [["Somewhere County"]]), set())  # never below an unknown region
        with self.app.app_context():
            self.assertEqual(db.session.query(JobArea).count(), 6)
        self.assertEqual(stated_areas("USA", "New York", [], [[None, "New York"]]), {("USA", "New York", "", "New York")})

    def test_drill_down_without_search(self):
        # Browsing: the places that have jobs, without counts; the country's own regions are the side menu.
        self.assertEqual(self.places(country="US")["places"], [])
        california = self.places(country="US", region="California")
        self.assertEqual(california["level"], "county")
        self.assertEqual([(p["name"], p["count"]) for p in california["places"]],
                         [("Alameda County", None), ("Los Angeles County", None)])
        # Towns with no stated county sit beside the counties.
        self.assertEqual((california["loose_level"], [p["name"] for p in california["loose"]]), ("town", ["Los Angeles"]))
        self.assertEqual(self.ids(country="US", region="California", area3="Los Angeles"), [7])
        county = self.places(country="US", region="California", area2="Los Angeles County")
        self.assertEqual(county["level"], "town")
        self.assertEqual([p["name"] for p in county["places"]], ["Long Beach", "Pasadena"])
        self.assertEqual(self.places(country="US", region="California", area2="Los Angeles County", area3="Pasadena")["places"], [])
        self.assertEqual(len(self.ids(country="US", region="California")), 7)  # Nothing is hidden by a missing county.
        self.assertEqual(len(self.ids(country="US", region="California", area2="Alameda County")), 2)
        self.assertEqual(len(self.ids(country="US", region="California", area2="Los Angeles County", area3="Pasadena")), 1)

    def test_counts_while_searching(self):
        california = self.places(q="staff nurse", country="US", region="California")
        self.assertEqual([(p["name"], p["count"]) for p in california["places"]],
                         [("Los Angeles County", 2), ("Alameda County", 1)])
        self.assertEqual(california["unstated"], 2)  # Jobs 4 and 6 stay on the California page.
        clerk = self.places(q="clerk", country="US", region="California")
        self.assertEqual((clerk["places"], clerk["loose"], clerk["unstated"]), ([], [{"code": "Los Angeles", "name": "Los Angeles", "count": 1}], 0))
        county = self.places(q="nurse", country="US", region="California", area2="Los Angeles County")
        self.assertEqual([(p["name"], p["count"]) for p in county["places"]], [("Long Beach", 1), ("Pasadena", 1)])
        self.assertEqual(county["unstated"], 0)

    def test_search_and_place_in_either_order(self):
        # Search first: country, then state, then county, each with match counts; the words stay.
        self.assertEqual(self.places(q="nurse")["places"], [{"code": "US", "count": 5}])
        self.assertEqual(self.places(q="nurse", country="US")["level"], "state")
        county = self.places(q="nurse", country="US", region="California")
        self.assertEqual([(p["name"], p["count"]) for p in county["places"]], [("Los Angeles County", 2), ("Alameda County", 1)])
        self.assertEqual(county["unstated"], 2)
        # Place first, then search: the same result.
        self.assertEqual(len(self.ids(country="US", region="California", area2="Alameda County", q="nurse")), 1)
        self.assertEqual(len(self.ids(country="US", region="California", area2="Alameda County", q="cook")), 1)

    def test_countries_without_deeper_levels(self):
        self.assertEqual(self.places(country="IE", region="Mayo"), {"level": None, "places": [], "unstated": 0, "loose_level": None, "loose": []})
        self.assertEqual(self.places(region="California")["places"], [])  # a region needs its country

    def test_every_level_name_reads_in_every_language(self):
        """Each level a country uses has its heading in every catalog and in the page's heading list, and a
        country with its own word for a level gets it (Translation: Bundesland, 縣市, län, kraj)."""
        root = Path(__file__).resolve().parents[2] / "jobboard-frontend" / "src"
        page = (root / "components" / "SearchPlaces.tsx").read_text(encoding="utf-8")
        catalogs = {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in (root / "i18n" / "messages").glob("*.json")}
        self.assertEqual(len(catalogs), 9)
        for code, levels in PLACE_LEVELS.items():
            for level in ["region", *levels]:
                heading = f"Narrow by {level}"
                self.assertIn(f'"{heading}"', page, code)
                for language, catalog in catalogs.items():
                    self.assertTrue(catalog.get(heading), (code, language, heading))
        self.assertEqual(self.places(country="DE", region="Bayern", q="nurse")["level"], "district (Kreis)")
        self.assertEqual(catalogs["de"]["Narrow by federal state"], "Nach Bundesland eingrenzen")
        self.assertEqual(catalogs["zh-Hant"]["Narrow by city or county"], "按縣市篩選")
        self.assertEqual(catalogs["cs"]["Narrow by county (län)"], "Zúžit podle kraje")
        self.assertEqual(catalogs["cs"]["Narrow by region (kraj)"], "Zúžit podle kraje")
        self.assertEqual(PLACE_LEVELS["TW"], ["city or county", "district or township"])


if __name__ == "__main__":
    unittest.main()
