"""Retention approved by John: profile résumés 24 months without a sign-in (December 21, 2026),
and application copies held for employers 12 months after the listing ends (December 23, 2026).

Profile résumés are only counted here. utils/email_reminders.py emails the notice the privacy notice
promises and deletes a résumé only after it, once outbound email is configured. Application copies
need no reminder, so ``--delete-applications`` removes those past their period.
"""
import time

import click
from flask.cli import with_appcontext

from extensions import db
from models import AccountActivity, ApplicantResume, JobApplication, Placement

RETENTION_MONTHS = 24
APPLICATION_MONTHS = 12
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
        "applications_past_retention": db.session.scalar(db.select(db.func.count()).select_from(JobApplication)
                                                         .where(expired_applications(now))),
    }


def expired_applications(now):
    """Application copies whose listing ended more than 12 months ago."""
    ended = db.select(Placement.id).where(Placement.ends_at.is_not(None),
                                         Placement.ends_at < now - APPLICATION_MONTHS * MONTH)
    return JobApplication.placement_id.in_(ended)


@click.command("resume-retention")
@click.option("--delete-applications", is_flag=True,
              help="Delete application copies held 12 months after their listing ended.")
@with_appcontext
def resume_retention(delete_applications):
    """Count résumés and application copies past their retention period. Prints counts only."""
    now = int(time.time())
    if delete_applications:
        deleted = db.session.execute(db.delete(JobApplication).where(expired_applications(now))).rowcount
        db.session.commit()
        click.echo(f"applications_deleted={deleted}")
    for key, value in retention_counts(now).items():
        click.echo(f"{key}={value}")
