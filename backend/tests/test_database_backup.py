import json
import shutil
import sqlite3
import tempfile
import threading
import unittest
from collections import namedtuple
from datetime import datetime, timedelta, timezone
from pathlib import Path

from utils import database_backup as backup

Usage = namedtuple("Usage", "total used free")
GIB = 1024**3


def database(path, rows=200):
    with sqlite3.connect(path) as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("create table payment(id integer primary key, ref text)")
        connection.executemany("insert into payment(ref) values(?)", [(f"p{i}",) for i in range(rows)])


class DatabaseBackupTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.catalog = self.folder / "jobs.sqlite3"
        database(self.catalog)
        database(str(self.catalog) + ".agreements.sqlite3", rows=5)
        (self.folder / "visa-monitor-v1.json").write_text(json.dumps({"sources": {}}))
        (self.folder / "jobs.leforem.sqlite3").write_bytes(b"publisher cache")
        self.roomy = lambda path: Usage(5 * GIB, GIB, 4 * GIB)

    def at(self, hours):
        return datetime(2026, 12, 24, 3, tzinfo=timezone.utc) + timedelta(hours=hours)

    def test_a_set_holds_what_a_restore_needs_and_opens_intact(self):
        report = backup.run_backup(self.catalog, now=self.at(0), disk_usage=self.roomy)
        written = self.folder / "backups" / report["name"]
        self.assertEqual(sorted(p.name for p in written.iterdir()),
                         ["agreements.sqlite3", "catalog.sqlite3", "visa-monitor-v1.json"])
        with sqlite3.connect(written / "catalog.sqlite3") as copy:
            self.assertEqual(copy.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            self.assertEqual(copy.execute("select count(*) from payment").fetchone(), (200,))
            # A restored copy needs no -wal file beside it.
            self.assertEqual(copy.execute("PRAGMA journal_mode").fetchone(), ("delete",))
        self.assertEqual(oct((self.folder / "backups").stat().st_mode & 0o777), "0o700")
        self.assertEqual(oct((written / "catalog.sqlite3").stat().st_mode & 0o777), "0o600")
        self.assertIn("Database backup set-", backup.describe(report))

    def test_two_sets_are_kept_and_the_oldest_goes_only_after_a_new_one_is_complete(self):
        for hours in (0, 24, 48):
            backup.run_backup(self.catalog, now=self.at(hours), disk_usage=self.roomy)
        names = [p.name for p in backup.sets(self.folder / "backups")]
        self.assertEqual(names, ["set-20261225T030000Z", "set-20261226T030000Z"])

    def test_low_free_space_skips_with_a_report_and_keeps_existing_sets(self):
        backup.run_backup(self.catalog, now=self.at(0), disk_usage=self.roomy)
        tight = lambda path: Usage(5 * GIB, int(4.3 * GIB), int(0.7 * GIB))  # 15% of 5 GiB is 768 MiB
        report = backup.run_backup(self.catalog, now=self.at(24), disk_usage=tight)
        self.assertIn("skipped", report)
        self.assertIn("Database backup skipped", backup.describe(report))
        self.assertEqual(len(backup.sets(self.folder / "backups")), 1)

    def test_old_sets_are_removed_even_when_no_new_set_fits(self):
        # A deleted résumé must leave every copy within MAX_AGE, whatever the free space.
        backup.run_backup(self.catalog, now=self.at(0), disk_usage=self.roomy)
        tight = lambda path: Usage(5 * GIB, int(4.3 * GIB), int(0.7 * GIB))
        report = backup.run_backup(self.catalog, now=self.at(71), disk_usage=tight)
        self.assertEqual((report["expired"], report["sets"]), (0, 1))
        report = backup.run_backup(self.catalog, now=self.at(72), disk_usage=tight)
        self.assertEqual((report["expired"], report["sets"]), (1, 0))
        self.assertIn("removed 1 set(s) older than 3 days", backup.describe(report))
        self.assertEqual(backup.sets(self.folder / "backups"), [])

    def test_a_failed_copy_leaves_no_partial_set_and_keeps_the_old_ones(self):
        backup.run_backup(self.catalog, now=self.at(0), disk_usage=self.roomy)
        (self.folder / "visa-monitor-v1.json").unlink()
        (self.folder / "visa-monitor-v1.json").mkdir()  # copyfile now fails
        with self.assertRaises(OSError):
            backup.run_backup(self.catalog, now=self.at(24), disk_usage=self.roomy)
        self.assertEqual([p.name for p in (self.folder / "backups").iterdir()], ["set-20261224T030000Z"])

    def test_copy_is_consistent_while_the_site_keeps_writing(self):
        stop = threading.Event()

        def writer():
            with sqlite3.connect(self.catalog, timeout=30, isolation_level=None) as connection:
                while not stop.is_set():
                    connection.execute("begin immediate")
                    connection.executemany("insert into payment(ref) values(?)", [("w",)] * 200)
                    connection.execute("commit")

        thread = threading.Thread(target=writer)
        thread.start()
        try:
            for hours in (0, 24, 48):
                report = backup.run_backup(self.catalog, now=self.at(hours), disk_usage=self.roomy)
                with sqlite3.connect(self.folder / "backups" / report["name"] / "catalog.sqlite3") as copy:
                    self.assertEqual(copy.execute("PRAGMA integrity_check").fetchone(), ("ok",))
                    count = copy.execute("select count(*) from payment").fetchone()[0]
                    self.assertEqual((count - 200) % 200, 0)  # whole transactions only
        finally:
            stop.set()
            thread.join(10)

    def test_due_once_a_day(self):
        self.assertTrue(backup.due(self.catalog, now=self.at(0)))
        backup.run_backup(self.catalog, now=self.at(0), disk_usage=self.roomy)
        self.assertFalse(backup.due(self.catalog, now=self.at(23)))
        self.assertTrue(backup.due(self.catalog, now=self.at(24)))


class BackupsAreNeverServedTests(unittest.TestCase):
    def test_no_public_path_returns_a_backup_or_database_file(self):
        import os
        from unittest.mock import patch
        from cryptography.fernet import Fernet
        from agreed_client import agreed_client
        from extensions import db
        from render_app import create_web_app
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        frontend = folder / "dist"
        (frontend / "assets").mkdir(parents=True)
        (frontend / "index.html").write_text('<html lang="en" data-auto-language=""><main>Job Board</main></html>')
        self.enterContext(patch("render_app.FRONTEND", frontend))
        self.enterContext(patch.dict(os.environ, {
            "DATABASE_URL": "sqlite:///" + str(folder / "data" / "jobboard.db"), "JOBBOARD_ENV": "production",
            "JWT_SECRET_KEY": Fernet.generate_key().decode(), "RESUME_ENCRYPTION_KEY": Fernet.generate_key().decode()}))
        (folder / "data").mkdir()
        app = create_web_app()
        with app.app_context():
            db.create_all()
            catalog = db.engine.url.database
        report = backup.run_backup(catalog, disk_usage=lambda path: Usage(5 * GIB, GIB, 4 * GIB))
        client = agreed_client(app)
        name = report["name"]
        for path in (f"/backups/{name}/catalog.sqlite3", f"/data/backups/{name}/catalog.sqlite3",
                     f"/assets/../../data/backups/{name}/catalog.sqlite3", f"/assets/%2e%2e/%2e%2e/data/jobboard.db",
                     f"/theme/../../data/jobboard.db", "/jobboard.db", f"/{name}/agreements.sqlite3"):
            with self.subTest(path=path), client.get(path) as response:
                self.assertFalse(response.get_data().startswith(b"SQLite format 3"))
                self.assertNotEqual(response.mimetype, "application/octet-stream")


if __name__ == "__main__":
    unittest.main()
