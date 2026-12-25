import json
import time
from collections import defaultdict
from itertools import count as sequence, islice
from tempfile import TemporaryFile

import click
import requests
from ijson import JSONError
from flask import current_app
from flask.cli import with_appcontext
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from extensions import db
from models import Job, JobArea, JobOrigin, JobPlace, JobDeadline, JobSupportFact, SourceRefresh, SourcePublication
from utils.source_policy import CATALOG, grant_digest, grants, require_permission
from utils.listing_version import mark_listings_changed
from utils.feed_common import country_code
from utils.mission_editions import EDITION_SOURCES, read_edition
from utils.approved_apis import fetch_hkcivil, fetch_reliefweb
from utils.french_diplomatic_jobs import fetch_diplomatic_jobs
from utils.jinji_feed import fetch_jinji
from utils.isle_of_man import fetch_isle_of_man
from utils.irish_hse import fetch_irish_hse
from utils.jersey import fetch_jersey
from utils.edmonton import fetch_edmonton
from utils.helsinki import fetch_helsinki
from utils.irish_hea import fetch_irish_hea
from utils.queensland import fetch_queensland
from utils.werken_nederland import fetch_embassy_internships, fetch_island, fetch_werken_nederland
from utils.caribbean_netherlands import fetch_rcn
from utils.dfat_vacancies import fetch_dfat
from utils.eeas_delegations import fetch_delegation
from utils.eeas_civil_posts import fetch_civil_posts
from utils.peace_corps_jobs import fetch_peace_corps
from utils.new_caledonia import fetch_new_caledonia
from utils.icmr import fetch_icmr
from utils.teaching_vacancies import fetch_teaching_vacancies
from utils.eu_careers import fetch_eu_careers
from utils.spain_exterior import fetch_spain_exterior
from utils.enest_vacancies import fetch_enest
from utils.cariere import fetch_cariere
from utils.karriere_nrw import fetch_karriere_nrw
from utils.chile import fetch_chile
from utils.partner_feed import fetch_partner
from utils.public_datasets import fetch_czechia, fetch_france, fetch_latvia, fetch_nyc, fetch_taiwan
from utils.euskadi import fetch_euskadi
from utils.usajobs_feed import TERRITORY_STATES, fetch_usajobs, territorial_duty_station
from utils.platsbanken import fetch_platsbanken_jobs
from utils.scrape_gaijinpot import fetch_gaijinpot_jobs


class RefreshStopped(Exception):
    """The retiring web worker needs to release SQLite for in-flight requests."""


def refresh_worker_running(app):
    running = app.extensions.get("refresh_worker_running")
    return running is None or running()


def _check_refresh_worker():
    # Raise through session.begin() so the claim and every flushed batch roll back together.
    if not refresh_worker_running(current_app):
        raise RefreshStopped


def _batches(rows, size=250):
    rows = iter(rows)
    while batch := list(islice(rows, size)):
        yield batch


def _claim_refresh(source, started_ns):
    # Taking the write lock before reading listings serializes same-source imports.
    claim = db.update(SourceRefresh).where(
        SourceRefresh.source == source, SourceRefresh.started_ns < started_ns,
    ).values(started_ns=started_ns)
    if db.session.execute(claim).rowcount:
        return True
    if db.session.get(SourceRefresh, source) is not None:
        return False
    try:
        with db.session.begin_nested():
            db.session.add(SourceRefresh(source=source, started_ns=started_ns))
            db.session.flush()
    except IntegrityError:
        return bool(db.session.execute(claim).rowcount)
    return True


def current_digest(source):
    approvals = grants()
    require_permission(source, approvals)
    if CATALOG[source]["access"] == "open":
        return CATALOG[source].get("publication_version") or CATALOG[source].get("import_version")
    return grant_digest(source, approvals)


def permitted_rows(source, rows):
    if CATALOG[source]["access"] == "open":
        yield from rows
        return
    approval = grants()[source]
    markets, fields = approval["markets"], set(approval["fields"])
    for row in rows:
        places = [(row["country"], row["region"]), *row.get("locations", [])]
        keep = ["*" in markets or country_code(c) in markets for c, r in places]
        allowed = [place for place, kept in zip(places, keep) if kept]
        if allowed:
            permitted = {k: v for k, v in row.items() if k in fields}
            if "areas" in permitted:
                permitted["areas"] = [area for area, kept in zip(row["areas"], keep) if kept]
            yield {**permitted, "country": allowed[0][0], "region": allowed[0][1], "locations": allowed[1:]}


def secondary_places(country, region, locations):
    return {tuple(p) for p in locations} - {(country, region)}


def stated_areas(country, region, locations, areas):
    """(country, level1, level2, level3) for each workplace whose row states a level below its region.

    areas lines up with [main place, *locations]; each entry is None, [level2] or [level2, level3], where
    level2 may be None when only the town is known (a town in several counties is never given one)."""
    result = set()
    for (place_country, place_region), area in zip([(country, region), *map(tuple, locations)], areas or ()):
        level2 = (area[0] if area else None) or ""
        level3 = (area[1] if area and len(area) > 1 else None) or ""
        if place_region and (level2 or level3):
            result.add((place_country, place_region, level2, level3))
    return result


def replace_areas(job, locations, areas):
    wanted = stated_areas(job.country, job.region, locations, areas)
    present = {(a.country, a.level1, a.level2, a.level3): a for a in job.areas}
    for key in present.keys() - wanted:
        job.areas.remove(present[key])
    for country, level1, level2, level3 in sorted(wanted - present.keys()):
        job.areas.append(JobArea(country=country, level1=level1, level2=level2, level3=level3))


def replace_places(job, locations):
    places = secondary_places(job.country, job.region, locations)
    by_place = {(p.country, p.region): p for p in job.places}
    for place in by_place.keys() - places:
        job.places.remove(by_place[place])
    for country, region in sorted(places - by_place.keys()):
        job.places.append(JobPlace(country=country, region=region))


def upgrade_usajobs_places():
    # Reclassify the last complete OPM edition even when its live feed is
    # temporarily unavailable. Existing job IDs and original links survive.
    with db.session.begin():
        previous = db.session.get(SourcePublication, "usajobs")
        if previous is None or previous.digest is not None:
            return
        claimed = db.session.execute(db.update(SourcePublication).where(
            SourcePublication.source == "usajobs", SourcePublication.digest.is_(None),
        ).values(digest=CATALOG["usajobs"]["import_version"]))
        if not claimed.rowcount:
            return

        def territorial(model):
            return db.and_(model.country == "USA", model.region.in_(TERRITORY_STATES))

        affected = db.select(Job).join(Job.origin).where(
            JobOrigin.source == "usajobs", db.or_(territorial(Job), Job.places.any(territorial(JobPlace))),
        ).options(db.selectinload(Job.places))
        jobs = db.session.scalars(affected).all()
        for job in jobs:
            job.country, job.region = territorial_duty_station(job.country, job.region)
            replace_places(job, [territorial_duty_station(p.country, p.region) for p in job.places])
        if jobs:
            mark_listings_changed()


JOB_FIELDS = ("title", "country", "region", "salary", "currency", "description", "visa_type", "apply_url")
ORIGIN_FIELDS = ("company", "salary_text")


def snapshot_changes(source, current):
    # The refresh claim already holds SQLite's writer lock. Compare the stored
    # values in this transaction without constructing a graph of unchanged jobs.
    query = db.select(
        JobOrigin.external_id, Job.id, JobDeadline.expires_at,
        *(getattr(JobOrigin, field) for field in ORIGIN_FIELDS),
        *(getattr(Job, field) for field in JOB_FIELDS),
    ).select_from(JobOrigin).join(JobOrigin.job).outerjoin(Job.deadline).where(
        JobOrigin.source == source, JobOrigin.active.is_(True), JobOrigin.external_id.in_(current),
    )
    candidates = {}
    for key, job_id, expires_at, *values in db.session.execute(query):
        row = current[key]
        if expires_at == row.get("expires_at") and values == [row.get(k) for k in ORIGIN_FIELDS + JOB_FIELDS]:
            candidates[job_id] = key
    if not candidates:
        return current

    places = defaultdict(set)
    facts = defaultdict(set)
    for job_id, country, region in db.session.execute(
            db.select(JobPlace.job_id, JobPlace.country, JobPlace.region).where(JobPlace.job_id.in_(candidates))):
        places[job_id].add((country, region))
    for job_id, kind in db.session.execute(
            db.select(JobSupportFact.job_id, JobSupportFact.kind).where(JobSupportFact.job_id.in_(candidates))):
        facts[job_id].add(kind)
    areas = defaultdict(set)
    for job_id, *area in db.session.execute(db.select(JobArea.job_id, JobArea.country, JobArea.level1, JobArea.level2,
                                                      JobArea.level3).where(JobArea.job_id.in_(candidates))):
        areas[job_id].add(tuple(area))

    changes = current.copy()
    for job_id, key in candidates.items():
        row = current[key]
        locations = row.get("locations", ())
        support = row.get("support_facts", ())
        # Leave single-use iterators for the writer.
        if (not isinstance(locations, (list, tuple)) or not isinstance(support, (list, tuple))
                or not all(isinstance(place, (list, tuple)) for place in locations)):
            continue
        stated = row.get("areas", ())
        if not isinstance(stated, (list, tuple)):
            continue
        secondary = secondary_places(row["country"], row["region"], locations)
        if (secondary == places[job_id] and set(support) == facts[job_id]
                and stated_areas(row["country"], row["region"], locations, stated) == areas[job_id]):
            del changes[key]
    return changes


def write_batch(source, current):
    query = db.select(JobOrigin).options(
        db.joinedload(JobOrigin.job).selectinload(Job.places),
        db.joinedload(JobOrigin.job).selectinload(Job.areas),
        db.joinedload(JobOrigin.job).joinedload(Job.deadline),
        db.joinedload(JobOrigin.job).selectinload(Job.support_facts),
    ).where(
        JobOrigin.source == source, JobOrigin.external_id.in_(current),
    )
    existing = {origin.external_id: origin for origin in db.session.scalars(query)}
    for external_id, row in current.items():
        origin = existing.get(external_id)
        if origin is None:
            origin = JobOrigin(source=source, external_id=external_id, job=Job())
            db.session.add(origin)
        origin.active = True
        for field in ORIGIN_FIELDS:
            setattr(origin, field, row.get(field))
        for field in JOB_FIELDS:
            setattr(origin.job, field, row.get(field))
        job = origin.job
        locations = list(row.get("locations", ()))
        replace_places(job, locations)
        replace_areas(job, locations, row.get("areas", ()))
        facts = set(row.get("support_facts", ()))
        present = {fact.kind: fact for fact in job.support_facts}
        for kind in present.keys() - facts:
            job.support_facts.remove(present[kind])
        for kind in sorted(facts - present.keys()):
            job.support_facts.append(JobSupportFact(kind=kind))
        expires_at = row.get("expires_at")
        if expires_at is None:
            job.deadline = None
        elif job.deadline:
            job.deadline.expires_at = expires_at
        else:
            job.deadline = JobDeadline(expires_at=expires_at)
    changed = bool(db.session.new) or any(db.session.is_modified(obj) for obj in db.session.dirty)
    db.session.flush()
    return changed


def publish_snapshot(source, rows, started_ns, *, collected_under=None):
    """Publish a complete fetch atomically. Preserve IDs, including for jobs that reopen."""
    _check_refresh_worker()
    digest = current_digest(source)
    if collected_under is not None and collected_under != digest:
        raise ValueError("The source agreement changed during collection")
    # SQLite's default rollback journal blocks browsers during a national import.
    if db.engine.dialect.name == "sqlite":
        with db.engine.connect() as connection:
            if connection.exec_driver_sql("PRAGMA journal_mode").scalar_one() == "delete":
                connection.exec_driver_sql("PRAGMA journal_mode=WAL").close()
    with db.session.begin():
        if not _claim_refresh(source, started_ns):
            return False
        source_date = None
        changed = False
        active_ids = db.select(JobOrigin.external_id).where(JobOrigin.source == source, JobOrigin.active.is_(True))
        missing = set(db.session.scalars(active_ids))
        sqlite = db.engine.dialect.name == "sqlite"
        compare_at, stride = 0, 1
        for index, batch in enumerate(_batches(permitted_rows(source, rows))):
            _check_refresh_worker()
            current = {str(row["id"]): row for row in batch}
            for row in current.values():
                edition = row.get("source_date")
                if edition:
                    if source_date and source_date != edition:
                        raise ValueError("Inconsistent publication dates within the inventory")
                    source_date = edition
            updates = current
            if sqlite and index >= compare_at and not missing.isdisjoint(current):
                updates = snapshot_changes(source, current)
                # During a full rewrite, back off the extra comparisons. The
                # ordinary writer still processes every row in skipped batches.
                stride = 1 if len(updates) < len(current) else stride * 2
                compare_at = index + stride
            if updates:
                changed |= write_batch(source, updates)
            # An unchanged row is still present and must survive withdrawal.
            missing.difference_update(current)
        for batch in _batches(missing):
            _check_refresh_worker()
            db.session.execute(db.update(JobOrigin).where(
                JobOrigin.source == source, JobOrigin.external_id.in_(batch),
            ).values(active=False))
        _check_refresh_worker()
        if current_digest(source) != digest:
            raise ValueError("The source agreement changed during publication")
        previous = db.session.get(SourcePublication, source)
        if changed or missing or previous is None or (previous.digest, previous.source_date) != (digest, source_date):
            mark_listings_changed()
        db.session.merge(SourcePublication(source=source, digest=digest, source_date=source_date))
    return True


def source_rows(source, publish_progress=None):
    require_permission(source)
    if CATALOG[source].get("publisher_check_paused"):
        raise ValueError(f"{source}: awaiting a supported publisher feed")
    collectors = {"dfat": fetch_dfat, "peacecorps": fetch_peace_corps, "eeas": fetch_delegation, "enest": fetch_enest}
    collector = CATALOG[source].get("collector")
    if collector in collectors:
        return collectors[collector](source)
    if source == "werkennl":
        return fetch_werken_nederland(publish_progress)
    if source in {"werkencw", "werkensx"}:
        return fetch_island(CATALOG[source]["markets"][0])
    feeds = {"eeascivilposts": fetch_civil_posts, "werkenstages": fetch_embassy_internships, "irishhea": fetch_irish_hea, "qldeducation": fetch_queensland, "rcnbq": fetch_rcn,
             "platsbanken": fetch_platsbanken_jobs, "usajobs": fetch_usajobs, "jinji": fetch_jinji,
             "jerseyjobs": fetch_jersey, "iompublicservice": fetch_isle_of_man, "irishhse": fetch_irish_hse, "euskadiope": fetch_euskadi, "nycjobs": fetch_nyc, "nva": fetch_latvia, "uradprace": fetch_czechia,
             "drhfpnc": fetch_new_caledonia, "taiwanjobs": fetch_taiwan, "choisirpublic": fetch_france, "frdiplomatie": fetch_diplomatic_jobs, "edmonton": fetch_edmonton,
             "helsinkicity": fetch_helsinki, "icmr": fetch_icmr, "dfevacancies": fetch_teaching_vacancies,
             "eucareers": fetch_eu_careers, "spainexterior": fetch_spain_exterior, "carieremd": fetch_cariere, "karrierenrw": fetch_karriere_nrw}
    if source in feeds:
        return feeds[source]()
    method = grants()[source].get("method")
    partner_apis = {"hkcivil": fetch_hkcivil, "reliefweb": fetch_reliefweb, "clserviciocivil": fetch_chile}
    if method == "api" and source in partner_apis:
        return partner_apis[source]()
    if source == "gaijinpot" and method == "html":
        return fetch_gaijinpot_jobs()
    return fetch_partner(source)


@click.command("refresh-jobs")
@click.argument("source", type=click.Choice([*CATALOG, "all-open"]))
@with_appcontext
def refresh_jobs(source):
    """Fetch a complete listing snapshot for a source you have permission to publish."""
    if source == "all-open":
        failed = []
        for key, item in CATALOG.items():
            if item["access"] == "open":
                try:
                    refresh_source(key)
                except click.ClickException as error:
                    click.echo(f"{key}: {error}", err=True)
                    failed.append(key)
        if failed:
            raise click.ClickException("Failed sources: " + ", ".join(failed))
    else:
        refresh_source(source)


def refresh_source(source):
    # Reserve consecutive version numbers at the start, so a newer concurrent run always wins.
    versions = sequence(time.time_ns())
    # Finish the network transfer before taking a database write lock.
    with TemporaryFile(mode="w+", encoding="utf-8") as staged:
        ids = set()
        try:
            collected_under = current_digest(source)
            if source in EDITION_SOURCES:
                checked_at, rows = read_edition(source)
                # Use the original publisher check for ordering, withdrawals and expiry.
                versions = sequence(checked_at * 1_000_000_000)
            elif source == "werkennl":
                # A first pass through the government sitemap can take several minutes.
                # Each checkpoint contains only records matching the current complete sitemap.
                def publish_progress(verified):
                    publish_snapshot(source, verified, next(versions), collected_under=collected_under)
                rows = source_rows(source, publish_progress)
            else:
                rows = source_rows(source)
            for count, row in enumerate(permitted_rows(source, rows), 1):
                staged.write(json.dumps(row, ensure_ascii=False) + "\n")
                ids.add(str(row["id"]))
                if count % 10000 == 0:
                    click.echo(f"Downloaded {count:,} listings from {source}…")
            if CATALOG[source]["access"] == "open" and not ids and not CATALOG[source].get("allow_empty"):
                raise ValueError("No current identifiable vacancies in the national or municipal export")
        except (ValueError, OSError, JSONError, requests.RequestException, KeyError) as error:
            raise click.ClickException(f"Refresh failed. Previous listings are intact. {error}") from error
        staged.seek(0)
        click.echo(f"Updating the database from {source}…")
        try:
            published = publish_snapshot(source, map(json.loads, staged), next(versions), collected_under=collected_under)
        except (ValueError, SQLAlchemyError) as error:
            raise click.ClickException(f"Could not publish {source}. Database changes were rolled back ({type(error).__name__}).") from error
        if published:
            click.echo(f"Published {len(ids)} listings from {source}.")
        else:
            click.echo("A newer refresh was already published.")
