import json
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from agreed_client import agreed_client
from app import create_app
from scripts.publish_mission_editions import collect
from utils.feed_common import PublisherRateLimit
from utils.import_jobs import refresh_source
from utils.mission_editions import DAY, read_edition
from utils.source_policy import CATALOG


class PublisherChecksTests(unittest.TestCase):
    def test_backoff_survives_restart_and_keeps_previous_editions(self):
        with TemporaryDirectory() as storage, patch("scripts.publish_mission_editions.fetch_delegation") as eeas, \
                patch("scripts.publish_mission_editions.fetch_peace_corps") as corps:
            directory = Path(storage)
            prior = {"eeaslk": 5, "eeasmy": 2, "eeasnz": 3}
            for source, stamp in prior.items():
                (directory / f"{source}.json").write_text(json.dumps({"checked_at": stamp}))
            eeas.side_effect = PublisherRateLimit("www.eeas.europa.eu", "7200")
            self.assertTrue(collect(directory))
            self.assertTrue(collect(directory))
            eeas.assert_called_once_with("eeasmy")
            corps.assert_not_called()
            for source, stamp in prior.items():
                self.assertEqual(json.loads((directory / f"{source}.json").read_text())["checked_at"], stamp)
            eeas.side_effect = None
            eeas.return_value = []
            with patch("scripts.publish_mission_editions.time.time", return_value=time.time() + 7201):
                self.assertFalse(collect(directory))
            self.assertEqual([args.args[0] for args in eeas.call_args_list[1:]], ["eeasmy", "eeasnz", "eeaslk"])


class MissionEditionTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = agreed_client(self.app)
        self.source = "peacecorpstz"
        self.checked = int(time.time()) - 300
        self.job = {"id": "PC 27-01", "title": "Program Manager", "company": "Peace Corps Tanzania",
                    "country": "Tanzania", "region": "Dar es Salaam", "expires_at": self.checked + 3 * DAY,
                    "apply_url": "https://files.peacecorps.gov/documents/notice.pdf"}
        self.response = MagicMock()
        self.enterContext(patch("utils.mission_editions.fetch_response", return_value=self.response))

    def edition(self, checked, jobs):
        self.response.__enter__.return_value.json.return_value = {
            "source": self.source, "publisher": CATALOG[self.source]["site"], "checked_at": checked, "jobs": jobs}

    def publish(self):
        with self.app.app_context():
            refresh_source(self.source)

    def listings(self):
        return self.client.get("/api/jobs?country=TZ&page=1").json

    def test_hourly_rechecks_do_not_extend_a_publishers_verification_or_revive_a_withdrawal(self):
        self.edition(self.checked, [self.job])
        self.publish()
        item, = self.listings()["jobs"]
        url = f"/api/jobs/{item['id']}"
        self.assertEqual(self.client.get(url).json["expires_at"], self.job["expires_at"])
        version = self.client.get("/api/listing-version").json
        self.publish()
        with patch("time.time", return_value=self.checked + DAY):
            self.assertEqual(self.listings()["total"], 0)
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertNotEqual(version, self.client.get("/api/listing-version").json)
            self.assertEqual(next(c["count"] for c in self.client.get("/api/countries?view=directory").json if c["code"] == "TZ"), 0)
            with self.assertRaises(ValueError):
                read_edition(self.source)
            self.edition(self.checked + DAY - 5, [self.job])
            self.publish()
            self.assertEqual(self.listings()["jobs"][0]["id"], item["id"])
            self.edition(self.checked + DAY - 2, [])
            self.publish()
            self.edition(self.checked + DAY - 5, [self.job])
            self.publish()
            self.assertEqual(self.listings()["total"], 0)

    def test_invalid_or_expired_records_cannot_enter_the_live_directory(self):
        for jobs in ([dict(self.job, country="Kenya")], [dict(self.job, apply_url="https://example.org/ad")],
                     [self.job, self.job], [dict(self.job, unknown="value")]):
            self.edition(self.checked, jobs)
            with self.assertRaises(ValueError):
                read_edition(self.source)
        self.edition(self.checked + DAY, [self.job])
        with self.assertRaises(ValueError):
            read_edition(self.source)
        self.edition(self.checked, [dict(self.job, expires_at=self.checked + 10)])
        self.publish()
        self.assertEqual(self.listings()["total"], 0)
