"""Exercise the operator's public billing check against hosted plans response shapes."""
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import Mock, patch

from scripts.check_billing_release import check


class BillingReleaseTests(unittest.TestCase):
    def setUp(self):
        self.offers = [
            dict(id=plan_id, name=plan_id, amount=cents, days=days, currency="USD")
            for plan_id, cents, days in [
                ("standard", 2900, 30), ("featured", 5900, 30),
                ("spotlight", 9900, 30), ("sponsor", 4900, 7),
            ]
        ]

    def run_release_check(self, offers, checkout_only=False):
        response = Mock(status_code=200, headers={"Allow": "OPTIONS, POST"})
        response.json.side_effect = [
            {"status": "ok"},
            {"language": "en", "edition": "fixture", "challenge": "fixture"},
            {"checkout_ready": True, "checkout_mode": "live", "public_preview": False,
             "billing_portal_ready": not checkout_only, "plans": offers},
        ]
        with patch("scripts.check_billing_release.requests.Session") as session, redirect_stdout(StringIO()):
            session.return_value.__enter__.return_value.request.return_value = response
            return check("https://board.example", "live", checkout_only)

    def test_published_offers_can_be_reordered(self):
        self.assertTrue(self.run_release_check(list(reversed(self.offers))))

    def test_missing_or_duplicate_published_offer_fails(self):
        for offers in ([], self.offers[1:], self.offers + [self.offers[0]]):
            with self.subTest(count=len(offers)), self.assertRaisesRegex(ValueError, "Expected one standard"):
                self.run_release_check(offers)

    def test_wrong_price_currency_or_duration_fails_in_both_stages(self):
        for index, override in [(0, {"amount": 29000}), (1, {"currency": "CAD"}), (3, {"days": 30})]:
            for checkout_only in (False, True):
                offers = self.offers.copy()
                offers[index] = {**offers[index], **override}
                with self.subTest(override=override, checkout_only=checkout_only):
                    with self.assertRaisesRegex(ValueError, "to cost USD"):
                        self.run_release_check(offers, checkout_only=checkout_only)
