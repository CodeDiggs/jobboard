"""Launch settings for how applicants reach an employer's application."""
from flask import current_app, has_request_context, request

from utils.countries import country_code
from utils.source_policy import CATALOG

# Applying through iJobBoard needs a job seeker account with a résumé on file.
ACCOUNT_RESUME = "account_resume"

# Job seeker signup opens without these places until a lawyer reviews résumé storage there
# (John, December 23, 2026): the EU, the other EEA countries under the same GDPR rules,
# the United Kingdom and Vietnam. Visitors there browse and apply on the publisher's site.
SIGNUP_CLOSED = frozenset({
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT",
    "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",  # European Union
    "IS", "LI", "NO",  # EEA
    "GB",  # United Kingdom
    "VN",
})


_HEADER_SEEN = set()


def visitor_country():
    """Two-letter country from the hosting edge. Absent when the edge does not send it."""
    if not has_request_context():
        return ""
    country = request.headers.get("CF-IPCountry", "").strip().upper()
    # Whether the edge sends the header is unverified. Log the first request with and without it in
    # each process, so the server logs show it. No country value or visitor detail is logged.
    # WARNING, not INFO: production has no logging setup, so the app logger drops INFO lines.
    state = "present" if country and country not in ("XX", "T1") else "missing"
    if state not in _HEADER_SEEN:
        _HEADER_SEEN.add(state)
        current_app.logger.warning("Visitor country header %s on a request to %s.", state, request.path)
    return country


def applicant_signup_closed():
    return visitor_country() in SIGNUP_CLOSED


def residence_closed(code):
    """The applicant's own statement of residence. It holds when the edge sends no country."""
    return code in SIGNUP_CLOSED


def stated_residence(user_id):
    """The country a job seeker told us they live in, or None for accounts made before we asked."""
    from extensions import db
    from models import AccountResidence
    record = db.session.get(AccountResidence, user_id)
    return record.country if record else None


def applying_refusal(user_id):
    """Why a job seeker can't apply through iJobBoard right now, as (status, code, message), or None."""
    residence = stated_residence(user_id)
    if applicant_signup_closed() or residence_closed(residence):
        return 403, "region_unavailable", "Applications through iJobBoard are not available in your country yet."
    if residence is None:
        return 412, "residence_required", "Choose the country where you live."
    return None


def publisher_only(country):
    return current_app.config["JAPAN_PUBLISHER_APPLICATIONS_ONLY"] and country_code(country) == "JP"


def checkout_held_countries():
    """Countries where job listings can be drafted but not bought yet. Sponsor banners are never held."""
    return ["JP"] if current_app.config["JAPAN_PUBLISHER_APPLICATIONS_ONLY"] else []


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
    return (gate_source(source) and not applicant_signup_closed()
            and not any(publisher_only(country) for country in countries))


def gate_source(source):
    return (bool(source) and CATALOG.get(source, {}).get("apply_gate") == ACCOUNT_RESUME
            and not current_app.config.get("PUBLIC_PREVIEW"))
