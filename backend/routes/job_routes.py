import csv
import time
from functools import lru_cache
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from flask import Blueprint, Response, abort, current_app, jsonify, request, stream_with_context, url_for
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt.exceptions import PyJWTError
from sqlalchemy.orm import contains_eager, defer

from extensions import db
from utils import job_search
from models import ApplicantResume, User, GetOnBoardOffer, GetOnBoardPlace, HimalayasCheck, HimalayasOffer, Job, JobArea, JobDeadline, JobOrigin, JobPlace, Placement, SolidOffer, SolidPlace, SourcePublication
from utils.french_territorial_notices import COUNTRY_DEPARTMENTS
from utils import forem, getonboard, himalayas, nav_feed, solid_jobs
from utils.browse_filters import country_geography, matching_facts, requested_facts, restricted_last
from utils.listing_translation import translate_listings
from utils.translation_text import needs_title_description
from utils.site_language import LANGUAGES
from utils.countries import COUNTRIES, country_code, location_country
from utils.application_policy import residence_closed, stated_residence
from utils.source_policy import CATALOG, authorized, grant_digest, grants, market_sources
from utils.partner_availability import available_collections
from utils.listing_version import FRESH_INDEXED_SOURCES, fresh_sources, listing_version
from utils.locations import COUNTRY_REGIONS, JAPAN_GROUPS, PLACE_LEVELS, PREFECTURES, region_terms

job_bp = Blueprint("job", __name__)


@job_bp.post("/campaigns/hanoi_jobs/<placement>/<event>")
def hanoi_campaign_event(placement, event):
    if placement not in {"page", "group", "dav-alumni", "test-page", "test-group", "test-dav-alumni"}:
        abort(404)
    if event not in {"vacancy_view", "employer_click"}:
        abort(404)
    if request.headers.get("X-iJobBoard-Event") != "1" or request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
        abort(403)
    # Render timestamps the line. Only the two allowlisted labels enter the campaign log.
    print(f"jobseeker_campaign hanoi_jobs {placement} {event}", flush=True)
    return "", 204


def visible_jobs(*, indexed_demo=False):
    # The original checkout shipped a demonstration row. Preserve it on disk.
    demo = db.and_(
        Job.title == "Software Engineer", Job.country == "Japan", Job.region == "Tokyo",
        Job.apply_url.is_not_distinct_from("https://example.com/apply"),
    )
    if indexed_demo:
        # Look up Tokyo candidates separately so the full count can walk
        # the location index without fetching each job's description page.
        demo = Job.id.in_(db.select(Job.id).where(demo).correlate(None))
    demo = db.and_(demo, JobOrigin.job_id.is_(None))
    approvals = grants()
    open_sources = {key: item.get("publication_version") for key, item in CATALOG.items() if item["access"] == "open"}
    allowed = [JobOrigin.source.in_([key for key, version in open_sources.items() if not version])]
    editions = {key: version for key, version in open_sources.items() if version}
    for key in approvals:
        if key not in open_sources and authorized(key, approvals):
            editions[key] = grant_digest(key, approvals)
    for key, version in editions.items():
        imported = db.select(SourcePublication.source).where(
            SourcePublication.source == key, SourcePublication.digest == version)
        allowed.append(JobOrigin.source.in_(imported))
    return db.select(Job).outerjoin(Job.origin).options(
        contains_eager(Job.origin), db.joinedload(Job.placement).load_only(Placement.plan, Placement.company, Placement.salary_text), db.selectinload(Job.places), db.joinedload(Job.deadline),
        db.selectinload(Job.support_facts),
    ).where(
        db.or_(JobOrigin.job_id.is_(None), db.and_(JobOrigin.active.is_(True), db.or_(*allowed))),
        db.or_(JobOrigin.source.is_(None), JobOrigin.source.not_in(FRESH_INDEXED_SOURCES),
               JobOrigin.source.in_(fresh_sources(FRESH_INDEXED_SOURCES))),
        ~Job.deadline.has(JobDeadline.expires_at <= int(time.time())), db.not_(demo),
    )


def source_editions():
    return dict(db.session.execute(db.select(SourcePublication.source, SourcePublication.source_date)
                                    .where(SourcePublication.source_date.is_not(None))).all())


def stored_country_names():
    # Resolve the spellings actually used in existing databases, including ISO codes
    # and Unicode names that SQLite's built-in lower() cannot case-fold.
    names = db.union_all(db.select(Job.country).distinct(), db.select(JobPlace.country).distinct())
    return set(db.session.scalars(names))


def matching_country_names(country):
    key = location_country(country).casefold()
    return [name for name in stored_country_names() if location_country(name).casefold() == key]


def listing_response(source=None):
    facts = requested_facts(request.args)
    query = matching_facts(visible_jobs(), facts)
    editions = source_editions()
    country = location_country(request.args.get("country"))
    country_names = matching_country_names(country) if country else ()
    region = request.args.get("region", "").strip()
    terms = ()
    if region:
        terms = region_terms(region) if not country or country.casefold() == "japan" else (region,)
    if country or terms:
        def place_match(model):
            filters = []
            if country:
                filters.append(model.country.in_(country_names))
            if terms:
                filters.append(db.or_(*(model.region.icontains(t, autoescape=True) for t in terms)))
            return db.and_(*filters)
        # Look up candidate IDs by workplace before applying publication and expiry rules.
        primary = db.select(Job.id).where(place_match(Job))
        additional = db.select(JobPlace.job_id).where(place_match(JobPlace))
        query = query.where(Job.id.in_(db.union_all(primary, additional)))
    area2, area3 = request.args.get("area2", "").strip(), request.args.get("area3", "").strip()
    if (area2 or area3) and country and terms:
        # Places below the region: only jobs whose source stated them (job_area), at any workplace.
        # A town without area2 is that town anywhere in the region, also where no county was stated.
        stated = [JobArea.country.in_(country_names), db.or_(*(JobArea.level1.icontains(t, autoescape=True) for t in terms))]
        if area2:
            stated.append(JobArea.level2 == area2)
        if area3:
            stated.append(JobArea.level3 == area3)
        query = query.where(Job.id.in_(db.select(JobArea.job_id).where(*stated)))
    if source:
        query = query.where(JobOrigin.source == source)
    searched = job_search.matching_ids(request.args.get("q"))
    if searched is not None:
        query = query.where(Job.id.in_(searched))
        if not country:
            # Publisher: some sources' permission covers their own country's page only.
            query = query.where(db.or_(JobOrigin.source.is_(None), JobOrigin.source.not_in(job_search.SINGLE_COUNTRY)))
    featured = Job.placement.has(Placement.plan.in_(("featured", "spotlight")))
    ordering = [db.case((featured, 1), else_=0).desc()]
    if country in COUNTRY_DEPARTMENTS:
        verified_notice = db.and_(JobOrigin.source == "choisirpublic", Job.apply_url.is_not(None))
        ordering.append(db.case((verified_notice, 1), else_=0).desc())
    # Paid placements keep their place. Below them, jobs whose source limits who may apply (US citizens
    # and nationals, or US federal groups) come after jobs with no such stated limit.
    ordering.append(restricted_last())
    ordering.append(Job.id.desc())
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
        summaries = query.options(defer(Job.description), defer(Job.apply_url)).order_by(*ordering)
        jobs = db.session.scalars(summaries.limit(page_size).offset((page - 1) * page_size))
        result = {"jobs": [j.to_dict(summary=True, country=country, terms=terms, editions=editions) for j in jobs],
                  "total": total, "page": page, "pages": pages}
        language = request.args.get("lang")
        context_ids = [row["id"] for row in result["jobs"] if needs_title_description(row)] if language in LANGUAGES else []
        # Some occupational senses and named workplaces need corroboration from
        # the original description. Keep that prose out of the card response.
        descriptions = {}
        if context_ids:
            descriptions = dict(db.session.execute(db.select(Job.id, Job.description).where(Job.id.in_(context_ids))).all())
        translate_listings(result["jobs"], language, summary=True, title_descriptions=descriptions)
        market = country_code(country)
        if market and not facts and not region and source is None and searched is None:
            remote = himalayas.visible_offers(market).with_only_columns(db.func.count(HimalayasOffer.guid))
            number = db.session.scalar(remote)
            if number:
                check = db.session.get(HimalayasCheck, market)
                result["remote_collection"] = {"total": number, "checked": check.last_success,
                                               "url": url_for("himalayas_website.vacancies", market=market)}
        if market == "SJ" and not facts and not region and source is None and searched is None:
            number = nav_feed.count()
            if number:
                result["website_collection"] = {"name": "NAV Arbeidsplassen", "total": number,
                                                "url": url_for("nav_website.vacancies", lang=request.args.get("lang"))}
        if not facts and source is None and market in getonboard.MARKETS:
            eligible = getonboard.offers_for(market, region)
            number = db.session.scalar(eligible.with_only_columns(db.func.count(GetOnBoardOffer.key)))
            if number:
                result["website_collection"] = {
                    "name": "Get on Board", "total": number,
                    "url": url_for("getonboard_website.vacancies", market=market, region=region or None),
                }
        if not facts and country == "Belgium" and source is None:
            domestic = forem.country_count(region)
            result.update(total_with_collections=total + domestic, collections=[
                {"id": "leforem", "total": domestic, "url": "/api/collections/leforem", "license": forem.LICENSE}])
        return jsonify(result)
    # Keep the original full-array API usable for feeds larger than worker memory.
    @stream_with_context
    def all_listings():
        statement = query.order_by(*ordering).execution_options(yield_per=250)
        with db.session.scalars(statement) as jobs:
            yield "["
            separator = ""
            for batch in jobs.partitions(250):
                yield separator + ",".join(current_app.json.dumps(job.to_dict(country=country, terms=terms, editions=editions)) for job in batch)
                separator = ","
            yield "]\n"

    return Response(all_listings(), mimetype="application/json")


@job_bp.get("/jobs/<int:job_id>")
def get_job_detail(job_id):
    job = db.session.scalar(visible_jobs().where(Job.id == job_id))
    if job is None:
        abort(404)
    country = location_country(request.args.get("country"))
    result = job.to_dict(country=country, editions=source_editions(), **applicant_state())
    if country and result["country"].casefold() != country.casefold():
        abort(404)
    result["country_code"] = country_code(result["country"])
    translate_listings([result], request.args.get("lang"))
    # The application link depends on the reader's account and country, so no shared cache may keep it.
    return jsonify(result), 200, {"Cache-Control": "private, no-store"}


def applicant_state():
    """What the signed-in reader may do with a gated listing.

    A job seeker with a résumé on file sees gated application links once they have told us where they
    live. One who lives where applying through iJobBoard is closed is treated like a visitor from there.
    """
    state = dict(applicant_ready=False, residence_closed=False, residence_required=False)
    if not request.headers.get("Authorization"):
        return state
    try:
        verify_jwt_in_request(optional=True)
        identity = get_jwt_identity()
    except (JWTExtendedException, PyJWTError):
        return state
    user = identity is not None and db.session.get(User, int(identity))
    if not user or user.role != "seeker":
        return state
    residence = stated_residence(user.id)
    state.update(applicant_ready=db.session.get(ApplicantResume, user.id) is not None,
                 residence_closed=residence_closed(residence), residence_required=residence is None)
    return state


def visible_places(facts=()):
    dialect = db.engine.dialect
    materialize = dialect.name == "sqlite" and dialect.dbapi.sqlite_version_info >= (3, 35, 0)
    jobs = matching_facts(visible_jobs(indexed_demo=materialize), facts)
    visible = jobs.with_only_columns(Job.id, Job.country).cte("visible")
    if materialize:
        # Reuse the narrow result. Inlining the second reference can force
        # a random full-row lookup for every additional workplace.
        visible = visible.prefix_with("MATERIALIZED")
    return db.union_all(
        db.select(visible.c.id, visible.c.country),
        db.select(JobPlace.job_id, JobPlace.country).join(visible, visible.c.id == JobPlace.job_id),
    ).subquery()


def country_counts(facts=()):
    places = visible_places(facts)
    aliases = {raw: location_country(raw) for raw in stored_country_names() if raw != location_country(raw)}
    name = db.case(aliases, value=places.c.country, else_=places.c.country) if aliases else places.c.country
    query = db.select(name, db.func.count(db.distinct(places.c.id))).group_by(name).order_by(name)
    counts = dict(db.session.execute(query).all())
    if facts:
        return counts
    domestic = forem.country_count()
    if domestic:
        counts["Belgium"] = counts.get("Belgium", 0) + domestic
    polish = solid_jobs.country_count()
    if polish:
        counts["Poland"] = counts.get("Poland", 0) + polish
    for market, count in getonboard.country_counts().items():
        name = COUNTRIES[market].name
        counts[name] = counts.get(name, 0) + count
    for market, count in himalayas.country_counts().items():
        name = COUNTRIES[market].name
        counts[name] = counts.get(name, 0) + count
    svalbard = nav_feed.count()
    if svalbard:
        name = COUNTRIES["SJ"].name
        counts[name] = counts.get(name, 0) + svalbard
    return counts


@lru_cache(maxsize=1)
def directory_boards():
    local_boards = {}
    for policy in CATALOG.values():
        if len(policy["markets"]) == 1 and policy["markets"][0] != "*" and policy.get("directory_link", True):
            local_boards.setdefault(policy["markets"][0], []).append({"name": policy["name"], "url": policy["site"]})
    local_boards.setdefault("BE", []).append({"name": "Le Forem", "url": forem.SOURCE})
    suppressed_hosts = {urlsplit(p["site"]).hostname.removeprefix("www.") for p in CATALOG.values()
                        if p.get("directory_link") is False}
    path = Path(__file__).resolve().parents[1] / "data" / "publisher-markets.csv"
    measured_ranks = {}
    with path.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            country = row["country_code"]
            url = row["website"]
            referral_only = row["status"] == "Directory referral only"
            if (referral_only or row["status"] in ("Directory link", "Existing catalogue")) and row["measured_rank"]:
                measured_ranks.setdefault(country, {})[url.rstrip("/")] = int(row["measured_rank"])
            if not referral_only and row["status"] != "Directory link":
                continue
            dest = urlsplit(url)
            if (dest.scheme != "https" or not dest.hostname or dest.username or dest.password
                    or dest.hostname.removeprefix("www.") in suppressed_hosts):
                continue
            boards = local_boards.setdefault(country, [])
            entry = next((board for board in boards if board["url"].rstrip("/") == url.rstrip("/")), None)
            if entry is None:
                entry = {"name": row["publisher_or_board"], "url": url}
                boards.append(entry)
            if referral_only:
                entry["referral_only"] = True
    for country, ranks in measured_ranks.items():
        local_boards.get(country, []).sort(key=lambda board: ranks.get(board["url"].rstrip("/"), float("inf")))
    return local_boards


def directory_rows(facts=()):
    counts = country_counts(facts)
    approvals = grants()
    local_boards = directory_boards()
    collections = {} if facts else available_collections(current_app)
    return [{"name": c.name, "code": c.code, "aliases": c.aliases, "count": counts.get(c.name, 0),
                     "available_collection": collections.get(c.code), **country_geography(c.code), "boards": local_boards.get(c.code, []),
                     "has_domestic_source": bool(market_sources(c.code, approvals)[0])}
                    for c in sorted(COUNTRIES.values(), key=lambda c: c.name)]


_directory_lock = Lock()


@job_bp.get("/countries")
def get_countries():
    facts = requested_facts(request.args)
    if request.args.get("view") == "directory":
        if current_app.config["JOBBOARD_ENV"] != "production":
            return jsonify(directory_rows(facts))
        # All open tabs receive the same signal. Count the national inventory
        # once per public revision when those tabs revalidate concurrently.
        with _directory_lock:
            version = listing_version()
            cached = current_app.extensions.get("country_directory")
            if cached is None or cached[0] != version:
                cached = version, {}
                current_app.extensions["country_directory"] = cached
            if facts not in cached[1]:
                cached[1][facts] = directory_rows(facts)
            rows = cached[1][facts]
        return jsonify(rows)
    counts = country_counts(facts)
    countries = list(dict.fromkeys([*COUNTRY_REGIONS, *sorted(c.name for c in COUNTRIES.values()), *counts]))
    if request.args.get("counts") == "1":
        entries = [{"name": country, "count": counts.get(country, 0)} for country in countries]
        if request.args.get("iso") == "1":
            for entry in entries:
                entry["code"] = country_code(entry["name"])
        return jsonify(entries)
    return jsonify(countries)


def visible_regions(country_names):
    # Walk each location index once. A region needs only one visible job, even
    # when thousands of vacancies share it. Keep both workplaces in one snapshot.
    visible = visible_jobs().with_only_columns(Job.id)

    def regions_for(model, jobs):
        pairs = db.select(model.country, model.region).where(model.country.in_(country_names)).distinct().subquery()
        eligible = jobs.where(model.country == pairs.c.country, model.region == pairs.c.region)
        return db.select(pairs.c.region).where(eligible.exists())

    additional = visible.join(JobPlace, JobPlace.job_id == Job.id)
    return db.union(regions_for(Job, visible), regions_for(JobPlace, additional))


@job_bp.get("/regions")
def get_regions():
    country = location_country(request.args.get("country"))
    if country == "Japan" and request.args.get("grouped") == "1":
        return jsonify(JAPAN_GROUPS)
    regions = set(COUNTRY_REGIONS.get(country, ()))
    if country == "Belgium" and forem.edition():
        regions.update(forem.REGIONS.values())
    if country == "Poland":
        active = solid_jobs.visible_offers().with_only_columns(SolidOffer.key)
        cities = db.select(SolidPlace.city).where(SolidPlace.offer_key.in_(active)).distinct()
        regions.update(db.session.scalars(cities))
    market = country_code(country)
    if market in getonboard.MARKETS:
        cities = getonboard.visible_places().with_only_columns(GetOnBoardPlace.city).where(
            GetOnBoardPlace.market == market).distinct()
        regions.update(db.session.scalars(cities))
    if country != "Japan":
        names = matching_country_names(country)
        if names:
            regions.update(filter(None, db.session.scalars(visible_regions(names))))
    ordered = sorted(regions)
    if request.args.get("grouped") == "1":
        return jsonify([{"name": None, "regions": [{"name": r, "code": r} for r in ordered]}])
    return jsonify(ordered)


@job_bp.get("/jobs")
def get_jobs():
    return listing_response()


@job_bp.get("/jobs/places")
def get_search_places():
    """The next place level down, with how many jobs match in each: countries, then the levels a country uses
    (US: state, county, town). Lets a visitor narrow by place before or after searching. Counts use the same
    rules as /api/jobs (visible jobs, visa or housing filters, other workplaces of a job).

    Below the region level only places a source stated (or an official list mapped exactly) are listed;
    "unstated" counts the jobs here that name nothing more exact, which stay on this level's page."""
    searched = job_search.matching_ids(request.args.get("q"))
    country = location_country(request.args.get("country"))
    region = request.args.get("region", "").strip()
    area2 = request.args.get("area2", "").strip()
    levels = PLACE_LEVELS.get(country_code(country) or "", ["region"]) if country else []
    depth = 0 if not region else 3 if request.args.get("area3", "").strip() else 2 if area2 else 1
    empty = {"level": levels[depth] if depth < len(levels) else None, "places": [], "unstated": 0, "loose_level": None, "loose": []}
    # Without search words a country's own region list is the side menu; counting a whole country is too costly.
    if (searched is None and depth == 0) or (country and depth >= len(levels)) or (region and not country):
        return jsonify(empty)
    matching = matching_facts(visible_jobs(), requested_facts(request.args))
    if searched is not None:
        matching = matching.where(Job.id.in_(searched))
    if not country:
        # Publisher: some sources' permission covers their own country's page only.
        matching = matching.where(db.or_(JobOrigin.source.is_(None), JobOrigin.source.not_in(job_search.SINGLE_COUNTRY)))
        ids = matching.with_only_columns(Job.id)
        pairs = db.union(
            db.select(Job.id.label("job"), Job.country.label("place")).where(Job.id.in_(ids)),
            db.select(JobPlace.job_id, JobPlace.country).where(JobPlace.job_id.in_(ids))).subquery()
        counts = {}
        for name, count in db.session.execute(db.select(pairs.c.place, db.func.count()).group_by(pairs.c.place)):
            code = country_code(location_country(name)) if name else None
            if code:
                counts[code] = counts.get(code, 0) + count
        places = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        return jsonify({**empty, "level": "country", "places": [{"code": code, "count": count} for code, count in places]})
    names = matching_country_names(country)
    if not names:
        return jsonify(empty)
    ids = matching.with_only_columns(Job.id)
    if depth == 0:
        pairs = db.union(
            db.select(Job.id.label("job"), Job.region.label("place")).where(Job.id.in_(ids), Job.country.in_(names)),
            db.select(JobPlace.job_id, JobPlace.region).where(JobPlace.job_id.in_(ids), JobPlace.country.in_(names))).subquery()
        if country.casefold() == "japan":
            # Japan's menu lists prefectures by code, and its filter matches a prefecture inside the stored place.
            # Count each job once per prefecture; places naming no prefecture are left out.
            jobs_by_code = {}
            for row in db.session.execute(db.select(pairs.c.job, pairs.c.place).where(pairs.c.place != "")):
                place = (row.place or "").casefold()
                for code, name in PREFECTURES.items():
                    if name.casefold() in place or code.casefold() == place:
                        jobs_by_code.setdefault(code, set()).add(row.job)
            places = sorted(((code, len(found)) for code, found in jobs_by_code.items()), key=lambda item: (-item[1], item[0]))
            return jsonify({**empty, "places": [{"code": code, "name": PREFECTURES[code], "count": count} for code, count in places]})
        rows = db.session.execute(db.select(pairs.c.place, db.func.count()).group_by(pairs.c.place)).all()
        places = sorted(((name, count) for name, count in rows if name), key=lambda item: (-item[1], item[0]))
        return jsonify({**empty, "places": [{"code": name, "name": name, "count": count} for name, count in places]})
    # Below the region: jobs in this place (any workplace, as /api/jobs filters it), then the stated places one
    # level further down. Both start from the place rows' indexes and check visibility only for those jobs.
    terms = region_terms(region) if country.casefold() == "japan" else (region,)
    in_level1 = db.and_(JobArea.country.in_(names), db.or_(*(JobArea.level1.icontains(t, autoescape=True) for t in terms)))
    def region_match(model):
        return db.and_(model.country.in_(names), db.or_(*(model.region.icontains(t, autoescape=True) for t in terms)))
    level, scope = (JobArea.level2, in_level1) if depth == 1 else (JobArea.level3, db.and_(in_level1, JobArea.level2 == area2))
    # Towns whose source names no county (a city in several counties, or no exact match in the official list)
    # are listed beside the counties, so the town is still reachable without guessing a county.
    loose_level = levels[2] if depth == 1 and len(levels) > 2 else None
    loose_scope = db.and_(in_level1, JobArea.level2 == "")

    def named_places(level, scope):
        if searched is None:
            # Browsing without search words: places with at least one visible job, without counts. Counting
            # every job of a large region checks each one's visibility, which is too slow; this walks the place
            # index once and stops at the first visible job per place, as the region menu does.
            names_here = db.select(level.label("place")).where(scope, level != "").distinct().subquery()
            eligible = matching.join(JobArea, JobArea.job_id == Job.id).where(scope, level == names_here.c.place)
            return [{"code": name, "name": name, "count": None}
                    for name in sorted(db.session.scalars(db.select(names_here.c.place).where(eligible.exists())))]
        stated = matching.join(JobArea, JobArea.job_id == Job.id).where(scope, level != "").with_only_columns(
            JobArea.job_id.label("job"), level.label("place")).distinct().subquery()
        rows = db.session.execute(db.select(stated.c.place, db.func.count()).group_by(stated.c.place)).all()
        return [{"code": name, "name": name, "count": count} for name, count in sorted(rows, key=lambda item: (-item[1], item[0]))]

    result = {**empty, "places": named_places(level, scope), "loose_level": loose_level,
              "loose": named_places(JobArea.level3, loose_scope) if loose_level else []}
    if searched is None:
        return jsonify(result)
    if depth == 1:
        here = matching.where(Job.id.in_(db.union_all(db.select(Job.id).where(region_match(Job)),
                                                      db.select(JobPlace.job_id).where(region_match(JobPlace)))))
    else:
        here = matching.where(Job.id.in_(db.select(JobArea.job_id).where(scope)))
    total = db.session.scalar(here.with_only_columns(db.func.count(db.distinct(Job.id))))
    # Jobs naming anything below this level (every job_area row names a county, a town or both).
    deeper = in_level1 if depth == 1 else db.and_(scope, JobArea.level3 != "")
    named = db.session.scalar(matching.join(JobArea, JobArea.job_id == Job.id).where(deeper).with_only_columns(
        db.func.count(db.distinct(JobArea.job_id))))
    return jsonify({**result, "unstated": max(0, total - named)})


@job_bp.get("/listing-version")
def get_listing_version():
    return jsonify(revision=listing_version()), 200, {"Cache-Control": "no-store"}


@job_bp.get("/listing-events")
def listing_events_fallback():
    # The asynchronous Render entry point serves the stream. A WSGI-only server
    # returns 204 so EventSource stops reconnecting and the client uses versions.
    return "", 204, {"Cache-Control": "no-store"}
