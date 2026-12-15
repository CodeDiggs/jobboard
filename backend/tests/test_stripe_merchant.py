import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import requests

from scripts.check_stripe_merchant import main


ACCOUNT = {"object": "account", "id": "acct_fixture", "charges_enabled": True, "payouts_enabled": True,
           "email": "private@example.invalid"}


class StripeMerchantCheckTests(unittest.TestCase):
    def run_check(self, *, key="rk_live_fixture", mode="live", expected_id="acct_fixture",
                  payload=ACCOUNT, status=200, transport_error=None, staged_key=None, show_schedule=False):
        calls = []

        def send(adapter, request, **kwargs):
            calls.append((request.method, request.url, request.body))
            if transport_error:
                raise transport_error
            response = requests.Response()
            response.request = request
            response.url = request.url
            response.status_code = status
            response._content = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            if status == 302:
                response.headers["Location"] = "https://redirect.example.invalid/"
            return response

        output = io.StringIO()
        env = {"STRIPE_SECRET_KEY": key, "STRIPE_EXPECTED_ACCOUNT_ID": expected_id}
        args = ["--expect", mode]
        if show_schedule:
            args.append("--show-payout-schedule")
        if staged_key is not None:
            env["STAGED_KEY_FIXTURE"] = staged_key
            args.extend(["--key-env", "STAGED_KEY_FIXTURE"])
        with patch.dict(os.environ, env), \
                patch.object(requests.adapters.HTTPAdapter, "send", autospec=True, side_effect=send), \
                redirect_stdout(output):
            result = main(args)
        message = output.getvalue()
        for private in ("acct_fixture", "acct_other", "private@example.invalid", "private provider message", key, staged_key):
            if private:
                self.assertNotIn(private, message)
        return result, message, calls

    def test_capabilities_and_optional_identity(self):
        for mode in ("test", "live"):
            for key_kind in ("sk", "rk"):
                with self.subTest(mode=mode, key_kind=key_kind):
                    result, output, calls = self.run_check(mode=mode, key=f"{key_kind}_{mode}_fixture")
                    self.assertEqual(result, 0)
                    self.assertIn("account_match=true\ncharges_enabled=true\npayouts_enabled=true", output)
                    self.assertEqual(calls, [("GET", "https://api.stripe.com/v1/account", None)])
        result, output, _ = self.run_check(expected_id="")
        self.assertEqual(result, 0)
        self.assertIn("account_match=unchecked", output)

    def test_optional_schedule_uses_the_same_account_read(self):
        for interval in ("manual", "daily", "weekly", "monthly"):
            with self.subTest(interval=interval):
                account = {**ACCOUNT, "settings": {"payouts": {"schedule": {"interval": interval}}}}
                result, output, calls = self.run_check(payload=account, show_schedule=True)
                self.assertEqual(result, 0)
                self.assertIn(f"payout_schedule={interval}\n", output)
                self.assertEqual(calls, [("GET", "https://api.stripe.com/v1/account", None)])
                self.assertNotIn("payout_schedule=", self.run_check(payload=account)[1])

    def test_missing_or_unrecognized_schedule_preserves_capability_results(self):
        for settings in (None, {}, {"payouts": None}, {"payouts": {"schedule": []}},
                         {"payouts": {"schedule": {"interval": "private provider message"}}}):
            with self.subTest(settings=settings):
                result, output, _ = self.run_check(payload={**ACCOUNT, "settings": settings}, show_schedule=True)
                self.assertEqual(result, 0)
                self.assertIn("payout_schedule=unknown\n", output)
        result, output, _ = self.run_check(payload={**ACCOUNT, "payouts_enabled": False}, show_schedule=True)
        self.assertEqual(result, 1)
        self.assertIn("payout_schedule=unknown\n", output)
        result, output, _ = self.run_check(expected_id="acct_other", show_schedule=True)
        self.assertEqual(result, 2)
        self.assertNotIn("payout_schedule=", output)

    def test_each_disabled_capability_is_reported(self):
        for flag in ("charges_enabled", "payouts_enabled"):
            with self.subTest(flag=flag):
                result, output, _ = self.run_check(payload={**ACCOUNT, flag: False})
                self.assertEqual(result, 1)
                self.assertIn(flag + "=false", output)

    def test_staged_key_is_independent_of_the_active_configuration(self):
        result, _, calls = self.run_check(key="sk_test_active", staged_key="rk_live_staged")
        self.assertEqual((result, len(calls)), (0, 1))
        result, _, calls = self.run_check(key="sk_live_active", staged_key="")
        self.assertEqual((result, calls), (2, []))

    def test_wrong_key_mode_stops_before_the_request(self):
        for key, mode in (("", "live"), ("pk_live_fixture", "live"), ("sk_test_fixture", "live"),
                          ("rk_live_fixture", "test")):
            with self.subTest(key=key, mode=mode):
                result, _, calls = self.run_check(key=key, mode=mode)
                self.assertEqual((result, calls), (2, []))

    def test_wrong_account_or_incomplete_response_is_unverified(self):
        result, output, _ = self.run_check(expected_id="acct_other")
        self.assertEqual(result, 2)
        self.assertIn("account_match=false", output)
        self.assertNotIn("charges_enabled=", output)
        for body in (None, [], b"invalid JSON", {**ACCOUNT, "object": "customer"}, {**ACCOUNT, "id": 123},
                     {"object": "account", "id": "acct_fixture"}, {**ACCOUNT, "payouts_enabled": "true"}):
            with self.subTest(body=body):
                self.assertEqual(self.run_check(payload=body)[0], 2)

    def test_redirects_provider_errors_and_timeouts_are_unverified(self):
        for status in (302, 401, 403, 429, 503):
            with self.subTest(status=status):
                result, output, calls = self.run_check(status=status, payload={"error": "private provider message"})
                self.assertEqual((result, len(calls)), (2, 1))
                self.assertIn(f"HTTP {status}", output)
        result, _, calls = self.run_check(transport_error=requests.Timeout("private provider message"))
        self.assertEqual((result, len(calls)), (2, 1))
