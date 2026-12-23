"""Guard placement creation and confirmation windows in the Marketplace counter."""
import hashlib
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from scripts.count_placement_activity import confirmation_counts, count_retained, main


class PlacementActivityTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "board #1.sqlite"
        self.start = "2026-12-14T03:59:00Z"
        self.end = "2026-12-14T05:00:00Z"

    def seed(self, values):
        with closing(sqlite3.connect(self.database)) as db:
            db.execute("CREATE TABLE placement (created_at BIGINT NOT NULL)")
            db.executemany("INSERT INTO placement VALUES (?)", [(value,) for value in values])
            db.commit()

    def run_count(self, since=None, until=None, *, confirmations=False):
        stdout, stderr = StringIO(), StringIO()
        args = ["--database", str(self.database), "--since", since or self.start, "--until", until or self.end]
        if confirmations:
            args.append("--include-confirmations")
        with redirect_stdout(stdout), redirect_stderr(stderr):
            try:
                code = main(args)
            except SystemExit as exc:
                code = exc.code
        return code, stdout.getvalue(), stderr.getvalue()

    def seed_confirmations(self):
        with closing(sqlite3.connect(self.database)) as db:
            db.executescript("""
                CREATE TABLE placement (created_at BIGINT, starts_at BIGINT, status TEXT,
                                        session_id TEXT, payment_intent TEXT UNIQUE);
                CREATE TABLE placement_payment (payment_intent TEXT PRIMARY KEY, reversed BOOLEAN);
                INSERT INTO placement VALUES
                    (1797100000, 1797220739, 'active', 'cs_live_before', 'pi_before'),
                    (1797100000, 1797220740, 'closed', 'cs_live_start', 'pi_start'),
                    (1797100000, 1797220741, 'reversed', 'cs_live_back', 'pi_back'),
                    (1797100000, 1797220742, 'test_paid', 'cs_test_private', 'pi_private'),
                    (1797100000, 1797224399, 'reversed', 'cs_test_last', 'pi_last'),
                    (1797100000, 1797224400, 'active', 'cs_live_end', 'pi_end'),
                    (1797220740, NULL, 'draft', NULL, NULL),
                    (1797220740, NULL, 'pending', 'cs_live_wait', NULL);
                INSERT INTO placement_payment VALUES
                    ('pi_before', 0), ('pi_start', 0), ('pi_back', 1), ('pi_private', 0),
                    ('pi_last', 1), ('pi_end', 0), ('pi_dispute_before_confirmation', 1);
            """)

    def test_confirmations_use_their_own_window_and_only_print_aggregates(self):
        self.seed_confirmations()
        before = hashlib.sha256(self.database.read_bytes()).digest()
        original = "since_epoch=1797220740 until_epoch=1797224400 retained_placements=2"
        self.assertEqual(self.run_count(), (0, original + "\n", ""))
        expected = original + " live_unreversed=1 live_reversed=1 test_unreversed=1 test_reversed=1\n"
        self.assertEqual(self.run_count(confirmations=True), (0, expected, ""))
        self.assertEqual(self.run_count("2026-12-14T10:59:00+07:00", "2026-12-14T12:00:00+07:00",
                                        confirmations=True), (0, expected, ""))
        self.assertEqual(hashlib.sha256(self.database.read_bytes()).digest(), before)

    def test_concurrent_confirmation_is_visible_only_on_the_next_read(self):
        self.seed_confirmations()
        with closing(sqlite3.connect(self.database)) as writer:
            self.assertEqual(writer.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")

            def settle_between_queries(reader, since, until):
                writer.execute("INSERT INTO placement_payment VALUES ('pi_late', 0)")
                writer.execute("""UPDATE placement SET starts_at = 1797220743, payment_intent = 'pi_late',
                                  status = 'active' WHERE status = 'pending'""")
                writer.commit()
                return confirmation_counts(reader, since, until)

            with patch("scripts.count_placement_activity.confirmation_counts", settle_between_queries):
                self.assertIn(" live_unreversed=1 ", self.run_count(confirmations=True)[1])
            self.assertIn(" live_unreversed=2 ", self.run_count(confirmations=True)[1])

    def test_unverifiable_confirmation_data_never_prints_partial_counts(self):
        changes = (
            "UPDATE placement SET starts_at = 'invalid' WHERE status = 'closed'",
            "UPDATE placement SET starts_at = NULL WHERE status = 'closed'",
            "UPDATE placement SET session_id = 'csXliveXprivate' WHERE status = 'closed'",
            "UPDATE placement SET session_id = 'cs_live_private' WHERE status = 'test_paid'",
            "DELETE FROM placement_payment WHERE payment_intent = 'pi_start'",
            "UPDATE placement_payment SET reversed = 0 WHERE payment_intent = 'pi_back'",
            "INSERT INTO placement_payment VALUES ('pi_unmatched', 0)",
            "DROP TABLE placement_payment",
        )
        for i, change in enumerate(changes):
            with self.subTest(change=change):
                self.database = self.database.with_name(f"case-{i}.sqlite")
                self.seed_confirmations()
                with closing(sqlite3.connect(self.database)) as db:
                    db.execute(change)
                    db.commit()
                code, output, error = self.run_count(confirmations=True)
                self.assertEqual((code, output), (2, ""))
                self.assertIn("Count unavailable", error)
                self.assertNotRegex(error, r"pi_|cs_|private|sqlite")
                self.assertEqual(self.run_count()[0], 0)

    def test_counts_start_and_last_second_but_excludes_end(self):
        self.seed([1797220739, 1797220740, 1797224399, 1797224400])
        expected = "since_epoch=1797220740 until_epoch=1797224400 retained_placements=2\n"
        self.assertEqual(self.run_count(), (0, expected, ""))
        self.assertEqual(self.run_count("2026-12-14T10:59:00+07:00", "2026-12-14T12:00:00+07:00"), (0, expected, ""))
        self.assertIn("retained_placements=0", self.run_count("2026-12-13T00:00:00Z", "2026-12-14T03:58:59Z")[1])

    def test_invalid_storage_cannot_be_reported_as_zero(self):
        self.seed(["2026-12-14 04:20:00"])
        code, output, error = self.run_count()
        self.assertEqual((code, output), (2, ""))
        self.assertIn("integer timestamp", error)

    def test_missing_database_is_not_created(self):
        self.assertEqual(self.run_count()[:2], (2, ""))
        self.assertFalse(self.database.exists())

    def test_rejects_bounds_without_a_whole_second_and_offset(self):
        for since, until in [("2026-12-14T03:59:00", self.end), ("2026-12-14T03:59:00.5Z", self.end)]:
            with self.subTest(since=since, until=until):
                self.assertEqual(self.run_count(since, until)[:2], (2, ""))

    def test_cli_preserves_exact_seconds_and_rejects_fractional_bounds(self):
        self.seed_confirmations()
        before = hashlib.sha256(self.database.read_bytes()).digest()
        valid = ("2026-12-14T03:59:00Z", "2026-12-14T10:59:00+07:00",
                 "2026-12-14T03:59:00.000000000Z", "2026-12-13T22:59:00-05:00")
        invalid = ("2026-12-14T03:59:00.000001Z", "2026-12-14T03:59:00.000000001Z",
                   "2026-12-14T03:59:00,000000001Z", "2026-12-14T10:59:00+07:00:00.5",
                   "2026-12-14T03:59:00+00:00:00.000000001", "2026-12-13T22:59:00-05:00:00,5",
                   "2026-12-14T10:59:00+07:00:00.0")
        for confirmations in (False, True):
            for bound in (0, 1):
                args = ["2026-12-14T03:58:58Z", "2026-12-14T03:59:02Z"]
                args[bound] = valid[0]
                expected = self.run_count(*args, confirmations=confirmations)
                self.assertEqual(expected[0], 0)
                for value in valid[1:]:
                    with self.subTest(bound=bound, value=value, confirmations=confirmations):
                        args[bound] = value
                        self.assertEqual(self.run_count(*args, confirmations=confirmations), expected)
                for value in invalid:
                    with self.subTest(bound=bound, value=value, confirmations=confirmations):
                        args[bound] = value
                        code, output, error = self.run_count(*args, confirmations=confirmations)
                        self.assertEqual((code, output), (2, ""))
                        self.assertIn("whole seconds", error)
        self.assertEqual(hashlib.sha256(self.database.read_bytes()).digest(), before)

    def test_sql_boundary_rejects_date_text_and_empty_or_reversed_windows(self):
        self.seed([1797220740])
        with self.assertRaisesRegex(ValueError, "integer Unix-second bounds"):
            count_retained(self.database, self.start, self.end)
        for since, until in [(self.start, self.start), (self.end, self.start)]:
            with self.subTest(since=since, until=until):
                self.assertEqual(self.run_count(since, until)[:2], (2, ""))
