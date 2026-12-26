import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import date
from unittest.mock import MagicMock, patch

from utils import public_datasets
from utils.public_datasets import fetch_czechia, fetch_latvia, latvian_municipality
from utils.usajobs_feed import japan_prefecture, normalize

DISTRICTS = {"polozky": [
    {"id": "Okres/3100", "kodLau": "CZ0100", "kraj": "Kraj/19"},
    {"id": "Okres/3201", "kodLau": "CZ0201", "kraj": "Kraj/27"},
    {"id": "Okres/3702", "kodLau": "CZ0642", "kraj": "Kraj/116"},
    {"id": "Okres/0000", "kraj": "Kraj/999"},
]}


def czech_row(ref, mode, *districts):
    return {"portalId": ref, "referencniCislo": f"R{ref}", "expirace": None, "pozadovanaProfese": {"cs": "Mechanik"},
            "zverejnovat": {"id": "ZverejnovatVpm/" + mode}, "typMzdy": {"id": "TypMzdy/mesic"},
            "zamestnavatel": {"nazev": "Private employer"},
            "mistoVykonuPrace": {"adresaText": "Private address", "okresy": [{"id": d} for d in districts]}}


def czech_feed(rows, districts=DISTRICTS):
    def fetch(url, **kwargs):
        reply = MagicMock()
        if url == public_datasets.CZ_DISTRICTS_URL:
            if districts is None:
                raise OSError("codelist unavailable")
            reply.__enter__.return_value.json.return_value = districts
        else:
            reply.__enter__.return_value.raw = io.BytesIO(json.dumps({"polozky": rows}).encode())
        return reply
    with patch("utils.public_datasets.fetch_response", side_effect=fetch):
        return {job["id"]: job for job in fetch_czechia()}


class CzechRegionTests(unittest.TestCase):
    def test_published_modes_get_the_region_of_their_districts(self):
        jobs = czech_feed([czech_row(1, "ano", "Okres/3201"), czech_row(2, "anoeu", "Okres/3702", "Okres/3100", "Okres/3201"),
                           czech_row(3, "ano", "Okres/3201", "Okres/3201"), czech_row(4, "ano")])
        self.assertEqual((jobs["1"]["region"], jobs["1"]["locations"]), ("Středočeský kraj", []))
        self.assertEqual((jobs["2"]["region"], jobs["2"]["locations"]),
                         ("Jihomoravský kraj", [("Czechia", "Hlavní město Praha"), ("Czechia", "Středočeský kraj")]))
        self.assertEqual((jobs["3"]["region"], jobs["3"]["locations"]), ("Středočeský kraj", []))
        self.assertEqual(jobs["4"]["region"], "")
        self.assertNotIn("Private", json.dumps(jobs, ensure_ascii=False))

    def test_records_without_employer_details_and_unknown_codes_stay_without_a_region(self):
        jobs = czech_feed([czech_row(1, "anosp", "Okres/3201"), czech_row(2, "ano", "Okres/0000", "Okres/9999"),
                           czech_row(3, "ne", "Okres/3201")])
        self.assertEqual(sorted(jobs), ["1", "2"])
        self.assertEqual({job["region"] for job in jobs.values()}, {""})
        self.assertEqual({len(job["locations"]) for job in jobs.values()}, {0})

    def test_a_missing_codelist_with_no_earlier_copy_fails_the_refresh_instead_of_blanking_regions(self):
        for districts in (None, {"polozky": "broken"}, [], {"polozky": [{"id": "Okres/0000", "kraj": "Kraj/999"}]}):
            with self.assertRaisesRegex(ValueError, "previous Czech listings"):
                czech_feed([czech_row(1, "ano", "Okres/3201")], districts)

    def test_a_failed_codelist_fetch_reuses_the_last_good_copy(self):
        with TemporaryDirectory() as folder, patch("utils.public_datasets.czech_district_cache",
                                                   return_value=Path(folder) / "mpsv-okresy.json"):
            self.assertEqual(czech_feed([czech_row(1, "ano", "Okres/3201")])["1"]["region"], "Středočeský kraj")
            for districts in (None, {"polozky": "broken"}):
                jobs = czech_feed([czech_row(1, "ano", "Okres/3201"), czech_row(2, "anosp", "Okres/3201")], districts)
                self.assertEqual((jobs["1"]["region"], jobs["2"]["region"]), ("Středočeský kraj", ""))


class LatvianMunicipalityTests(unittest.TestCase):
    def test_only_the_municipality_or_state_city_is_kept(self):
        cases = {
            "Dzelzceļa iela 5, Valmiera, Valmieras nov.": "Valmieras novads",
            "Čiekurkalna 1. līnija 1 k-2, Rīga": "Rīga",
            "Brīvības iela 1, Rīga, LV-1010": "Rīga",
            "Kalna iela 3, Ķekavas pag., Ķekavas novads": "Ķekavas novads",
            "Rīga": "Rīga", "Ogres nov.": "Ogres novads",
            "Brīvības iela 10": "", "Some Building": "", "Iela 4, 12": "", "": "", None: "",
        }
        for place, region in cases.items():
            with self.subTest(place=place):
                self.assertEqual(latvian_municipality(place), region)

    def test_feed_rows_carry_the_municipality_and_no_street(self):
        records = [{"_id": 1, "Vakances_Nr": "A1", "Vakances_nosaukums": "Pavārs", "Pieteiksanas_termins": None,
                    "Vieta": "Dzelzceļa iela 5, Valmiera, Valmieras nov."}]
        reply = MagicMock()
        reply.__enter__.return_value.json.return_value = {"success": True, "result": {"total": 1, "records": records}}
        with patch("utils.public_datasets.fetch_response", return_value=reply):
            jobs = list(fetch_latvia())
        self.assertEqual(jobs[0]["region"], "Valmieras novads")
        self.assertNotIn("Dzelzceļa", json.dumps(jobs, ensure_ascii=False))


class JapanBasePrefectureTests(unittest.TestCase):
    def test_known_base_towns_give_a_prefecture_and_others_none(self):
        cases = {"Kadena AB": "Okinawa", "Camp Foster": "Okinawa", "Yokosuka": "Kanagawa", "Camp Zama": "Kanagawa",
                 "MCAS Iwakuni": "Yamaguchi", "Sasebo": "Nagasaki", "Misawa Air Base": "Aomori",
                 "Yokota Air Base": "Tokyo", "Osaka": "", "Kingsville": "", "": "", None: ""}
        for city, prefecture in cases.items():
            with self.subTest(city=city):
                self.assertEqual(japan_prefecture(city), prefecture)

    def test_overseas_announcements_use_the_city_only_for_japan_without_a_state(self):
        row = {"usajobsControlNumber": 9, "positionTitle": "Firefighter", "positionOpeningStatus": "Accepting applications",
               "positionOpenDate": "2026-01-01", "positionCloseDate": "2027-01-01",
               "positionLocations": [{"positionLocationCountry": "Japan", "positionLocationCity": "Kadena AB"},
                                     {"positionLocationCountry": "Japan", "positionLocationCity": "Osaka"},
                                     {"positionLocationCountry": "Korea, South", "positionLocationCity": "Yokosuka"},
                                     {"positionLocationCountry": "Japan", "positionLocationState": "Kanagawa",
                                      "positionLocationCity": "Sasebo"}]}
        job = normalize(row, date(2026, 12, 1))
        self.assertEqual((job["country"], job["region"]), ("Japan", "Okinawa"))
        self.assertIn(("Japan", ""), job["locations"])
        self.assertIn(("Japan", "Kanagawa"), job["locations"])
        self.assertNotIn(("Japan", "Nagasaki"), job["locations"])
        self.assertFalse(any(country != "Japan" and region for country, region in job["locations"]))
