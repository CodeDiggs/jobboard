"""Check public employer billing readiness after a deploy. Records one synthetic guest agreement."""
import argparse
import sys
from datetime import datetime, timezone

import requests


# Published employer offers in #199, independent of the deployment's price overrides.
PUBLISHED_USD_OFFERS = {
    "standard": (2900, 30),
    "featured": (5900, 30),
    "spotlight": (9900, 30),
    "sponsor": (4900, 7),
}


def check_published_offers(offers):
    for plan_id, (amount, days) in PUBLISHED_USD_OFFERS.items():
        matches = [offer for offer in offers if offer["id"] == plan_id]
        if len(matches) != 1:
            raise ValueError(f"Expected one {plan_id} offer, found {len(matches)}")
        offer = matches[0]
        if (offer["currency"], offer["amount"], offer["days"]) != ("USD", amount, days):
            raise ValueError(f"Expected {plan_id} to cost USD {amount / 100:.2f} for {days} days")


def check(origin, expected_mode, checkout_only):
    origin = origin.rstrip("/")
    with requests.Session() as client:
        client.headers.update({"User-Agent": "iJobBoard billing release check", "Cache-Control": "no-cache"})

        def fetch(method, path, **kwargs):
            response = client.request(method, origin + path, timeout=(8, 15), allow_redirects=False, **kwargs)
            print(f"{method} {path}  HTTP {response.status_code}  request {response.headers.get('rndr-id', '-')}")
            if response.status_code != 200:
                raise ValueError(f"{method} {path} expected HTTP 200")
            return response

        # Check the provider route before starting the synthetic guest session.
        route = fetch("OPTIONS", "/api/billing/webhook")
        methods = {method.strip() for method in route.headers.get("Allow", "").upper().split(",")}
        if "POST" not in methods:
            raise ValueError("Webhook route does not advertise POST")
        if fetch("GET", "/health").json()["status"] != "ok":
            raise ValueError("Service health is unavailable")
        terms = fetch("GET", "/terms?format=json&lang=en").json()
        fetch("POST", "/agreement", json={"decision": "accept", "agree": True, "lang": "en",
                                         "edition": terms["edition"], "challenge": terms["challenge"]})
        fetch("GET", "/?view=employer")
        plans = fetch("GET", "/api/plans").json()
        print(f"checkout_ready={plans['checkout_ready']}  checkout_mode={plans['checkout_mode']}  "
              f"billing_portal_ready={plans['billing_portal_ready']}  public_preview={plans['public_preview']}")
        for plan in plans["plans"]:
            print(f"{plan['name']}  {plan['currency']} {plan['amount'] / 100:.2f}  {plan['days']} days")
        check_published_offers(plans["plans"])
        return (plans["checkout_ready"] is True and plans["checkout_mode"] == expected_mode
                and plans["public_preview"] is False and (checkout_only or plans["billing_portal_ready"] is True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect", choices=("test", "live"), required=True, help="Expected merchant configuration")
    parser.add_argument("--checkout-only", action="store_true", help="Report checkout readiness independently of the invoice portal")
    parser.add_argument("--origin", default="https://ijoboard.com", help="Board origin (defaults to production)")
    args = parser.parse_args()
    scope = "checkout" if args.checkout_only else "checkout and portal"
    print(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}  checking {args.origin}  expected {args.expect} {scope}")
    try:
        ready = check(args.origin, args.expect, args.checkout_only)
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        print(f"Billing release check failed: {error}", file=sys.stderr)
        return 1
    if not ready:
        print(f"Hosted billing is not configured for {args.expect} {scope}.", file=sys.stderr)
        return 1
    print(f"Published offers verified. Hosted flags match {args.expect} {scope}. "
          "Verify provider delivery in the merchant account.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
