"""Carry an existing default SQLite database into private, git-ignored storage once."""
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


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
