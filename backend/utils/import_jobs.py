import json
import time
from itertools import islice
from tempfile import TemporaryFile

import click
import requests
from flask.cli import with_appcontext
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Job, JobOrigin, SourceRefresh
from utils.platsbanken import fetch_platsbanken_jobs
from utils.scrape_gaijinpot import fetch_gaijinpot_jobs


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


def publish_snapshot(source, rows, started_ns):
    """Publish a complete fetch atomically. Preserve IDs, including for jobs that reopen."""
    # SQLite's default rollback journal blocks browsers during a national import.
    if db.engine.dialect.name == "sqlite":
        with db.engine.connect() as connection:
            if connection.exec_driver_sql("PRAGMA journal_mode").scalar_one() == "delete":
                connection.exec_driver_sql("PRAGMA journal_mode=WAL").close()
    with db.session.begin():
        if not _claim_refresh(source, started_ns):
            return False
        active_ids = db.select(JobOrigin.external_id).where(JobOrigin.source == source, JobOrigin.active.is_(True))
        missing = set(db.session.scalars(active_ids))
        for batch in _batches(rows):
            current = {str(row["id"]): row for row in batch}
            query = db.select(JobOrigin).options(db.joinedload(JobOrigin.job)).where(
                JobOrigin.source == source, JobOrigin.external_id.in_(current),
            )
            existing = {origin.external_id: origin for origin in db.session.scalars(query)}
            for external_id, row in current.items():
                origin = existing.get(external_id)
                if origin is None:
                    origin = JobOrigin(source=source, external_id=external_id, job=Job())
                    db.session.add(origin)
                origin.active = True
                origin.company = row.get("company")
                origin.salary_text = row.get("salary_text")
                for field in ("title", "country", "region", "salary", "currency", "description", "visa_type", "apply_url"):
                    setattr(origin.job, field, row.get(field))
            db.session.flush()
            missing.difference_update(current)
        for batch in _batches(missing):
            db.session.execute(db.update(JobOrigin).where(
                JobOrigin.source == source, JobOrigin.external_id.in_(batch),
            ).values(active=False))
    return True


@click.command("refresh-jobs")
@click.argument("source", type=click.Choice(["gaijinpot", "platsbanken"]))
@with_appcontext
def refresh_jobs(source):
    """Fetch a complete listing snapshot for a source you have permission to publish."""
    started_ns = time.time_ns()
    fetch = fetch_platsbanken_jobs if source == "platsbanken" else fetch_gaijinpot_jobs
    # Finish the network transfer before taking a database write lock.
    with TemporaryFile(mode="w+", encoding="utf-8") as staged:
        ids = set()
        try:
            for count, row in enumerate(fetch(), 1):
                staged.write(json.dumps(row, ensure_ascii=False) + "\n")
                ids.add(str(row["id"]))
                if count % 10000 == 0:
                    click.echo(f"Downloaded {count:,} listings from {source}…")
        except (ValueError, requests.RequestException) as error:
            raise click.ClickException(f"Refresh failed. Previous listings are intact. {error}") from error
        staged.seek(0)
        click.echo(f"Updating the database from {source}…")
        if publish_snapshot(source, map(json.loads, staged), started_ns):
            click.echo(f"Published {len(ids)} listings from {source}.")
        else:
            click.echo("A newer refresh was already published.")
