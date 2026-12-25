"""Scheduled emails: listing-ending reminders for employers and résumé deletion notices for job seekers.

Both wait for outbound email (ZEPTOMAIL_TOKEN). Without it nothing is sent and nothing is deleted.

* Employers get one reminder ENDING_NOTICE_DAYS before a paid listing leaves the board.
* Job seekers whose last sign-in is 24 months minus REMINDER_DAYS old get one notice that their profile
  résumé will be deleted (John, Dec 21-22, 2026: 24 months without a sign-in, with an email first).
  A résumé is deleted only after that notice went out, at least REMINDER_DAYS earlier, and the person
  still has not signed in. Accounts with no recorded sign-in predate tracking and are left alone.

A reminder is recorded only once the mail service accepted it, so a failed send is tried again on the next run.
"""
import time

import click
from flask import current_app
from flask.cli import with_appcontext

from extensions import db
from models import AccountActivity, ApplicantResume, EmailReminder, JobApplication, Placement, User
from utils import mailer
from utils.resume_retention import MONTH, REMINDER_DAYS, RETENTION_MONTHS

DAY = 86400
ENDING_NOTICE_DAYS = 3
START_DELAY = 15 * 60
INTERVAL = 3600


def _sent(kind, ref):
    return db.session.get(EmailReminder, (kind, ref)) is not None


def _record(kind, ref, now):
    db.session.add(EmailReminder(kind=kind, ref=ref, sent_at=now))
    db.session.commit()


def ending_due(now):
    return db.session.scalars(db.select(Placement).where(
        Placement.status == "active", Placement.starts_at <= now, Placement.ends_at > now,
        Placement.ends_at <= now + ENDING_NOTICE_DAYS * DAY).order_by(Placement.ends_at)).all()


def resume_due(now):
    """(user, last sign-in) pairs whose 30-day notice is due."""
    cutoff = now - RETENTION_MONTHS * MONTH
    return db.session.execute(db.select(User, AccountActivity.last_sign_in)
                              .join(ApplicantResume, ApplicantResume.owner_id == User.id)
                              .join(AccountActivity, AccountActivity.user_id == User.id)
                              .where(AccountActivity.last_sign_in <= cutoff + REMINDER_DAYS * DAY)
                              .order_by(AccountActivity.last_sign_in)).all()


def run_once(now=None, dry_run=False):
    """Send what is due and delete résumés whose notice period ran out. Returns counts, never addresses."""
    now = int(time.time()) if now is None else now
    counts = dict(ending_sent=0, resume_notices_sent=0, resumes_deleted=0, failed=0)
    if not mailer.configured():
        return counts
    for order in ending_due(now):
        if _sent("ending", order.id):
            continue
        owner = db.session.get(User, order.owner_id)
        if not owner or not owner.email or mailer.opted_out(owner.email, "listing ending reminder"):
            continue
        if dry_run:
            counts["ending_sent"] += 1
            continue
        received = db.session.scalar(db.select(db.func.count()).select_from(JobApplication)
                                     .where(JobApplication.placement_id == order.id))
        if mailer.ending_reminder(owner.email, order.title, order.ends_at, received):
            _record("ending", order.id, now)
            counts["ending_sent"] += 1
        else:
            counts["failed"] += 1
    if not current_app.config.get("RESUME_DELETION"):
        return counts
    for user, last_sign_in in resume_due(now):
        ref = f"{user.id}:{last_sign_in}"
        notice = db.session.get(EmailReminder, ("resume", ref))
        if notice is None:
            if dry_run:
                counts["resume_notices_sent"] += 1
            elif mailer.resume_deletion_notice(user.email, max(last_sign_in + RETENTION_MONTHS * MONTH, now + REMINDER_DAYS * DAY)):
                _record("resume", ref, now)
                counts["resume_notices_sent"] += 1
            else:
                counts["failed"] += 1
        elif now >= last_sign_in + RETENTION_MONTHS * MONTH and now >= notice.sent_at + REMINDER_DAYS * DAY:
            # Still no sign-in since the notice: the period and the 30 days' warning have both run out.
            if not dry_run:
                db.session.execute(db.delete(ApplicantResume).where(ApplicantResume.owner_id == user.id))
                db.session.commit()
            counts["resumes_deleted"] += 1
    return counts


def run_loop(app, sleep=time.sleep):
    sleep(START_DELAY)
    while True:
        try:
            with app.app_context():
                counts = run_once()
                if any(counts.values()):
                    app.logger.warning("Scheduled emails: %s", " ".join(f"{k}={v}" for k, v in counts.items()))
        except Exception as error:  # Never let a reminder failure touch the web process.
            app.logger.warning("Scheduled emails failed: %s", type(error).__name__)
        sleep(INTERVAL)


@click.command("send-reminders")
@click.option("--dry-run", is_flag=True, help="Count what would be sent or deleted, without doing it.")
@with_appcontext
def send_reminders(dry_run):
    """Send due listing-ending reminders and résumé deletion notices. Prints counts only."""
    for key, value in run_once(dry_run=dry_run).items():
        click.echo(f"{key}={value}")
