"""Outbound email through Zoho ZeptoMail (John chose it on Dec 23, 2026, IJB-MKT-0145).

Nothing is sent until ZEPTOMAIL_TOKEN is set in the environment. Messages carry no résumé or
applicant name; they point the employer back to the signed-in dashboard. Sending happens on a
short-lived background thread after the request's own commit, so a slow or failing mail service
never delays or breaks the action that triggered it. Failures are logged without addresses.
"""
import datetime
import threading

import click
import requests
from flask import current_app
from flask.cli import with_appcontext

TIMEOUT_SECONDS = 10


def configured(app=None):
    return bool((app or current_app).config.get("ZEPTOMAIL_TOKEN"))


def _post(url, token, message):
    response = requests.post(url, json=message, timeout=TIMEOUT_SECONDS,
                             headers={"Authorization": f"Zoho-enczapikey {token}", "Accept": "application/json"})
    response.raise_for_status()


def _deliver(app, message, kind):
    try:
        _post(app.config["ZEPTOMAIL_API_URL"], app.config["ZEPTOMAIL_TOKEN"], message)
    except Exception as error:  # noqa: BLE001 - a mail failure must never surface to the user's action
        app.logger.warning("Outbound %s email failed: %s", kind, type(error).__name__)


def _message(app, to, subject, text):
    return {"from": {"address": app.config["MAIL_FROM"], "name": "iJobBoard"},
            "to": [{"email_address": {"address": to}}],
            "reply_to": [{"address": app.config["MAIL_REPLY_TO"]}],
            "subject": subject, "textbody": text}


def opted_out(to, kind):
    """True when the address asked to stop this kind of email. Résumé deletion notices are always sent,
    because the privacy notice promises that email before a deletion."""
    if kind == "résumé deletion notice":
        return False
    from extensions import db
    from models import EmailOptOut
    return db.session.scalar(db.select(db.func.count()).select_from(EmailOptOut).where(
        db.func.lower(EmailOptOut.email) == to.strip().lower(), EmailOptOut.kind.in_(("alerts", "all")))) > 0


def send(to, subject, text, kind, wait=False):
    """Queue one plain-text email. Returns False without sending when no token is configured."""
    app = current_app._get_current_object()
    if not configured(app) or opted_out(to, kind):
        return False
    worker = threading.Thread(target=_deliver, args=(app, _message(app, to, subject, text), kind), daemon=True)
    worker.start()
    if wait:
        worker.join(TIMEOUT_SECONDS + 1)
    return True


def send_now(to, subject, text, kind):
    """Send one email in this thread and report whether the mail service accepted it.

    For scheduled reminders, which record a send only once it went out, so a failure is retried next run.
    """
    app = current_app._get_current_object()
    if not configured(app) or opted_out(to, kind):
        return False
    try:
        _post(app.config["ZEPTOMAIL_API_URL"], app.config["ZEPTOMAIL_TOKEN"], _message(app, to, subject, text))
        return True
    except Exception as error:  # noqa: BLE001 - reported without addresses, retried on the next run
        app.logger.warning("Outbound %s email failed: %s", kind, type(error).__name__)
        return False


ADDRESS = "iJobBoard · CodeDiggs LLC, PO Box 52, Bloomfield, NJ 07003"
FOOTER = (ADDRESS + "\n"
          "You get this email because you have a listing on iJobBoard. To stop application alerts, reply to this email.")


def _date(seconds):
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).strftime("%B %-d, %Y")


def application_alert(owner_email, title, applied_at, count, ends_at, wait=False):
    """Tell an employer a new application arrived. Leaves out the applicant's name and résumé."""
    plural = "application" if count == 1 else "applications"
    text = (f"Hello,\n\nSomeone applied to your listing \"{title}\" on iJobBoard on {_date(applied_at)}. "
            f"You now have {count} {plural} for this listing.\n\n"
            "To read the application and download the résumé, sign in at ijoboard.com/?view=employer "
            "and open Applicants under My placements.\n\n"
            f"Your listing runs until {_date(ends_at)}.\n\n{FOOTER}\n")
    return send(owner_email, f"New application for {title}", text, "application alert", wait=wait)


def ending_reminder(owner_email, title, ends_at, count):
    """Tell an employer their paid listing leaves the board soon. Sent once per placement."""
    plural = "application" if count == 1 else "applications"
    text = (f"Hello,\n\nYour listing \"{title}\" on iJobBoard ends on {_date(ends_at)}. "
            f"So far it has {count} {plural}.\n\n"
            "After that date it leaves the board and no one can apply. The applications you received stay "
            "under My placements for 12 months after the listing ends. To keep the job on the board, buy a new "
            "placement at ijoboard.com/?view=employer.\n\n"
            f"{ADDRESS}\nYou get this email because you have a listing on iJobBoard. "
            "To stop these reminders, reply to this email.\n")
    return send_now(owner_email, f"Your listing ends on {_date(ends_at)}: {title}", text, "listing ending reminder")


def resume_deletion_notice(seeker_email, deletes_on):
    """Tell a job seeker their profile résumé will be deleted after 24 months without a sign-in."""
    text = ("Hello,\n\nYou have not signed in to your iJobBoard account for almost two years. "
            f"As our privacy notice says, we will delete the résumé saved in your profile on {_date(deletes_on)}.\n\n"
            "To keep it, sign in at ijoboard.com/?view=account before then. Your account itself stays, "
            "and applications you already sent are not affected.\n\n"
            "You can also delete your résumé or your whole account yourself at any time.\n\n"
            f"{ADDRESS}\nYou get this email once, because you saved a résumé on iJobBoard.\n")
    return send_now(seeker_email, "Your iJobBoard résumé will be deleted on " + _date(deletes_on), text,
                    "résumé deletion notice")


@click.command("mail-opt-out")
@click.argument("email")
@click.option("--undo", is_flag=True, help="Start sending this address alerts again.")
@with_appcontext
def mail_opt_out(email, undo):
    """Stop application alerts and listing reminders to EMAIL, as asked by reply. Prints no other addresses."""
    import time
    from extensions import db
    from models import EmailOptOut
    address = email.strip().lower()
    row = db.session.get(EmailOptOut, (address, "alerts"))
    if undo:
        if row:
            db.session.delete(row)
    elif not row:
        db.session.add(EmailOptOut(email=address, kind="alerts", recorded_at=int(time.time())))
    db.session.commit()
    click.echo("opted_in" if undo else "opted_out")
