"""Compare application grants, purchases and reversals in two offline SQLite snapshots."""
import argparse
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path


RECORDS = {
    "application_grants": """
        SELECT a.id, a.applicant_id, a.placement_id, p.owner_id
        FROM {schema}.job_application AS a
        LEFT JOIN {schema}.placement AS p ON p.id = a.placement_id
    """,
    # Check the marker separately. A restored order can survive without its payment record.
    "unreversed_payments": """
        SELECT payment_intent FROM {schema}.placement_payment WHERE reversed = 0
    """,
    # A sponsor or private test purchase need not have a job. For direct listings distinguish
    # a retained job_id from an actual job and deadline. Expired orders stay 'active' in storage.
    "paid_placements": """
        SELECT p.id, p.owner_id, p.session_id, p.payment_intent, p.plan, p.amount, p.days,
               p.status, p.starts_at, p.ends_at, p.country, p.url, p.job_id, j.id, deadline.expires_at
        FROM {schema}.placement AS p
        LEFT JOIN {schema}.job AS j ON j.id = p.job_id
        LEFT JOIN {schema}.job_deadline AS deadline ON deadline.job_id = p.job_id
        WHERE p.status IN ('active', 'closed', 'test_paid')
    """,
    "reversed_payments": """
        SELECT payment_intent FROM {schema}.placement_payment WHERE reversed = 1
    """,
    "reversed_placements": """
        SELECT id, payment_intent, job_id FROM {schema}.placement WHERE status = 'reversed'
    """,
}

# A refund or dispute can arrive before fulfillment and have no linked placement yet.
# Once linked, the payment marker, placement status and public job deadline must agree.
INCONSISTENT_REVERSALS = """
    SELECT count(*) FROM {schema}.placement AS p
    LEFT JOIN {schema}.placement_payment AS payment ON payment.payment_intent = p.payment_intent
    LEFT JOIN {schema}.job_deadline AS deadline ON deadline.job_id = p.job_id
    WHERE (p.status = 'reversed' OR payment.reversed = 1)
      AND (p.status IS NOT 'reversed' OR payment.reversed IS NOT 1
           OR p.ends_at IS NULL OR p.ends_at > :now
           OR (p.job_id IS NOT NULL AND (deadline.expires_at IS NULL OR deadline.expires_at > :now)))
"""


def compare_restore(reference: Path, candidate: Path) -> dict[str, int]:
    """Return aggregate differences against an independently verified reference."""
    if reference.samefile(candidate):
        raise ValueError("The reference and candidate must be separate files.")

    counts = {}
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        for schema, path in (("reference", reference), ("candidate", candidate)):
            db.execute(f"ATTACH DATABASE ? AS {schema}", (path.resolve().as_uri() + "?mode=ro",))
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        now = int(time.time())
        for name, query in RECORDS.items():
            for left, right in (("candidate", "reference"), ("reference", "candidate")):
                difference = query.format(schema=left) + " EXCEPT " + query.format(schema=right)
                counts[f"{left}_only_{name}"] = db.execute(
                    f"SELECT count(*) FROM ({difference})").fetchone()[0]
        for schema in ("candidate", "reference"):
            counts[f"{schema}_inconsistent_reversals"] = db.execute(
                INCONSISTENT_REVERSALS.format(schema=schema), {"now": now}).fetchone()[0]
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Exit 0 for matching grants, purchases and reversals, 1 for differences, or 2 for unusable inputs."))
    parser.add_argument("--reference", type=Path, required=True,
                        help="Trusted, consistent snapshot covering changes through the recovery cutoff")
    parser.add_argument("--candidate", type=Path, required=True, help="Separate, offline restored snapshot")
    args = parser.parse_args(argv)
    try:
        counts = compare_restore(args.reference, args.candidate)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error):
        print("Could not read the Marketplace tables from both snapshots.", file=sys.stderr)
        return 2
    for name, count in counts.items():
        print(f"{name}={count}")
    return int(any(counts.values()))


if __name__ == "__main__":
    sys.exit(main())
