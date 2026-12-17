"""Compare Marketplace records, optionally including pending checkouts and paid ads, in offline SQLite snapshots."""
import argparse
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path


PAID_FILTER = "WHERE p.status IN ('active', 'closed', 'test_paid')"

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
    """ + PAID_FILTER,
    "reversed_payments": """
        SELECT payment_intent FROM {schema}.placement_payment WHERE reversed = 1
    """,
    "reversed_placements": """
        SELECT id, payment_intent, job_id FROM {schema}.placement WHERE status = 'reversed'
    """,
}

# Employer orders and public jobs store separate copies of some fields. Compare each
# with the same snapshot record, not with each other. A sponsor may have no job.
LISTING_RECORDS = {
    "paid_listing_content": """
        SELECT p.id, p.title, p.company, p.description, p.region, p.salary_text,
               j.id, j.title, j.description, j.country, j.region, j.apply_url,
               j.salary, j.currency, j.visa_type, origin.source, origin.active
        FROM {schema}.placement AS p
        LEFT JOIN {schema}.job AS j ON j.id = p.job_id
        LEFT JOIN {schema}.job_origin AS origin ON origin.job_id = j.id
    """ + PAID_FILTER,
    # Compare child rows separately so extra locations cannot multiply benefit counts.
    "paid_listing_places": """
        SELECT p.id, place.country, place.region
        FROM {schema}.placement AS p
        JOIN {schema}.job_place AS place ON place.job_id = p.job_id
    """ + PAID_FILTER,
    "paid_listing_support": """
        SELECT p.id, fact.kind
        FROM {schema}.placement AS p
        JOIN {schema}.job_support_fact AS fact ON fact.job_id = p.job_id
    """ + PAID_FILTER,
}

# The reservation locks the ad and terms before the first provider request.
PENDING_CHECKOUTS = """
    SELECT id, owner_id, attempt, session_id, created_at, plan, amount, days, country,
           title, company, description, region, salary_text, url, payment_intent, starts_at, ends_at, job_id
    FROM {schema}.placement WHERE status = 'pending'
"""

# Matching snapshots can share the same gap between reservation and saving the
# session. Flag these for reconciliation without inferring a charge or failure.
PENDING_REVIEW = """
    SELECT count(*) FROM {schema}.placement WHERE status = 'pending'
      AND (typeof(session_id) <> 'text'
           OR (session_id NOT GLOB 'cs_live_?*' AND session_id NOT GLOB 'cs_test_?*')
           OR typeof(attempt) <> 'integer' OR attempt < 1
           OR payment_intent IS NOT NULL OR starts_at IS NOT NULL OR ends_at IS NOT NULL OR job_id IS NOT NULL)
"""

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


def compare_restore(reference: Path, candidate: Path, *, include_listing_content=False,
                    include_pending_checkouts=False) -> dict[str, int]:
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
        records = RECORDS.copy()
        if include_listing_content:
            records.update(LISTING_RECORDS)
        if include_pending_checkouts:
            records["pending_checkouts"] = PENDING_CHECKOUTS
        for name, query in records.items():
            for left, right in (("candidate", "reference"), ("reference", "candidate")):
                difference = query.format(schema=left) + " EXCEPT " + query.format(schema=right)
                counts[f"{left}_only_{name}"] = db.execute(
                    f"SELECT count(*) FROM ({difference})").fetchone()[0]
        for schema in ("candidate", "reference"):
            counts[f"{schema}_inconsistent_reversals"] = db.execute(
                INCONSISTENT_REVERSALS.format(schema=schema), {"now": now}).fetchone()[0]
            if include_pending_checkouts:
                counts[f"{schema}_pending_review"] = db.execute(PENDING_REVIEW.format(schema=schema)).fetchone()[0]
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Exit 0 for matching records with no flags, 1 for differences or review flags, or 2 for unusable inputs."))
    parser.add_argument("--reference", type=Path, required=True,
                        help="Trusted, consistent snapshot covering changes through the recovery cutoff")
    parser.add_argument("--candidate", type=Path, required=True, help="Separate, offline restored snapshot")
    parser.add_argument("--include-listing-content", action="store_true",
                        help="Also compare stored paid listings and banners. Verify rendered views separately.")
    parser.add_argument("--include-pending-checkouts", action="store_true",
                        help="Also compare locked orders and flag missing sessions or inconsistent pending state.")
    args = parser.parse_args(argv)
    try:
        counts = compare_restore(args.reference, args.candidate, include_listing_content=args.include_listing_content,
                                 include_pending_checkouts=args.include_pending_checkouts)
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
