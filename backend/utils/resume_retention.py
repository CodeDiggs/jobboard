"""Profile résumé retention: 24 months without a sign-in (John, December 21, 2026).

This command only counts. Deletion waits for the reminder email that the privacy notice
promises before a résumé is removed, and the site has no outbound email yet.
Snapshots already sent to employers follow the application withdrawal rules instead.
"""
import time

import click
from flask.cli import with_appcontext

from extensions import db
from models import AccountActivity, ApplicantResume

RETENTION_MONTHS = 24
REMINDER_DAYS = 30
MONTH = 30 * 86400


def retention_counts(now=None, months=RETENTION_MONTHS):
    now = int(time.time()) if now is None else now
    cutoff = now - months * MONTH
    reminder = cutoff + REMINDER_DAYS * 86400
    # A résumé with no recorded sign-in predates tracking. Count it as active from today.
    inactive = db.select(db.func.count()).select_from(ApplicantResume).join(
        AccountActivity, AccountActivity.user_id == ApplicantResume.owner_id)
    return {
        "resumes": db.session.scalar(db.select(db.func.count()).select_from(ApplicantResume)),
        "untracked": db.session.scalar(db.select(db.func.count()).select_from(ApplicantResume).outerjoin(
            AccountActivity, AccountActivity.user_id == ApplicantResume.owner_id).where(AccountActivity.user_id.is_(None))),
        "reminder_due": db.session.scalar(inactive.where(AccountActivity.last_sign_in < reminder,
                                                         AccountActivity.last_sign_in >= cutoff)),
        "past_retention": db.session.scalar(inactive.where(AccountActivity.last_sign_in < cutoff)),
    }


@click.command("resume-retention")
@with_appcontext
def resume_retention():
    """Count profile résumés due a reminder or past the retention period. Prints counts only."""
    for key, value in retention_counts().items():
        click.echo(f"{key}={value}")
