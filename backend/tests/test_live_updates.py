import json
import sqlite3
import time
import unittest
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import StreamCursor
from utils.forem import LINK, ZONE, refresh_forem, store_collection
from utils.import_jobs import publish_snapshot
from utils.listing_version import mark_listings_changed
from utils.platsbanken_stream import refresh_changes


class LiveListingTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.sidecar = root / "leforem.db"
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(root / "jobs.db"),
                               "FOREM_COLLECTION_PATH": self.sidecar})
        self.client = agreed_client(self.app)
        self.now = int(time.time()) - 100
        self.row = {"id": "100", "country": "Sweden", "region": "Skåne län", "title": "First"}

    def version(self):
        return self.client.get("/api/listing-version").json["revision"]

    def publish(self, rows, seconds):
        with self.app.app_context():
            publish_snapshot("platsbanken", rows, seconds * 1_000_000_000)

    def delta(self, events, end):
        with self.app.app_context(), patch("utils.platsbanken_stream.time.time", return_value=end + 5), \
                patch("utils.platsbanken_stream.fetch_events", return_value=events):
            return refresh_changes()

    def event(self, ref, title, stamp, code="199"):
        return {"id": str(ref), "timestamp": stamp, "removed": False, "headline": title,
                "workplace_address": {"country_code": code, "region": "Stockholms län"}}

    def test_durable_changes_rollback_noop_and_time_only_expiry(self):
        first = self.version()
        row = dict(self.row, expires_at=self.now + 135)
        self.publish([row], self.now)
        added = self.version()
        self.assertNotEqual(first, added)
        self.publish([row], self.now + 1)
        self.assertEqual(added, self.version())
        with self.app.app_context():
            mark_listings_changed()
            db.session.rollback()
        self.assertEqual(added, self.version())
        with patch("time.time", return_value=self.now + 135):
            self.assertNotEqual(self.version(), added)
            self.assertEqual(self.client.get("/api/jobs?country=SE&page=1").json["total"], 0)

    def test_deltas_apply_newest_event_and_only_withdraw_changed_ids(self):
        self.publish([self.row, dict(self.row, id="101", title="Unchanged")], self.now)
        before = self.client.get("/api/jobs?country=SE&page=1").json
        first_id = next(j["id"] for j in before["jobs"] if j["title"] == "First")
        self.delta([self.event(100, "Updated", 900), self.event(100, "Older", 850),
                    self.event(102, "New", 950)], self.now + 10)
        updated = self.client.get("/api/jobs/" + str(first_id)).json
        self.assertEqual(updated["title"], "Updated")
        self.assertEqual(self.client.get("/api/jobs?country=SE&page=1").json["total"], 3)
        version = self.version()
        self.delta([], self.now + 20)
        self.assertEqual(version, self.version())
        self.delta([{"id": "100", "timestamp": 1000, "removed": True},
                    self.event(102, "Moved abroad", 1050, "FI")], self.now + 30)
        self.assertEqual(self.client.get("/api/jobs/" + str(first_id)).status_code, 404)
        self.assertEqual(self.client.get("/api/jobs?country=SE&page=1").json["total"], 1)

    def test_incomplete_stream_and_concurrent_new_snapshot(self):
        self.publish([self.row], self.now)
        def truncated():
            yield self.event("120", "Partial", 70)
            raise ValueError("truncated")
        with self.assertRaises(ValueError):
            self.delta(truncated(), self.now + 10)
        with self.app.app_context():
            self.assertIsNone(db.session.get(StreamCursor, "platsbanken"))
        def replaced():
            self.publish([dict(self.row, title="Full reconciliation")], self.now + 15)
            yield self.event("100", "Old delta", 100)
        self.delta(replaced(), self.now + 20)
        self.assertEqual(self.client.get("/api/jobs?country=SE&page=1").json["jobs"][0]["title"], "Full reconciliation")

    def test_verified_move_abroad_and_withdrawal_keep_one_publisher_id(self):
        self.publish([self.row], self.now)
        original = self.client.get("/api/jobs?country=SE&page=1").json["jobs"][0]["id"]
        event = self.event(100, "Mechanic in Norway", 1000)
        event.update(workplace_address={"country": "Norge", "country_concept_id": "QJgN_Zge_BzJ"},
                     employer={"name": "Workshop"}, application_deadline="2099-01-01T23:59:59")
        self.delta([event], self.now + 10)
        self.assertEqual(self.client.get("/api/jobs?country=SE&page=1").json["total"], 0)
        self.assertEqual(self.client.get("/api/jobs?country=NO&page=1").json["jobs"][0]["id"], original)
        self.delta([{"id": "100", "timestamp": 1100, "removed": True}], self.now + 20)
        self.assertEqual(self.client.get(f"/api/jobs/{original}").status_code, 404)

    def test_belgian_export_changes_during_same_publisher_edition(self):
        day = datetime.now(ZONE).date()
        item = {"numerooffreforem": "12", "titreoffre": "Before", "nomemployeur": "Employer",
                "datedebutdiffusion": day.isoformat(), "datefindiffusion": (day + timedelta(days=1)).isoformat(),
                "lieuxtravailregionnuts": ["BE"], "url": LINK + "12"}
        published = "2026-11-30T12:00:00+00:00"
        # Existing deployments have a publication table with only an edition.
        with sqlite3.connect(self.sidecar) as old:
            old.execute("CREATE TABLE publication (edition TEXT NOT NULL)")
            old.execute("INSERT INTO publication VALUES (?)", (published,))
        def response(url, **kwargs):
            result = MagicMock()
            with_result = result.__enter__.return_value
            if url.endswith("/exports/json"):
                with_result.iter_content.return_value = [json.dumps([item]).encode()]
            else:
                with_result.json.return_value = {"metas": {"default": {
                    "license": "CC BY-SA 4.0", "publisher": "Le Forem", "data_processed": published}}}
            return result
        with self.app.app_context(), patch("utils.forem.fetch_response", side_effect=response):
            refresh_forem()
            first = self.sidecar.stat().st_mtime_ns
            refresh_forem()
            self.assertEqual(first, self.sidecar.stat().st_mtime_ns)
            item["titreoffre"] = "After"
            refresh_forem()
        self.assertEqual(self.client.get("/api/collections/leforem/12").json["title"], "After")

    def test_separate_belgian_pages_reuse_credit_dates_and_atomicity(self):
        day = datetime.now(ZONE).date()
        def ad(ref, regions, ends):
            return {"numerooffreforem": str(ref), "titreoffre": f"Vacancy {ref}", "nomemployeur": "Employer",
                    "datedebutdiffusion": day.isoformat(), "datefindiffusion": ends.isoformat(),
                    "lieuxtravailregionnuts": regions, "url": LINK + str(ref)}
        rows = [ad(1, ["BE", "BE2", "BE3"], day + timedelta(days=1)),
                ad(2, ["BE", "BE1"], day), ad(3, ["FR"], day + timedelta(days=1))]
        before = self.version()
        store_collection(self.sidecar, BytesIO(json.dumps(rows).encode()), "2026-11-30T12:00:00+00:00")
        after = self.version()
        self.assertNotEqual(after, before)
        with self.assertRaises(ValueError):
            store_collection(self.sidecar, BytesIO(b'{"error":"partial"}'), "2026-12-01T12:00:00+00:00")
        self.assertEqual(self.version(), after)
        for region in ("Wallonia", "Flanders"):
            page = self.client.get("/api/collections/leforem", query_string={"region": region}).json
            self.assertEqual(page["total"], 1)
        self.assertEqual(self.client.get("/api/collections/leforem?region=Brussels-Capital+Region").json["total"], 0)
        self.assertEqual(self.client.get("/api/collections/leforem/2").status_code, 404)
        self.assertEqual(self.client.get("/api/collections/leforem/1").json["apply_url"], LINK + "1")
        download = self.client.get("/api/collections/leforem/download")
        self.assertIn('rel="license"', download.headers["Link"])
        self.assertEqual(json.loads(download.data)["terms_url"], "https://creativecommons.org/licenses/by-sa/4.0/")
        self.assertEqual(self.client.get("/api/jobs?country=BE&page=1").json["total"], 0)
        be = next(c for c in self.client.get("/api/countries?view=directory").json if c["code"] == "BE")
        self.assertEqual((be["count"], be["has_domestic_source"]), (1, True))
