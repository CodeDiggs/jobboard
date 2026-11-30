from flask import Blueprint, Response, abort, current_app, jsonify, request, stream_with_context
from sqlalchemy.orm import contains_eager, defer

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
    if "page" in request.args or "page_size" in request.args:
        try:
            page = int(request.args.get("page", "1"))
            page_size = int(request.args.get("page_size", "100"))
        except ValueError:
            return jsonify(message="Page and page size must be integers."), 400
        if page < 1 or not 1 <= page_size <= 100:
            return jsonify(message="Use a positive page and a page size from 1 to 100."), 400
        total = db.session.scalar(query.with_only_columns(db.func.count(Job.id)))
        pages = max(1, (total + page_size - 1) // page_size)
        page = min(page, pages)
        summaries = query.options(defer(Job.description), defer(Job.apply_url)).order_by(Job.id.desc())
        jobs = db.session.scalars(summaries.limit(page_size).offset((page - 1) * page_size))
        return jsonify(jobs=[job.to_dict(summary=True) for job in jobs], total=total, page=page, pages=pages)
    # Keep the original full-array API usable for feeds larger than worker memory.
    @stream_with_context
    def all_listings():
        statement = query.order_by(Job.id.desc()).execution_options(yield_per=250)
        with db.session.scalars(statement) as jobs:
            yield "["
            separator = ""
            for batch in jobs.partitions(250):
                yield separator + ",".join(current_app.json.dumps(job.to_dict()) for job in batch)
                separator = ","
            yield "]\n"

    return Response(all_listings(), mimetype="application/json")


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
