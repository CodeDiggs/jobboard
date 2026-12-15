"""Guard the Unix-second bounds used in the Marketplace retained-order count."""
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from scripts.count_placement_activity import count_retained, main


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

    def run_count(self, since=None, until=None):
        stdout, stderr = StringIO(), StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(["--database", str(self.database), "--since", since or self.start, "--until", until or self.end])
        return code, stdout.getvalue(), stderr.getvalue()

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
            with self.subTest(since=since, until=until), self.assertRaises(SystemExit) as error:
                self.run_count(since, until)
            self.assertEqual(error.exception.code, 2)

    def test_sql_boundary_rejects_date_text_and_empty_or_reversed_windows(self):
        self.seed([1797220740])
        with self.assertRaisesRegex(ValueError, "integer Unix-second bounds"):
            count_retained(self.database, self.start, self.end)
        for since, until in [(self.start, self.start), (self.end, self.start)]:
            with self.subTest(since=since, until=until):
                self.assertEqual(self.run_count(since, until)[:2], (2, ""))
