import os
import tempfile
import threading
import time
import unittest
from unittest.mock import MagicMock, Mock, patch

from flask import Flask

from app import create_app

from utils import listing_translation, memory_turns
from utils.memory_turns import MemoryTurns
from utils.translation_text import ListingField


class MemoryTurnsTests(unittest.TestCase):
    def test_no_child_starts_during_or_while_waiting_for_a_large_import(self):
        turns = MemoryTurns()
        with turns.large_import("platsbanken"):
            with turns.translation_child() as allowed:
                self.assertFalse(allowed)
        with turns.translation_child() as allowed:
            self.assertTrue(allowed)
            with turns.translation_child() as second:
                self.assertFalse(second)  # one child at a time

    def test_import_waits_for_the_running_child_and_blocks_new_ones(self):
        turns = MemoryTurns()
        events = []
        child_started, child_may_finish = threading.Event(), threading.Event()

        def child():
            with turns.translation_child() as allowed:
                self.assertTrue(allowed)
                child_started.set()
                child_may_finish.wait(5)
                events.append("child done")

        def importer():
            with turns.large_import("usajobs"):
                events.append("import running")

        threads = [threading.Thread(target=child)]
        threads[0].start()
        child_started.wait(5)
        threads.append(threading.Thread(target=importer))
        threads[1].start()
        time.sleep(0.1)
        # The waiting import already keeps a new reader's child from starting.
        with turns.translation_child() as allowed:
            self.assertFalse(allowed)
        self.assertEqual(events, [])
        child_may_finish.set()
        for thread in threads:
            thread.join(5)
            self.assertFalse(thread.is_alive())
        self.assertEqual(events, ["child done", "import running"])
        self.assertEqual((turns.importing, turns.waiting, turns.child), (0, 0, False))

    def test_imports_do_not_wait_for_each_other_and_errors_release_the_turn(self):
        turns = MemoryTurns()
        with turns.large_import("a"):
            with turns.large_import("b"):
                self.assertEqual(turns.importing, 2)
        with self.assertRaises(RuntimeError):
            with turns.large_import("c"):
                raise RuntimeError
        with self.assertRaises(RuntimeError):
            with turns.translation_child():
                raise RuntimeError
        self.assertEqual((turns.importing, turns.waiting, turns.child), (0, 0, False))

    def test_each_large_import_logs_its_wait_hold_and_skipped_batches(self):
        turns = MemoryTurns()
        logger = Mock()
        started = threading.Event()

        def child():
            with turns.translation_child():
                started.set()
                time.sleep(1.1)

        thread = threading.Thread(target=child)
        thread.start()
        started.wait(5)
        with turns.large_import("platsbanken", logger):
            for _ in range(3):
                with turns.translation_child() as allowed:
                    self.assertFalse(allowed)
        thread.join(5)
        self.assertEqual(logger.warning.call_count, 1)
        message, name, waited, held, skipped = logger.warning.call_args.args
        self.assertTrue(message.startswith("Memory turn: import"))
        self.assertEqual((name, skipped), ("platsbanken", 3))
        self.assertGreaterEqual(waited, 1)
        # A child refused only because another child runs is not counted against imports.
        with turns.translation_child():
            with turns.translation_child() as allowed:
                self.assertFalse(allowed)
        self.assertEqual(turns.skipped, 3)


class TranslationSkipsDuringImportTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=True)
        context = app.app_context()
        context.push()
        self.addCleanup(context.pop)
        turns = patch.object(memory_turns, "TURNS", MemoryTurns())
        self.turns = turns.start()
        self.addCleanup(turns.stop)

    def test_reader_sees_the_original_while_a_large_import_runs(self):
        fields = [ListingField("title", "Undersköterska till hemtjänst", "sv")]
        with patch.object(listing_translation, "run_local_fields", return_value={fields[0]: "Điều dưỡng"}) as child, \
                patch.object(listing_translation, "memory_available", return_value=True):
            with self.turns.large_import("platsbanken"):
                self.assertEqual(listing_translation.local_translations(fields, "vi"), {})
            child.assert_not_called()
            # Once the import is done, the next reader gets a child as before.
            self.assertEqual(listing_translation.local_translations(fields, "vi"), {fields[0]: "Điều dưỡng"})
            child.assert_called_once()
        self.assertFalse(self.turns.child)


class LargeImportCoverageTests(unittest.TestCase):
    def test_large_and_first_imports_take_the_import_turn_and_small_ones_do_not(self):
        from utils import hosted_refresh
        app = MagicMock()
        seen = {}

        def refresh(source):
            seen[source] = memory_turns.TURNS.importing

        with patch.object(memory_turns, "TURNS", MemoryTurns()), \
                patch.object(hosted_refresh, "TURNS", memory_turns.TURNS), \
                patch.object(hosted_refresh, "refresh_source", side_effect=refresh), \
                patch.object(hosted_refresh, "scheduled_sources", return_value=["usajobs", "eeasjo"]), \
                patch.object(hosted_refresh, "large_import", side_effect=lambda source, first: source == "usajobs"), \
                patch.object(hosted_refresh, "refresh_worker_running", return_value=True), \
                patch.object(hosted_refresh, "db") as db:
            db.engine.url.database = os.path.join(tempfile.mkdtemp(), "jobs.sqlite3")
            db.session.execute.return_value = []
            hosted_refresh.refresh_due(app, group="bulk")
        self.assertEqual(seen, {"usajobs": 1, "eeasjo": 0})

    def test_large_import_is_judged_by_current_listing_count(self):
        from extensions import db
        from models import Job, JobOrigin
        from utils import hosted_refresh
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        with app.app_context(), patch.object(hosted_refresh, "LARGE_IMPORT_ROWS", 3):
            db.create_all()
            for number in range(3):
                job = Job(title=f"Job {number}", country="Sweden", region="")
                job.origin = JobOrigin(source="platsbanken", external_id=str(number))
                db.session.add(job)
            db.session.add(Job(title="Embassy job", country="Jordan", region="", origin=JobOrigin(source="eeasjo", external_id="1")))
            db.session.commit()
            self.assertTrue(hosted_refresh.large_import("platsbanken"))
            self.assertFalse(hosted_refresh.large_import("eeasjo"))
            self.assertFalse(hosted_refresh.large_import("usajobs"))
            self.assertTrue(hosted_refresh.large_import("usajobs", first=True))

    def test_headcount_full_pull_takes_the_import_turn_and_incremental_does_not(self):
        from utils import headcount
        turns = MemoryTurns()
        calls = []
        state = Mock(next_poll=0, next_full=0, watermark=None)
        with patch.object(headcount, "TURNS", turns), \
                patch.object(headcount, "_apply", side_effect=lambda *a: calls.append((a[3], turns.importing))), \
                patch.object(headcount, "db") as db, patch.object(headcount, "current_app", Mock()):
            db.session.get.return_value = state
            headcount.refresh(Mock(), 1_800_000_000)
            state.watermark, state.next_full = "2026-12-21T00:00:00Z", 1_900_000_000
            headcount.refresh(Mock(), 1_800_000_000)
        self.assertEqual(calls, [(True, 1), (False, 0)])


if __name__ == "__main__":
    unittest.main()
