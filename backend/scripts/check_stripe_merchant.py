"""Read the Stripe account's charge and payout capabilities before a billing release."""
import argparse
import os
import sys
from datetime import datetime, timezone

import requests


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect", choices=("test", "live"), required=True, help="Expected key mode")
    parser.add_argument("--key-env", default="STRIPE_SECRET_KEY", metavar="NAME",
                        help="Environment variable holding the server key (default: STRIPE_SECRET_KEY)")
    parser.add_argument("--show-payout-schedule", action="store_true",
                        help="Also report the payout interval from the same read-only account lookup")
    args = parser.parse_args(argv)
    mode = args.expect
    print(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')}  expected_mode={mode}")

    key = os.environ.get(args.key_env, "")
    if not key.startswith((f"sk_{mode}_", f"rk_{mode}_")):
        print("Account unverified. The configured server key is missing or has the wrong mode.")
        return 2

    try:
        response = requests.get("https://api.stripe.com/v1/account", auth=(key, ""),
                                timeout=(5, 10), allow_redirects=False)
    except requests.RequestException:
        print("Account unverified. The Stripe account request did not complete.")
        return 2
    if response.status_code != 200:
        print(f"Account unverified. Stripe account lookup returned HTTP {response.status_code}.")
        return 2
    try:
        account = response.json()
    except ValueError:
        account = None
    account_id = account.get("id") if isinstance(account, dict) else None
    if not isinstance(account_id, str) or not account_id.startswith("acct_") or account.get("object") != "account":
        print("Account unverified. Stripe returned an unrecognized account response.")
        return 2

    expected_account = os.environ.get("STRIPE_EXPECTED_ACCOUNT_ID")
    if expected_account and account_id != expected_account:
        print("account_match=false  Account unverified. The credential belongs to a different account.")
        return 2
    print("account_match=" + ("true" if expected_account else "unchecked"))

    flags = {name: account.get(name) for name in ("charges_enabled", "payouts_enabled")}
    for name, value in flags.items():
        print(f"{name}={str(value).lower() if isinstance(value, bool) else 'unknown'}")
    if args.show_payout_schedule:
        try:
            interval = account["settings"]["payouts"]["schedule"]["interval"]
        except (KeyError, TypeError):
            interval = None
        if interval not in ("manual", "daily", "weekly", "monthly"):
            interval = "unknown"
        print(f"payout_schedule={interval}")
    if not all(isinstance(value, bool) for value in flags.values()):
        return 2
    return 0 if all(flags.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
