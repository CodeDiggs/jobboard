import time

import click
import requests
from flask.cli import with_appcontext
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import Job, JobOrigin, SourceRefresh
from utils.scrape_gaijinpot import fetch_gaijinpot_jobs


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
    with db.session.begin():
        if not _claim_refresh(source, started_ns):
            return False
        origins = db.session.scalars(db.select(JobOrigin).options(db.joinedload(JobOrigin.job)).where(JobOrigin.source == source))
        previous = {origin.external_id: origin for origin in origins}
        current = {str(row["id"]): row for row in rows}
        for external_id, row in current.items():
            origin = previous.pop(external_id, None)
            if origin is None:
                origin = JobOrigin(source=source, external_id=external_id, job=Job())
                db.session.add(origin)
            origin.active = True
            origin.company = row.get("company")
            origin.salary_text = row.get("salary_text")
            for field in ("title", "country", "region", "salary", "currency", "description", "visa_type", "apply_url"):
                setattr(origin.job, field, row.get(field))
        for origin in previous.values():
            origin.active = False
    return True


@click.command("refresh-jobs")
@click.argument("source", type=click.Choice(["gaijinpot"]))
@with_appcontext
def refresh_jobs(source):
    """Fetch a complete listing snapshot for a source you have permission to publish."""
    started_ns = time.time_ns()
    try:
        rows = fetch_gaijinpot_jobs()
    except (ValueError, requests.RequestException) as error:
        raise click.ClickException(f"Refresh failed. Previous listings are intact. {error}") from error
    if publish_snapshot(source, rows, started_ns):
        click.echo(f"Published {len(rows)} listings from {source}.")
    else:
        click.echo("A newer refresh was already published.")
