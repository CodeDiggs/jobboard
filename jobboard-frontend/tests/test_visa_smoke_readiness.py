"""Deterministic release-gate regression: no external requests or sleep."""
import unittest
from unittest.mock import Mock, patch
from xml.etree.ElementTree import ParseError

from playwright.sync_api import TimeoutError as BrowserTimeout

from live_visa_directory import EXPECTED_EDITION, wait_for_deployment

ORIGIN = "https://example.invalid"


class FakeResponse:
    def __init__(self, status=200, edition=EXPECTED_EDITION, body=None,
                 content_type="application/atom+xml", cache_control="no-store"):
        self.status = status
        self.ok = 200 <= status < 300
        self.headers = {"content-type": content_type, "cache-control": cache_control}
        if edition is not None:
            self.headers["x-visa-edition"] = edition
        self._body = body if body is not None else b'<feed xmlns="http://www.w3.org/2005/Atom"/>'

    def body(self):
        return self._body


class ReleaseReadinessTests(unittest.TestCase):
    def probe(self, responses, *, attempts=None):
        ctx = Mock()
        ctx.request.get.side_effect = responses
        with patch("live_visa_directory.time.sleep") as sleep:
            wait_for_deployment(ctx, ORIGIN, attempts=attempts or len(responses), interval=10)
        return ctx, sleep

    def test_recovers_gateway_errors_timeouts_and_stale_editions(self):
        responses = [FakeResponse(502), FakeResponse(503), FakeResponse(504),
                     BrowserTimeout("timeout"), FakeResponse(edition=None),
                     FakeResponse(edition="older"), FakeResponse(), FakeResponse(502),
                     FakeResponse(), FakeResponse()]
        ctx, sleep = self.probe(responses)
        self.assertEqual(ctx.request.get.call_count, 10)
        self.assertEqual(sleep.call_count, 9)
        urls = [args.args[0] for args in ctx.request.get.call_args_list]
        self.assertEqual(len(set(urls)), len(urls))
        self.assertTrue(all(url.startswith(ORIGIN + "/visa-updates.atom?__visa_probe=") for url in urls))

    def test_persistent_gateway_error_fails(self):
        with self.assertRaisesRegex(AssertionError, "readiness deadline exceeded: HTTP 502"):
            self.probe([FakeResponse(502)] * 3)

    def test_stale_or_missing_edition_fails(self):
        with self.assertRaisesRegex(AssertionError, "older or different visa edition"):
            self.probe([FakeResponse(edition=None), FakeResponse(edition="old")])

    def test_one_matching_response_is_not_enough(self):
        with self.assertRaisesRegex(AssertionError, "1/2 successful probes"):
            self.probe([FakeResponse(edition="old"), FakeResponse()])

    def test_unexpected_http_failure_fails_immediately(self):
        for status in (403, 404, 500):
            with self.subTest(status=status), self.assertRaisesRegex(AssertionError, f"Atom: HTTP {status}"):
                self.probe([FakeResponse(status), FakeResponse(), FakeResponse()])

    def test_corrupt_xml_fails_even_with_expected_edition(self):
        with self.assertRaises(ParseError):
            self.probe([FakeResponse(body=b"<broken"), FakeResponse(), FakeResponse()])

    def test_cacheable_probe_is_not_accepted(self):
        with self.assertRaisesRegex(AssertionError, "Probe response can be cached"):
            self.probe([FakeResponse(cache_control="public, max-age=300"), FakeResponse()])


if __name__ == "__main__":
    unittest.main()
