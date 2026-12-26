import threading
import time
import unittest
from unittest.mock import patch

from app import create_app
from extensions import db
from models import Job
from utils import listing_translation as lt
from utils import translation_warmup as warmup


class TranslationWarmupTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.app.config["LOCAL_TRANSLATION_ENABLED"] = True
        with self.app.app_context():
            for i in range(30):
                db.session.add(Job(title=f"帳務／審計主管 第{i}號", country="Taiwan", region="台北市", description="d"))
            for i in range(5):
                db.session.add(Job(title=f"Kế toán viên số {i}", country="Vietnam", region="Hà Nội", description="d"))
            db.session.commit()
        self.calls = []

    def fake_child(self, fields, target, *, timeout):
        self.calls.append((len(fields), target, timeout))
        return {field: f"[{target}] {field.text}" for field in fields}

    def test_largest_countries_first(self):
        with self.app.app_context():
            self.assertEqual(warmup.largest_countries(2), ["TW", "VN"])

    def test_small_short_batches_and_pauses(self):
        pauses = []
        self.app.config["TRANSLATION_WARMUP_LANGUAGES"] = ("vi",)
        with patch.object(lt, "memory_available", return_value=True), \
                patch.object(warmup, "memory_available", return_value=True), \
                patch.object(lt, "run_local_fields", side_effect=self.fake_child):
            self.assertTrue(warmup.warm_once(self.app, pause=7, sleep=pauses.append))
        self.assertTrue(self.calls)
        self.assertTrue(all(n <= lt.WARM_BATCH_FIELDS and timeout == lt.WARM_WORK_SECONDS
                            for n, _, timeout in self.calls))
        self.assertTrue(pauses and set(pauses) == {7})

    def test_stops_when_memory_is_short(self):
        with patch.object(warmup, "memory_available", return_value=False), \
                patch.object(lt, "run_local_fields", side_effect=self.fake_child):
            self.assertFalse(warmup.warm_once(self.app, pause=0, sleep=lambda s: None))
        self.assertEqual(self.calls, [])

    def test_gives_way_to_a_waiting_reader(self):
        queue = self.app.extensions.setdefault("local_translation_queue", lt.LocalTranslationQueue())
        self.app.config["TRANSLATION_WARMUP_LANGUAGES"] = ("vi",)
        with queue.turn(1):  # A reader holds the model turn.
            with patch.object(lt, "memory_available", return_value=True), \
                    patch.object(warmup, "memory_available", return_value=True), \
                    patch.object(lt, "run_local_fields", side_effect=self.fake_child):
                warmup.warm_once(self.app, pause=0, sleep=lambda s: None)
        self.assertEqual(self.calls, [])

    def test_reader_waits_at_most_one_warm_batch(self):
        queue = self.app.extensions.setdefault("local_translation_queue", lt.LocalTranslationQueue())
        started, waited = threading.Event(), []

        def slow_child(fields, target, *, timeout):
            started.set()
            time.sleep(0.3)  # Stands in for one warm batch, bounded by WARM_WORK_SECONDS.
            return {}

        def warm():
            with patch.object(lt, "memory_available", return_value=True), \
                    patch.object(warmup, "memory_available", return_value=True), \
                    patch.object(lt, "run_local_fields", side_effect=slow_child):
                self.app.config["TRANSLATION_WARMUP_LANGUAGES"] = ("vi",)
                warmup.warm_page(self.app, self.app.view_functions["job.get_jobs"], "TW", "vi",
                                 pause=0, sleep=lambda s: None)

        thread = threading.Thread(target=warm)
        thread.start()
        self.assertTrue(started.wait(5))
        t = time.monotonic()
        with queue.turn(lt.LOCAL_BROWSE_WAIT_SECONDS) as ready:
            waited.append(time.monotonic() - t)
            self.assertTrue(ready)
        thread.join(5)
        self.assertLess(waited[0], lt.WARM_WORK_SECONDS)
        self.assertLess(lt.WARM_WORK_SECONDS, lt.LOCAL_BROWSE_WAIT_SECONDS)


if __name__ == "__main__":
    unittest.main()
