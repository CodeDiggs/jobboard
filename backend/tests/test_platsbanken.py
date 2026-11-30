import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from requests import Response
from requests.exceptions import ChunkedEncodingError

from app import create_app
from extensions import db
from utils.import_jobs import publish_snapshot
from utils.platsbanken import AD_URL, SNAPSHOT_URL, normalize_ad


def ad(ad_id, county="Skåne län", **fields):
    return {
        "id": str(ad_id), "headline": "Fordonstekniker", "removed": False,
        "workplace_address": {"country_concept_id": "i46j_HmG_v64", "region": county},
        "employer": {"name": "Exempel AB"}, "description": {"text": "En svensk beskrivning."},
        **fields,
    }


def snapshot(*ads, status=200, media_type="application/jsonl"):
    body = b"\n".join(json.dumps(item, ensure_ascii=False).encode() if isinstance(item, dict) else item for item in ads)
    response = Response()
    response.status_code = status
    response.headers["Content-Type"] = media_type
    response._content = body
    response._content_consumed = True
    return response


class PlatsbankenTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = self.app.test_client()

    def refresh(self, response):
        with patch("utils.platsbanken.requests.get", return_value=response) as get:
            result = self.app.test_cli_runner().invoke(args=["refresh-jobs", "platsbanken"])
        self.assertEqual(get.call_args.args[0], SNAPSHOT_URL)
        self.assertTrue(get.call_args.kwargs["stream"])
        return result

    def test_country_counties_and_official_listing_details(self):
        result = self.refresh(snapshot(
            ad(1, salary_description="Lön enligt avtal"), ad(2, county=None),
            ad(3, workplace_address={"country_code": "155", "country": "Norge"}),
            {"id": "4", "removed": True}, ad(5, workplace_address={}),
        ))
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
        detail = self.client.get(f"/api/jobs/{job['id']}").json
        self.assertEqual((detail["source"], detail["description"], detail["apply_url"]),
                         ("platsbanken", "En svensk beskrivning.", AD_URL + "1"))
        self.assertEqual(normalize_ad(ad(9, workplace_address={"country_code": "199"}))["region"], "")
        self.assertIsNone(normalize_ad(ad(9, workplace_address={"country": "Finland"})))

    def test_incomplete_or_unrecognized_feed_preserves_publication(self):
        self.assertEqual(self.refresh(snapshot(ad(1))).exit_code, 0)
        previous = self.client.get("/api/jobs?country=Sweden").json
        broken_transfer = snapshot()
        def interrupted(**kwargs):
            yield json.dumps(ad(2)).encode()
            raise ChunkedEncodingError("interrupted")
        broken_transfer.iter_lines = interrupted
        for response in [snapshot(), snapshot(ad(2), b'{"id":'), snapshot({"error": "unavailable"}),
                         snapshot(ad(2), status=206), snapshot(ad(2), media_type="text/html"), broken_transfer]:
            result = self.refresh(response)
            self.assertNotEqual(result.exit_code, 0)
            self.assertEqual(self.client.get("/api/jobs?country=Sweden").json, previous)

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
        # The duplicate crosses the database batch boundary.
        self.assertEqual(self.refresh(snapshot(*ads, ad(1, headline="Ny rubrik"))).exit_code, 0)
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
            publish_snapshot("other", [{"id": "1", "title": "Another job", "country": "Germany", "region": ""}], 1)
        self.assertEqual(self.refresh(snapshot(ad(1, headline="Återpublicerad"))).exit_code, 0)
        self.assertEqual(self.client.get(f"/api/jobs/{keep_id}").json["title"], "Återpublicerad")
        self.assertEqual(self.client.get(f"/api/jobs/{first['jobs'][0]['id']}").status_code, 404)
        self.assertEqual(len(self.client.get("/api/jobs?country=Germany").json), 1)
        for query in ("page=zero", "page=-1", "page_size=0", "page_size=101"):
            self.assertEqual(self.client.get("/api/jobs?" + query).status_code, 400)
