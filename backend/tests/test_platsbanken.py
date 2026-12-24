import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from requests.exceptions import ChunkedEncodingError

from agreed_client import agreed_client, ready_applicant
from app import create_app
from extensions import db
from utils.import_jobs import publish_snapshot
from utils.platsbanken import AD_URL, normalize_ad


def ad(ad_id, county="Skåne län", **fields):
    return {
        "id": str(ad_id), "publication_date": "2025-01-01T12:00:00", "headline": "Fordonstekniker", "removed": False,
        "workplace_address": {"country_concept_id": "i46j_HmG_v64", "region": county},
        "employer": {"name": "Exempel AB"}, "description": {"text": "En svensk beskrivning."},
        **fields,
    }


def search_results(ads):
    def search(session, **params):
        rows = [a for a in ads if params.get("published-after", "") <= a["publication_date"] <= params["published-before"]]
        rows.sort(key=lambda a: a["publication_date"] if params["sort"] == "pubdate-asc" else a["id"])
        offset = params.get("offset", 0)
        return len(rows), rows[offset:offset + params["limit"]]
    return search


class PlatsbankenTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = agreed_client(self.app)

    def refresh(self, ads):
        with patch("utils.platsbanken._search", side_effect=search_results(ads)):
            return self.app.test_cli_runner().invoke(args=["refresh-jobs", "platsbanken"])

    def test_country_counties_and_official_listing_details(self):
        result = self.refresh([ad(1, salary_description="Lön enligt avtal"), ad(2, county=None)])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Published 2", result.output)
        counts = {c["name"]: c["count"] for c in self.client.get("/api/countries?counts=1").json}
        self.assertEqual(counts["Sweden"], 2)
        self.assertEqual(self.client.get("/api/regions?country=Sweden").json, ["Skåne län"])
        page = self.client.get("/api/jobs", query_string={"country": "Sweden", "region": "Skåne län", "page": 1}).json
        self.assertEqual(page["total"], 1)
        job = page["jobs"][0]
        self.assertNotIn("description", job)
        self.assertNotIn("apply_url", job)
        self.assertEqual((job["company"], job["salary"], job["salary_text"]), ("Exempel AB", None, "Lön enligt avtal"))
        self.assertIsNone(self.client.get(f"/api/jobs/{job['id']}").json["apply_url"])
        with ready_applicant():
            detail = self.client.get(f"/api/jobs/{job['id']}").json
        self.assertEqual((detail["source"], detail["description"], detail["application_method"], detail["apply_url"]),
                         ("platsbanken", "En svensk beskrivning.", "publisher", AD_URL + "1"))
        self.assertEqual(normalize_ad(ad(9, workplace_address={"country_code": "199"}))["region"], "")
        self.assertIsNone(normalize_ad(ad(9, workplace_address={"country": "Finland"})))
        self.assertIsNone(normalize_ad({"id": "4", "removed": True}))

    def test_incomplete_or_unrecognized_feed_preserves_publication(self):
        self.assertEqual(self.refresh([ad(1)]).exit_code, 0)
        previous = self.client.get("/api/jobs?country=SE").json
        for broken in ((1, []), (2, [ad(2), ad(2)]), (1, [ad(2, workplace_address={})]),
                       (1, [{"error": "unavailable"}]), ChunkedEncodingError("interrupted")):
            def search(session, **params):
                if params["limit"] == 1:
                    return 1, [ad(1)]
                if isinstance(broken, Exception):
                    raise broken
                return broken
            with patch("utils.platsbanken._search", side_effect=search):
                result = self.app.test_cli_runner().invoke(args=["refresh-jobs", "platsbanken"])
                self.assertNotEqual(result.exit_code, 0)
                self.assertEqual(self.client.get("/api/jobs?country=SE").json, previous)

    def test_verified_overseas_workplaces_share_one_ad_and_link(self):
        cyprus = {"country_concept_id": "EDUL_5Zh_4bg", "country": "Cypern", "country_code": "43"}
        aland = {"country_concept_id": "bUNp_6HW_Vbn", "country": "Åland", "country_code": "246"}
        record = ad(91, headline="Veterinär – Åland", workplace_address=aland,
                    workplace_addresses=[aland, cyprus, cyprus], description={"text": "Second work location: Limassol, Cyprus."},
                    application_deadline="2099-01-01T23:59:59")
        self.assertEqual(self.refresh([ad(1), record]).exit_code, 0)
        primary, = self.client.get("/api/jobs?country=AX").json
        other, = self.client.get("/api/jobs?country=CY").json
        self.assertEqual(primary["id"], other["id"])
        self.assertEqual((primary["apply_url"], primary["apply_gate"]), (None, "account_resume"))
        with ready_applicant():
            self.assertEqual(self.client.get(f"/api/jobs/{primary['id']}").json["apply_url"], AD_URL + "91")
        self.assertEqual(len(primary["locations"]), 2)
        self.assertEqual(len(self.client.get("/api/jobs?country=SE").json), 1)
        self.assertEqual(self.client.get("/api/jobs?country=FI").json, [])
        record.pop("workplace_addresses")
        record["workplace_address"] = cyprus
        record["headline"] = "Säljare på Cypern"
        self.assertEqual(self.refresh([ad(1), record]).exit_code, 0)
        self.assertEqual(self.client.get("/api/jobs?country=CY").json[0]["id"], primary["id"])
        self.assertEqual(self.client.get("/api/jobs?country=AX").json, [])

    def test_foreign_location_needs_a_matching_workplace_and_deadline(self):
        address = {"country_concept_id": "Co3h_1xq_Cwb", "country": "Danmark", "country_code": "44"}
        record = ad(18, workplace_address=address, headline="Solutions Consultant with Danish and English",
                    description={"text": "Our employer has offices in Denmark. The role is based in Sofia, Bulgaria."},
                    application_deadline="2099-01-01T23:59:59")
        self.assertIsNone(normalize_ad(record))
        record["description"] = {"text": "The position is based in Dalmose, Denmark."}
        self.assertEqual(normalize_ad(record)["country"], "Denmark")
        for excluded in ({"workplace_address": {"country_code": "44", "country": "Danmark"}},
                         {"workplace_address": {**address, "country": "Bulgaria"}},
                         {"workplace_model": {"concept_id": "L4T8_Z9y_DkN"}},
                         {"headline": "Fully remote commercial representative in Denmark"},
                         {"application_deadline": None}, {"employer": {}},
                         {"application_details": {"url": "https://www.topcv.vn/job/test"}}):
            self.assertIsNone(normalize_ad({**record, **excluded}))

    def test_onsite_city_needs_independent_workplace_and_country_evidence(self):
        address = {"country_concept_id": "5HZv_9h6_oEx", "country": "Förenade arabemiraten"}
        description = "Employment at a specialist hospital in Abu Dhabi. Abu Dhabi, the UAE’s capital, has a large clinic."
        record = ad(35, workplace_address=address, headline="Specialist wanted in Abu Dhabi",
                    workplace_model={"concept_id": "ZxwM_gtz_n61"}, description={"text": description},
                    application_deadline="2099-01-01T23:59:59")
        result = normalize_ad(record)
        self.assertEqual((result["country"], result["region"]), ("United Arab Emirates", "Abu Dhabi"))
        second = {**record, "headline": "Museum educator in Copenhagen",
                  "workplace_address": {"country_concept_id": "Co3h_1xq_Cwb", "country": "Danmark"},
                  "description": {"text": "The role is based in Copenhagen. Copenhagen, the capital of Denmark, is our home."}}
        self.assertEqual(normalize_ad(second)["region"], "Copenhagen")
        for change in ({"workplace_model": {}}, {"workplace_model": {"concept_id": "L4T8_Z9y_DkN"}},
                       {"headline": "Specialist wanted in Dubai"}, {"removed": True}, {"application_deadline": None},
                       {"workplace_address": {**address, "city": "Dubai"}}, {"workplace_address": second["workplace_address"]},
                       {"description": {"text": description.replace("Employment at a specialist hospital", "Interviews")}},
                       {"description": {"text": "Fully remote. " + description}}):
            with self.subTest(change=change):
                self.assertIsNone(normalize_ad({**record, **change}))

    def test_search_windows_preserve_boundary_seconds_across_countries(self):
        from unittest.mock import MagicMock
        from utils.platsbanken import _current_ads, _search
        first = "2026-04-01T12:00:00"
        last = "2026-04-01T12:00:01"
        ads = [ad(i, publication_date=first if i <= 3 else last) for i in range(1, 5)]
        with patch("utils.platsbanken._search", side_effect=search_results(ads)), \
                patch("utils.platsbanken.PAGE_SIZE", 2):
            rows = list(_current_ads(None, last))
        self.assertCountEqual([a["id"] for a in rows], ["1", "2", "3", "4"])
        session = MagicMock()
        response = session.get.return_value.__enter__.return_value
        response.status_code = 200
        response.json.return_value = {"hits": [], "total": {"value": 0}}
        self.assertEqual(_search(session, limit=1), (0, []))
        self.assertNotIn("country", session.get.call_args.kwargs["params"])
        response.status_code = 206
        with self.assertRaises(ValueError):
            _search(session, limit=1)

    def test_sqlite_readers_see_last_snapshot_during_large_publication(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "jobs.db"
            app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(path)})
            row = normalize_ad(ad(1))
            observed = []

            def incoming():
                for i in range(751):
                    if i == 750:
                        # Three flushed batches exceed SQLite's default page cache.
                        reader = sqlite3.connect(path, timeout=0.5)
                        try:
                            observed.append(reader.execute("SELECT count(*) FROM job_origin WHERE active").fetchone()[0])
                        finally:
                            reader.close()
                    yield dict(row, id=str(i + 1), description="x" * 16000)

            with app.app_context():
                try:
                    publish_snapshot("platsbanken", [row], 1)
                    publish_snapshot("platsbanken", incoming(), 2)
                    self.assertEqual(observed, [1])
                finally:
                    db.session.remove()
                    db.engine.dispose()

    def test_batched_refresh_and_page_navigation(self):
        ads = [ad(i, county="Stockholms län" if i % 2 else "Skåne län") for i in range(1, 266)]
        self.assertEqual(self.refresh(ads).exit_code, 0)
        first = self.client.get("/api/jobs?country=Sweden&page=1").json
        last = self.client.get("/api/jobs?country=Sweden&page=99").json
        self.assertEqual((len(first["jobs"]), first["total"], first["pages"]), (100, 265, 3))
        self.assertEqual((len(last["jobs"]), last["page"]), (65, 3))
        self.assertTrue({j["id"] for j in first["jobs"]}.isdisjoint(j["id"] for j in last["jobs"]))
        legacy = self.client.get("/api/aggregate/all?country=Sweden")
        self.assertTrue(legacy.is_streamed)
        self.assertEqual(len(legacy.json), 265)
        self.assertIn("description", legacy.json[-1])
        keep_id = last["jobs"][-1]["id"]
        with self.app.app_context():
            publish_snapshot("nva", [{"id": "1", "title": "Another job", "country": "Germany", "region": ""}], 1)
        self.assertEqual(self.refresh([ad(1, headline="Återpublicerad")]).exit_code, 0)
        self.assertEqual(self.client.get(f"/api/jobs/{keep_id}").json["title"], "Återpublicerad")
        self.assertEqual(self.client.get(f"/api/jobs/{first['jobs'][0]['id']}").status_code, 404)
        self.assertEqual(len(self.client.get("/api/jobs?country=Germany").json), 1)
        for query in ("page=zero", "page=-1", "page_size=0", "page_size=101"):
            self.assertEqual(self.client.get("/api/jobs?" + query).status_code, 400)
