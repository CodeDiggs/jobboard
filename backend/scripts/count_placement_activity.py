"""Count retained placements created in a time window on the board's SQLite database."""
import argparse
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path


def epoch_second(value):
    try:
        instant = datetime.fromisoformat(value)
        if instant.utcoffset() is None or instant.microsecond:
            raise ValueError
        return int(instant.timestamp())
    except (ValueError, OverflowError, OSError) as exc:
        raise argparse.ArgumentTypeError("Use an ISO timestamp with a UTC offset and whole seconds.") from exc


def count_retained(database: Path, since: int, until: int):
    if type(since) is not int or type(until) is not int or since >= until:
        raise ValueError("Use increasing integer Unix-second bounds.")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)) as db:
        db.execute("PRAGMA query_only=ON")
        count, invalid = db.execute("""
            SELECT count(*) FILTER (WHERE created_at >= ? AND created_at < ?),
                   count(*) FILTER (WHERE typeof(created_at) <> 'integer')
            FROM placement
        """, (since, until)).fetchone()
    if invalid:
        raise ValueError("The placement table contains creation times outside the integer timestamp format.")
    return count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True, help="Path to the existing SQLite database")
    parser.add_argument("--since", type=epoch_second, required=True, help="Inclusive start, e.g. 2026-12-14T05:00:00Z")
    parser.add_argument("--until", type=epoch_second, required=True, help="Exclusive end, e.g. 2026-12-15T00:12:00Z")
    args = parser.parse_args(argv)
    try:
        count = count_retained(args.database, args.since, args.until)
    except (OSError, sqlite3.Error):
        print("Count unavailable. Could not read the placement table.", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Count unavailable. {exc}", file=sys.stderr)
        return 2
    print(f"since_epoch={args.since} until_epoch={args.until} retained_placements={count}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
