"""Supported publisher disclosures and country-level geography for browsing."""
import json
from pathlib import Path

from flask import abort

from extensions import db
from models import Job, JobSupportFact

GEOGRAPHY = json.loads((Path(__file__).resolve().parents[1] / "data/browse_geography.json").read_text())
VISA = {"sponsored", "employee-card", "blue-card"}
HOUSING = {"offered"}
# Who may apply, only where the publisher states a limit. Not a filter: listings with a stated limit come
# after the rest. A missing fact never means a job is open to everyone, and no label says so.
RESTRICTED = ("us-citizens", "us-federal-groups", "eu-citizens", "dutch-nationals")


def restricted_last(job_id=None):
    restricted = db.select(JobSupportFact.job_id).where(JobSupportFact.kind.in_(RESTRICTED))
    return db.case(((Job.id if job_id is None else job_id).in_(restricted), 1), else_=0)


def requested_facts(args):
    visa, housing = args.get("visa", ""), args.get("housing", "")
    if (visa and visa not in VISA) or (housing and housing not in HOUSING):
        abort(400, description="Unknown visa or housing filter.")
    return tuple(fact for fact in (visa, "housing-offered" if housing else "") if fact)


def matching_facts(query, facts):
    for kind in facts:
        ids = db.select(JobSupportFact.job_id).where(JobSupportFact.kind == kind)
        query = query.where(Job.id.in_(ids))
    return query


def country_geography(code):
    return {dimension: [area for area, codes in groups.items() if code in codes]
            for dimension, groups in GEOGRAPHY.items()}
