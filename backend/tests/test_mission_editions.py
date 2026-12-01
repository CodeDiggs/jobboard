import time
import unittest
from unittest.mock import MagicMock, patch

from app import create_app
from utils.import_jobs import refresh_source
from utils.mission_editions import DAY, read_edition
from utils.source_policy import CATALOG


class MissionEditionTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = self.app.test_client()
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
