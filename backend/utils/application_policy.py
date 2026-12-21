"""Launch settings for how applicants reach an employer's application."""
from flask import current_app

from utils.countries import country_code
from utils.source_policy import CATALOG

# Applying through iJobBoard needs a job seeker account with a résumé on file.
ACCOUNT_RESUME = "account_resume"


def publisher_only(country):
    return current_app.config["JAPAN_PUBLISHER_APPLICATIONS_ONLY"] and country_code(country) == "JP"


def checkout_hold(order):
    if order.plan != "sponsor" and publisher_only(order.country):
        return "Direct Japan listings can be saved as drafts while the Japan launch review is open."
    return None


def apply_gated(source, countries=()):
    """Whether an imported listing's application link is shown only to ready applicants.

    Sources opt in with ``"apply_gate": "account_resume"`` in listing_sources.json. Publishers
    awaiting written re-clearance, hosted widgets and directory referrals keep an open link.
    Japan stays publisher-only during its launch review, and the public preview has no accounts.
    """
    return (bool(source) and CATALOG.get(source, {}).get("apply_gate") == ACCOUNT_RESUME
            and not current_app.config.get("PUBLIC_PREVIEW")
            and not any(publisher_only(country) for country in countries))
