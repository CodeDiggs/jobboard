"""Compare employer billing links in two closed, standalone SQLite backups.

Use only offline snapshots at the same cutoff. No application or provider calls.
A zero exit means no differences or review flags here, never settlement or approval.
"""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import sys


LINKS = """
    SELECT owner_id, livemode, reference, customer_id
    FROM {schema}.employer_billing_customer
"""

# A reservation can be durable before a customer is returned. Do not assume
# the payment failed or issue another customer request to fill the gap.
REVIEW = """
    SELECT count(*) FROM {schema}.employer_billing_customer AS b
    LEFT JOIN {schema}.user AS u ON u.id = b.owner_id
    WHERE u.role IS NOT 'employer'
       OR typeof(b.livemode) <> 'integer' OR b.livemode NOT IN (0, 1)
       OR typeof(b.reference) <> 'text' OR trim(b.reference) = ''
       OR typeof(b.customer_id) <> 'text' OR b.customer_id NOT GLOB 'cus_?*'
"""

# Older card-only purchases can legitimately lack a customer. Review those
# with Marketplace. A mapping in the other mode cannot resolve a missing link.
UNLINKED = """
    SELECT count(*) FROM {schema}.placement AS p
    WHERE p.status IN ('pending', 'active', 'closed', 'test_paid', 'reversed')
      AND (p.session_id GLOB 'cs_live_?*' OR p.session_id GLOB 'cs_test_?*')
      AND NOT EXISTS (
          SELECT 1 FROM {schema}.employer_billing_customer AS b
          WHERE b.owner_id = p.owner_id AND b.livemode = (p.session_id GLOB 'cs_live_?*')
            AND b.customer_id GLOB 'cus_?*'
      )
"""


def snapshot_uri(path):
    path = path.resolve(strict=True)
    if not path.is_file() or any(Path(str(path) + suffix).exists()
                                 for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("Use standalone snapshots made with the SQLite backup API.")
    return path.as_uri() + "?mode=ro&immutable=1"


def compare_customers(reference: Path, candidate: Path) -> dict[str, int]:
    """Return counts only. No customer, employer, session or account data is printed."""
    if reference.samefile(candidate):
        raise ValueError("Two independent files are required.")
    counts = {}
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA temp_store=MEMORY")
        for schema, path in (("reference", reference), ("candidate", candidate)):
            db.execute(f"ATTACH DATABASE ? AS {schema}", (snapshot_uri(path),))
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        for here, other in (("reference", "candidate"), ("candidate", "reference")):
            diff = LINKS.format(schema=here) + " EXCEPT " + LINKS.format(schema=other)
            counts[f"{here}_only_links"] = db.execute(f"SELECT count(*) FROM ({diff})").fetchone()[0]
            counts[f"{here}_links_for_review"] = db.execute(REVIEW.format(schema=here)).fetchone()[0]
            counts[f"{here}_orders_without_link"] = db.execute(UNLINKED.format(schema=here)).fetchone()[0]
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Exit 0 for no flags, 1 for reconciliation, 2 for unusable inputs. "
        "Run the order, content, grant and reversal checks separately."))
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        counts = compare_customers(args.reference, args.candidate)
    except (OSError, ValueError, RuntimeError, sqlite3.Error):
        print("Cannot compare. Supply two distinct closed backups with complete billing tables.",
              file=sys.stderr)
        return 2
    for key, count in counts.items():
        print(f"{key}={count}")
    return int(any(counts.values()))


if __name__ == "__main__":
    sys.exit(main())
