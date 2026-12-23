import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import check_source_freshness as watch


def reply(status, stale=(), sources=None):
    sources = sources or {s: {"status": "stale", "age_minutes": 200, "interval_minutes": 15} for s in stale}
    sources.setdefault("ok_feed", {"status": "ok", "age_minutes": 3, "interval_minutes": 60})
    return Mock(status_code=status, json=lambda: {"status": "stale" if stale else "ok", "checked": len(sources),
                                                   "stale": list(stale), "sources": sources},
                raise_for_status=lambda: None)


class SourceFreshnessWatchTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = Path(self.enterContext(tempfile.TemporaryDirectory())) / "s.json"
        self.enterContext(patch.object(watch.time, "sleep"))

    def run_watch(self, *replies):
        with patch.object(watch.requests, "get", side_effect=list(replies)), \
                patch.object(sys, "argv", ["watch", "--snapshot", str(self.snapshot)]):
            return watch.main()

    def test_not_deployed_yet_is_quiet_and_keeps_no_snapshot(self):
        self.assertEqual(self.run_watch(reply(404)), 0)
        self.assertFalse(self.snapshot.exists())

    def test_each_break_is_flagged_once_and_recovery_clears_it(self):
        self.assertEqual(self.run_watch(reply(200, ["eucareers"])), 1)
        self.assertEqual(self.run_watch(reply(200, ["eucareers"])), 0)
        self.assertEqual(self.run_watch(reply(200, ["eucareers", "rcnbq"])), 1)
        self.assertEqual(json.loads(self.snapshot.read_text())["stale"], ["eucareers", "rcnbq"])
        self.assertEqual(self.run_watch(reply(200)), 0)
        self.assertEqual(self.run_watch(reply(200, ["rcnbq"])), 1)

    def test_a_release_swap_is_retried_and_a_lasting_outage_keeps_the_baseline(self):
        self.assertEqual(self.run_watch(reply(200, ["eucareers"])), 1)
        self.assertEqual(self.run_watch(reply(502), reply(502), reply(200, ["eucareers"])), 0)
        self.assertEqual(self.run_watch(*[reply(502)] * 4), 2)
        self.assertEqual(json.loads(self.snapshot.read_text())["stale"], ["eucareers"])


if __name__ == "__main__":
    unittest.main()
