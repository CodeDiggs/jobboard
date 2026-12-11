"""Preserve existing records when initializing local SQLite storage."""
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def copy_legacy_agreements(catalog, receipts):
    # A rollback can record more choices in the old table. Merge missing IDs on
    # startup, before the refresh workers start. The catalog is attached read-only.
    with closing(sqlite3.connect(receipts, timeout=10, uri=True)) as connection, connection:
        connection.execute("ATTACH DATABASE ? AS legacy", (catalog.resolve().as_uri() + "?mode=ro",))
        exists = connection.execute(
            "SELECT 1 FROM legacy.sqlite_master WHERE type = 'table' AND name = 'visitor_agreement'"
        ).fetchone()
        if exists:
            connection.execute("""
                INSERT INTO main.visitor_agreement (id, edition, language, accepted_at)
                SELECT id, edition, language, accepted_at FROM legacy.visitor_agreement
                WHERE true ON CONFLICT (id) DO NOTHING
            """)


def private_database(instance):
    folder = Path(instance)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "jobboard-private.db"
    legacy = folder / "jobboard.db"
    if not target.exists() and legacy.is_file():
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as temp:
            temp.close()
            try:
                with closing(sqlite3.connect(legacy.resolve().as_uri() + "?mode=ro", uri=True)) as source:
                    with closing(sqlite3.connect(temp.name)) as backup:
                        source.backup(backup)
                try:
                    os.link(temp.name, target)
                except FileExistsError:
                    pass
            finally:
                os.unlink(temp.name)
    return "sqlite:///jobboard-private.db"
