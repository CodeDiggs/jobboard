"""Count retained placement creations and optionally board confirmations in a SQLite time window."""
import argparse
import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path


def epoch_second(value):
    try:
        # fromisoformat can truncate fractions past six places or discard them on a zero offset.
        # Check the original digits first. Only the clock may have an all-zero fractional part.
        zone = re.search(r"(?:Z|[+-][0-9]{2}(?::?[0-5][0-9])?)\Z", value)
        if not zone or re.search(r"[.,]0*[1-9]", value):
            raise ValueError
        instant = datetime.fromisoformat(value)
        if instant.utcoffset() is None or instant.microsecond:
            raise ValueError
        return int(instant.timestamp())
    except (ValueError, OverflowError, OSError) as exc:
        raise argparse.ArgumentTypeError("Use an ISO timestamp with a UTC offset and whole seconds.") from exc


def confirmation_counts(db, since, until):
    # A reversal can precede fulfillment. An unmatched unreversed payment has no
    # placement start time, so it cannot safely be assigned to any interval.
    if db.execute("""
        SELECT 1 FROM placement_payment AS m
        LEFT JOIN placement AS p ON p.payment_intent = m.payment_intent
        WHERE p.payment_intent IS NULL AND m.reversed IS NOT 1 LIMIT 1
    """).fetchone():
        raise ValueError("A payment has no matching placement.")

    # Only the board confirmation has a stored time. Reversal state is current
    # at the snapshot, even when the reversal happened after the requested window.
    rows = db.execute("""
        SELECT CASE WHEN p.session_id GLOB 'cs_live_?*' THEN 'live'
                    WHEN p.session_id GLOB 'cs_test_?*' THEN 'test' END AS mode,
               m.reversed,
               count(*) FILTER (WHERE p.starts_at >= ? AND p.starts_at < ?),
               count(*) FILTER (WHERE typeof(p.starts_at) <> 'integer' OR p.starts_at < p.created_at
                   OR p.payment_intent = '' OR p.status IS NULL
                   OR p.status NOT IN ('active', 'closed', 'test_paid', 'reversed')
                   OR (p.status = 'reversed') IS NOT m.reversed
                   OR (p.status = 'test_paid' AND p.session_id NOT GLOB 'cs_test_?*'))
        FROM placement AS p
        LEFT JOIN placement_payment AS m ON m.payment_intent = p.payment_intent
        WHERE p.starts_at IS NOT NULL OR p.payment_intent IS NOT NULL
           OR p.status IN ('active', 'closed', 'test_paid', 'reversed')
        GROUP BY mode, m.reversed
    """, (since, until))
    counts = dict(live_unreversed=0, live_reversed=0, test_unreversed=0, test_reversed=0)
    for mode, reversed_flag, total, invalid in rows:
        if invalid or mode is None or reversed_flag not in (0, 1):
            raise ValueError("Check placement confirmation times, session modes and payment records.")
        counts[f"{mode}_{'reversed' if reversed_flag else 'unreversed'}"] = total
    return counts


def count_activity(database: Path, since: int, until: int, *, include_confirmations=False):
    if type(since) is not int or type(until) is not int or since >= until:
        raise ValueError("Use increasing integer Unix-second bounds.")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        count, invalid = db.execute("""
            SELECT count(*) FILTER (WHERE created_at >= ? AND created_at < ?),
                   count(*) FILTER (WHERE typeof(created_at) <> 'integer')
            FROM placement
        """, (since, until)).fetchone()
        if invalid:
            raise ValueError("The placement table contains creation times outside the integer timestamp format.")
        counts = {"retained_placements": count}
        if include_confirmations:
            counts.update(confirmation_counts(db, since, until))
        return counts


def count_retained(database: Path, since: int, until: int):
    return count_activity(database, since, until)["retained_placements"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True, help="Path to the existing SQLite database")
    parser.add_argument("--since", type=epoch_second, required=True, help="Inclusive start, e.g. 2026-12-14T05:00:00Z")
    parser.add_argument("--until", type=epoch_second, required=True, help="Exclusive end, e.g. 2026-12-15T00:12:00Z")
    parser.add_argument("--include-confirmations", action="store_true",
                        help="Also count board confirmations by session mode and current reversal state")
    args = parser.parse_args(argv)
    try:
        counts = count_activity(args.database, args.since, args.until, include_confirmations=args.include_confirmations)
    except (OSError, sqlite3.Error):
        print("Count unavailable. Could not read the required placement data.", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Count unavailable. {exc}", file=sys.stderr)
        return 2
    print(f"since_epoch={args.since} until_epoch={args.until}", *(f"{name}={n}" for name, n in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
