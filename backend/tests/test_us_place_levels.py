import unittest
from datetime import date
from unittest.mock import MagicMock, patch

from utils import us_places
from utils.public_datasets import fetch_nyc
from utils.us_places import borough, parse_place_counties, place_name, town_area
from utils.usajobs_feed import normalize

HEADER = "STATE|STATEFP|COUNTYFP|COUNTYNAME|PLACEFP|PLACENS|PLACENAME|TYPE|CLASSFP|FUNCSTAT\n"
ROWS = [
    "CA|06|037|Los Angeles County|56000|02411394|Pasadena city|INCORPORATED PLACE|C1|A",
    "TX|48|113|Dallas County|19000|02410288|Dallas city|INCORPORATED PLACE|C1|A",
    "TX|48|085|Collin County|19000|02410288|Dallas city|INCORPORATED PLACE|C1|A",
    "NY|36|005|Bronx County|51000|02395220|New York city|INCORPORATED PLACE|C1|A",
    "NY|36|047|Kings County|51000|02395220|New York city|INCORPORATED PLACE|C1|A",
    "NC|37|051|Cumberland County|24260|02402488|Fort Bragg CDP|CENSUS DESIGNATED PLACE|U1|S",
    "TN|47|037|Davidson County|52006|02405092|Nashville-Davidson metropolitan government (balance)|INCORPORATED PLACE|C7|A",
    "NM|35|039|Rio Arriba County|25170|02410435|Española city|INCORPORATED PLACE|C1|A",
    "WA|53|067|Thurston County|01990|00000001|Lacey city|INCORPORATED PLACE|C1|A",
    "IN|18|011|Boone County|00000|00000002|Washington town|INCORPORATED PLACE|C1|A",
    "IN|18|027|Daviess County|80306|00000003|Washington city|INCORPORATED PLACE|C1|A",
    "PR|72|127|San Juan Municipio|76770|02414870|San Juan zona urbana|CENSUS DESIGNATED PLACE|U1|S",
]
FILLER = [f"WY|56|001|Albany County|{n:05d}|0|Place{n} CDP|CENSUS DESIGNATED PLACE|U1|S" for n in range(10000)]
COUNTIES = parse_place_counties(HEADER + "\n".join(ROWS + FILLER))


def opening(*stations):
    return {"usajobsControlNumber": 9, "positionTitle": "Specialist", "positionOpeningStatus": "Accepting applications",
            "positionOpenDate": "2026-01-01", "positionCloseDate": "2027-01-01",
            "positionLocations": [{"positionLocationCountry": "United States", "positionLocationState": state,
                                   "positionLocationCity": city} for state, city in stations]}


class CensusPlaceCountyTests(unittest.TestCase):
    def test_place_names_lose_only_their_census_description(self):
        self.assertEqual(place_name("Pasadena city"), "Pasadena")
        self.assertEqual(place_name("Fort Bragg CDP"), "Fort Bragg")
        self.assertEqual(place_name("Nashville-Davidson metropolitan government (balance)"), "Nashville-Davidson")
        self.assertEqual(place_name("Town and Country city"), "Town and Country")
        self.assertEqual(place_name("Boise City city"), "Boise City")

    def test_county_only_where_every_same_named_place_lies_in_one_county(self):
        self.assertEqual(COUNTIES["California"]["pasadena"], ["Los Angeles County", "Pasadena"])
        self.assertEqual(COUNTIES["Texas"]["dallas"], ["", "Dallas"])
        self.assertEqual(COUNTIES["Indiana"]["washington"][0], "")
        self.assertEqual(COUNTIES["New Mexico"]["espanola"], ["Rio Arriba County", "Española"])
        self.assertNotIn("Puerto Rico", COUNTIES)

    def test_a_short_or_unknown_list_is_refused(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            parse_place_counties(HEADER + "\n".join(ROWS))
        with self.assertRaisesRegex(ValueError, "layout"):
            parse_place_counties("A|B\n1|2")

    def test_towns_and_counties(self):
        self.assertEqual(town_area("California", "Pasadena", COUNTIES), ["Los Angeles County", "Pasadena"])
        self.assertEqual(town_area("Texas", "Dallas", COUNTIES), [None, "Dallas"])
        self.assertEqual(town_area("North Carolina", "Ft. Bragg", COUNTIES), ["Cumberland County", "Fort Bragg"])
        self.assertEqual(town_area("New Mexico", "Espanola", COUNTIES), ["Rio Arriba County", "Española"])
        self.assertEqual(town_area("New York", "New York", COUNTIES), [None, "New York City"])
        self.assertEqual(town_area("New York", "Brooklyn", COUNTIES), ["Kings County", "Brooklyn"])
        for city in ("Multiple Locations", "Anywhere in the U.S.", "", None):
            self.assertIsNone(town_area("Texas", city, COUNTIES))
        self.assertIsNone(town_area("Oregon", "Pasadena", COUNTIES))
        self.assertIsNone(town_area("California", "Pasadena", {}))

    def test_lookup_falls_back_to_nothing_when_the_census_list_is_unavailable(self):
        with patch("utils.us_places.fetch_response", side_effect=OSError("down")):
            self.assertEqual(us_places.place_counties(), {})


class UsajobsAreaTests(unittest.TestCase):
    def test_each_town_keeps_its_own_area_and_places_stay_per_state(self):
        job = normalize(opening(("California", "Pasadena"), ("Texas", "Dallas"), ("California", "Pasadena"),
                                ("Texas", "Multiple Locations"), ("Washington", "Lacey")), date(2026, 12, 1), COUNTIES)
        self.assertEqual((job["country"], job["region"]), ("USA", "California"))
        self.assertEqual(job["locations"], [("USA", "Texas"), ("USA", "Washington")])
        self.assertEqual(job["areas"], [["Los Angeles County", "Pasadena"], [None, "Dallas"], ["Thurston County", "Lacey"]])

    def test_two_towns_in_one_state_repeat_that_state(self):
        job = normalize(opening(("Texas", "Dallas"), ("California", "Pasadena"), ("Texas", "Austin")),
                        date(2026, 12, 1), dict(COUNTIES, Texas={"dallas": ["", "Dallas"], "austin": ["Travis County", "Austin"]}))
        self.assertEqual([(job["country"], job["region"]), *job["locations"]],
                         [("USA", "Texas"), ("USA", "Texas"), ("USA", "California")])
        self.assertEqual(job["areas"], [[None, "Dallas"], ["Travis County", "Austin"], ["Los Angeles County", "Pasadena"]])

    def test_no_areas_without_the_list_or_a_known_town(self):
        for counties in (None, {}):
            job = normalize(opening(("California", "Pasadena"), ("California", "Pasadena")), date(2026, 12, 1), counties)
            self.assertNotIn("areas", job)
            self.assertEqual(job["locations"], [])
        stated = normalize(opening(("Texas", "Nationwide")), date(2026, 12, 1), COUNTIES)
        self.assertNotIn("areas", stated)


class NycBoroughTests(unittest.TestCase):
    def test_borough_only_when_the_work_location_names_it(self):
        named = {"198 E161St Street Bronx N.Y.": "Bronx", "1910 Monterey Ave., Bronx": "Bronx",
                 "1075 Ralph Avenue Bklyn, N.Y.": "Brooklyn", "30-30 Thomson Ave L I City Qns": "Queens",
                 "31-00 47 Ave, 3 FL, LIC NY": "Queens", "10 Richmond Terrace, Staten Island, NY": "Staten Island"}
        for text, expected in named.items():
            self.assertEqual(borough(text), expected, text)
        for text in ("55 Water St Ny Ny", "1 Centre St., N.Y.", "24-55 Bklyn Qns Expy Woodside", "Rikers Island",
                     "75-20 Astoria Blvd", "88-11 165 Street Jamaica", "Emergency Services", ""):
            self.assertIsNone(borough(text), text)

    def test_jobs_nyc_rows_carry_borough_or_city_but_never_the_address(self):
        rows = [{"row_id": "a", "job_id": "1", "business_title": "Clerk", "agency": "DCAS",
                 "work_location": "1075 Ralph Avenue Bklyn, N.Y."},
                {"row_id": "b", "job_id": "2", "business_title": "Clerk", "agency": "DCAS",
                 "work_location": "55 Water St Ny Ny"}]
        def reply(url, params):
            value = MagicMock()
            value.__enter__.return_value = value
            value.json.return_value = [{"total": "2"}] if params["$select"].startswith("count") else rows
            return value
        with patch("utils.public_datasets.fetch_response", side_effect=reply):
            jobs = list(fetch_nyc())
        self.assertEqual([job["areas"] for job in jobs], [[["Kings County", "Brooklyn"]], [[None, "New York City"]]])
        self.assertFalse(any("Ralph" in str(job) or "Water St" in str(job) for job in jobs))
