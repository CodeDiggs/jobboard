"""Nightly consistent copies of the production databases, kept on the same private disk.

A disk snapshot restores a live SQLite database cleanly only if every file is captured at the
same instant. Copying the database and its write-ahead log one after another corrupted the copy in
4 of 5 local trials (IJB-SRE-0215). SQLite's online backup API gives a consistent copy while the
site keeps writing, so this module uses it.

Each run writes a complete set under a temporary name, checks it, and only then replaces the oldest
set. Two sets are kept. A run is skipped with a warning when a new set would not leave comfortable
free space. One WARNING line per run records sizes, duration and free space (production drops INFO).

What a set holds, and what a restore needs:
* the catalog database: listings, accounts, résumés (encrypted), applications and payments;
* the visitor agreements database;
* the visa monitor's state file, so baselines and pending reviews survive.
Publisher caches (Le Forem, Werken voor Nederland, teaching vacancies, translation progress) are
left out: the next refresh rebuilds them from the publishers.

The folder sits beside the databases on the private disk. No route serves files from that disk.
"""
import os
import shutil
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

KEEP = 2
INTERVAL = 24 * 3600
START_DELAY = 15 * 60  # Let a fresh process finish starting before the first check.
FOLDER = "backups"
# Free space must stay above this after the new set is written, as well as before it is promoted.
MIN_FREE_BYTES = 512 * 1024**2
MIN_FREE_SHARE = 0.15


def sources(catalog):
    catalog = Path(catalog)
    files = [("catalog.sqlite3", catalog, True), ("agreements.sqlite3", Path(str(catalog) + ".agreements.sqlite3"), True),
             ("visa-monitor-v1.json", catalog.parent / "visa-monitor-v1.json", False)]
    return [(name, path, is_db) for name, path, is_db in files if path.exists()]


def database_bytes(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        pages, size = (connection.execute(f"PRAGMA {name}").fetchone()[0] for name in ("page_count", "page_size"))
    return pages * size


def sets(folder):
    return sorted((p for p in folder.glob("set-*") if p.is_dir()), key=lambda p: p.name)


def run_backup(catalog, *, now=None, disk_usage=shutil.disk_usage):
    """Write one backup set. Returns a short report dictionary; raises nothing for a skip."""
    catalog = Path(catalog)
    folder = catalog.parent / FOLDER
    folder.mkdir(mode=0o700, exist_ok=True)
    for leftover in folder.glob(".partial-*"):
        shutil.rmtree(leftover, ignore_errors=True)
    files = sources(catalog)
    needed = sum(database_bytes(path) if is_db else path.stat().st_size for _, path, is_db in files)
    usage = disk_usage(folder)
    reserve = max(MIN_FREE_BYTES, int(usage.total * MIN_FREE_SHARE))
    report = {"needed": needed, "free_before": usage.free, "total": usage.total, "sets": len(sets(folder))}
    if usage.free - needed < reserve:
        report["skipped"] = "a new set would leave less than {:.0f} MiB free".format(reserve / 2**20)
        return report
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    partial = folder / f".partial-{stamp}"
    partial.mkdir(mode=0o700)
    started = time.monotonic()
    try:
        for name, path, is_db in files:
            target = partial / name
            if is_db:
                with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=30)) as source, \
                        closing(sqlite3.connect(target)) as copy:
                    # One step: a single read transaction gives a consistent copy. In WAL mode it does
                    # not block the site's writers.
                    source.backup(copy)
                    result = copy.execute("PRAGMA integrity_check").fetchall()
                    if result != [("ok",)]:
                        raise sqlite3.DatabaseError(f"{name} failed its integrity check")
                    copy.execute("PRAGMA journal_mode=DELETE")
            else:
                shutil.copyfile(path, target)
            os.chmod(target, 0o600)
        final = folder / f"set-{stamp}"
        partial.rename(final)
    except BaseException:
        shutil.rmtree(partial, ignore_errors=True)
        raise
    for old in sets(folder)[:-KEEP]:
        shutil.rmtree(old, ignore_errors=True)
    report.update(written=sum(p.stat().st_size for p in final.iterdir()), seconds=time.monotonic() - started,
                  free_after=disk_usage(folder).free, sets=len(sets(folder)), name=final.name)
    return report


def describe(report):
    mib = lambda value: value / 2**20
    if "skipped" in report:
        return ("Database backup skipped: {}. Needed {:.0f} MiB, free {:.0f} of {:.0f} MiB, {} set(s) kept"
                .format(report["skipped"], mib(report["needed"]), mib(report["free_before"]), mib(report["total"]),
                        report["sets"]))
    return ("Database backup {}: {:.0f} MiB in {:.1f} s, free {:.0f} -> {:.0f} of {:.0f} MiB, {} set(s) kept"
            .format(report["name"], mib(report["written"]), report["seconds"], mib(report["free_before"]),
                    mib(report["free_after"]), mib(report["total"]), report["sets"]))


def due(catalog, now=None):
    folder = Path(catalog).parent / FOLDER
    newest = sets(folder)[-1:] if folder.is_dir() else []
    if not newest:
        return True
    taken = datetime.strptime(newest[0].name[4:], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    return ((now or datetime.now(timezone.utc)) - taken).total_seconds() >= INTERVAL


def run_loop(app, sleep=time.sleep):
    from extensions import db
    with app.app_context():
        catalog = db.engine.url.database
    if not catalog or catalog == ":memory:":
        return
    sleep(START_DELAY)
    while True:
        try:
            if due(catalog):
                app.logger.warning(describe(run_backup(catalog)))
        except Exception as error:  # Never let a backup failure touch the web process.
            app.logger.warning("Database backup failed: %s", type(error).__name__)
        sleep(3600)
