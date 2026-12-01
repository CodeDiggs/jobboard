"""Collection and public-display permissions shared by importers and the API."""
import hashlib
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

CATALOG = json.loads((Path(__file__).resolve().parents[1] / "data/listing_sources.json").read_text())
BASE_FIELDS = {"id", "title", "country", "region", "locations", "apply_url", "expires_at"}
OPTIONAL_FIELDS = {"company", "salary_text", "salary", "currency", "description", "visa_type"}
PUBLIC_SCOPES = {"automated_collection", "local_storage", "commercial_public_display", "public_api_distribution"}


def grants():
    filename = os.environ.get("JOBBOARD_SOURCE_GRANTS")
    if not filename:
        return {}
    try:
        value = json.loads(Path(filename).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def authorized(source, approvals=None):
    policy = CATALOG.get(source)
    if not policy:
        return False
    if policy["access"] == "open":
        return True
    if policy["access"] != "agreement":
        return False
    grant = (grants() if approvals is None else approvals).get(source)
    if not isinstance(grant, dict) or not isinstance(grant.get("reference"), str) or not grant["reference"].strip():
        return False
    if not isinstance(grant.get("scopes"), list) or not all(s in grant["scopes"] for s in PUBLIC_SCOPES):
        return False
    fields = grant.get("fields")
    if not isinstance(fields, list) or not all(isinstance(f, str) for f in fields):
        return False
    if not BASE_FIELDS.issubset(fields) or not set(fields).issubset(BASE_FIELDS | OPTIONAL_FIELDS):
        return False
    markets = grant.get("markets")
    if not isinstance(markets, list) or not markets or not all(
        isinstance(c, str) and (c == "*" or (len(c) == 2 and c.isascii() and c.isupper() and c.isalpha())) for c in markets
    ):
        return False
    if grant.get("method") not in {"snapshot", "html", "sitemap", "api"}:
        return False
    until = grant.get("valid_through")
    if until is None:
        return True
    try:
        return date.fromisoformat(until) >= datetime.now(timezone.utc).date()
    except (TypeError, ValueError):
        return False


def grant_digest(source, approvals):
    return hashlib.sha256(json.dumps(approvals[source], sort_keys=True).encode()).hexdigest()


def market_sources(code, approvals):
    # Le Forem is served as its own CC BY-SA collection.
    opened, held, review = (["leforem"] if code == "BE" else []), [], []
    for source, policy in CATALOG.items():
        if code not in policy["markets"]:
            continue
        if policy["access"] == "website":
            opened.append(source)
        elif authorized(source, approvals) and (policy["access"] == "open" or
                any(market in approvals[source]["markets"] for market in (code, "*"))):
            opened.append(source)
        elif policy["access"] == "review":
            review.append(source)
        else:
            held.append(source)
    return opened, held, review


def require_permission(source, approvals=None):
    if not authorized(source, approvals):
        raise ValueError(f"{source} is disabled. See docs/source-coverage.md for the provider's access conditions.")


def require_html_permission(source):
    require_permission(source)
    if grants()[source].get("method") != "html":
        raise ValueError(f"{source} requires explicit permission to collect its HTML listings")


def attribution(source):
    item = CATALOG.get(source)
    if not item:
        return {}
    credit = item.get("credit", item["name"])
    if item["access"] == "agreement":
        credit = grants().get(source, {}).get("credit") or credit
    return {"source_name": item["name"], "source_url": item.get("site"),
            "credit": credit, "terms_url": item["terms"]}
