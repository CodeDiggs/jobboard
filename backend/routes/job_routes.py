from flask import Blueprint, abort, jsonify, request
from sqlalchemy.orm import contains_eager

from extensions import db
from models import Job, JobOrigin
from utils.locations import COUNTRY_REGIONS, JAPAN_GROUPS, region_terms

job_bp = Blueprint("job", __name__)


def visible_jobs():
    # The original checkout shipped a demonstration row. Preserve it on disk.
    demo = db.and_(
        Job.title == "Software Engineer", Job.country == "Japan", Job.region == "Tokyo",
        Job.apply_url.is_not_distinct_from("https://example.com/apply"), JobOrigin.job_id.is_(None),
    )
    return db.select(Job).outerjoin(Job.origin).options(contains_eager(Job.origin)).where(
        db.or_(JobOrigin.job_id.is_(None), JobOrigin.active.is_(True)), db.not_(demo),
    )


def listing_response(source=None):
    query = visible_jobs()
    country = request.args.get("country", "").strip()
    region = request.args.get("region", "").strip()
    if country:
        query = query.where(db.func.lower(Job.country) == country.lower())
    if region:
        terms = region_terms(region) if not country or country.casefold() == "japan" else (region,)
        query = query.where(db.or_(*(Job.region.icontains(term, autoescape=True) for term in terms)))
    if source:
        query = query.where(JobOrigin.source == source)
    jobs = db.session.scalars(query.order_by(Job.id.desc())).all()
    return jsonify([job.to_dict() for job in jobs])


@job_bp.get("/jobs/<int:job_id>")
def get_job_detail(job_id):
    job = db.session.scalar(visible_jobs().where(Job.id == job_id))
    if job is None:
        abort(404)
    return jsonify(job.to_dict())


@job_bp.get("/countries")
def get_countries():
    counts_query = visible_jobs().with_only_columns(Job.country, db.func.count(Job.id)).group_by(Job.country).order_by(Job.country)
    counts = dict(db.session.execute(counts_query).all())
    countries = list(dict.fromkeys([*COUNTRY_REGIONS, *counts]))
    if request.args.get("counts") == "1":
        return jsonify([{"name": country, "count": counts.get(country, 0)} for country in countries])
    return jsonify(countries)


@job_bp.get("/regions")
def get_regions():
    country = request.args.get("country", "").strip()
    if country == "Japan" and request.args.get("grouped") == "1":
        return jsonify(JAPAN_GROUPS)
    regions = set(COUNTRY_REGIONS.get(country, ()))
    if country != "Japan":
        active = visible_jobs().with_only_columns(Job.region).where(Job.country == country).distinct()
        regions.update(filter(None, db.session.scalars(active)))
    ordered = sorted(regions)
    if request.args.get("grouped") == "1":
        return jsonify([{"name": None, "regions": [{"name": r, "code": r} for r in ordered]}])
    return jsonify(ordered)


@job_bp.get("/jobs")
def get_jobs():
    return listing_response()
