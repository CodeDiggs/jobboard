"""Outbound email through Zoho ZeptoMail (John chose it on Dec 23, 2026, IJB-MKT-0145).

Nothing is sent until ZEPTOMAIL_TOKEN is set in the environment. Messages carry no résumé or
applicant name; they point the employer back to the signed-in dashboard. Sending happens on a
short-lived background thread after the request's own commit, so a slow or failing mail service
never delays or breaks the action that triggered it. Failures are logged without addresses.
"""
import datetime
import threading

import requests
from flask import current_app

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


def send(to, subject, text, kind, wait=False):
    """Queue one plain-text email. Returns False without sending when no token is configured."""
    app = current_app._get_current_object()
    if not configured(app):
        return False
    message = {"from": {"address": app.config["MAIL_FROM"], "name": "iJobBoard"},
               "to": [{"email_address": {"address": to}}],
               "reply_to": [{"address": app.config["MAIL_REPLY_TO"]}],
               "subject": subject, "textbody": text}
    worker = threading.Thread(target=_deliver, args=(app, message, kind), daemon=True)
    worker.start()
    if wait:
        worker.join(TIMEOUT_SECONDS + 1)
    return True


FOOTER = ("iJobBoard · CodeDiggs LLC, PO Box 52, Bloomfield, NJ 07003\n"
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
