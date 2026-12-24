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
        self.url = ORIGIN + "/probe"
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

    def test_unattempted_sources_require_a_valid_pause_or_explicit_manual_status(self):
        from live_visa_directory import requires_manual_check
        self.assertFalse(requires_manual_check({"id": "active"}))
        self.assertFalse(requires_manual_check({"status": "manual"}))
        self.assertTrue(requires_manual_check({"monitoring": "manual"}))
        for reason, until in (("HTTP 403", None), ("HTTP 503", 2000000000)):
            item = dict(origin_hold=dict(reason=reason, until=until), status="manual", monitoring_reason=reason)
            self.assertTrue(requires_manual_check(item))
            with self.assertRaises(AssertionError):
                requires_manual_check(dict(item, status="ok"))
            with self.assertRaises(AssertionError):
                requires_manual_check(dict(item, origin_hold=dict(reason=reason, until=-1)))

    def test_cacheable_probe_is_not_accepted(self):
        with self.assertRaisesRegex(AssertionError, "Probe response can be cached"):
            self.probe([FakeResponse(cache_control="public, max-age=300"), FakeResponse()])


if __name__ == "__main__":
    unittest.main()


class SwitchoverTests(unittest.TestCase):
    """The #251 smoke saw ~50 s of 502s after the edition already matched."""

    def clock(self, step):
        state = {"now": 0.0}

        def clock():
            return state["now"]

        def sleep(seconds):
            state["now"] += seconds if step is None else step
        return clock, sleep, state

    def test_retries_gateway_errors_across_a_fifty_second_switchover(self):
        from live_visa_directory import request_with_retry
        clock, sleep, state = self.clock(None)
        statuses = iter([502] * 11 + [200])  # 11 x 5 s = 55 s of gateway errors
        response = request_with_retry(lambda: FakeResponse(next(statuses)), clock=clock, sleep=sleep)
        self.assertEqual(response.status, 200)
        self.assertEqual(state["now"], 55)

    def test_returns_last_transient_after_window_and_never_retries_real_errors(self):
        from live_visa_directory import request_with_retry
        clock, sleep, state = self.clock(None)
        self.assertEqual(request_with_retry(lambda: FakeResponse(503), clock=clock, sleep=sleep).status, 503)
        self.assertEqual(state["now"], 150)
        calls = []
        clock, sleep, state = self.clock(None)
        self.assertEqual(request_with_retry(lambda: calls.append(1) or FakeResponse(404),
                                            clock=clock, sleep=sleep).status, 404)
        self.assertEqual(len(calls), 1)
        clock, sleep, state = self.clock(None)
        with self.assertRaises(BrowserTimeout):
            request_with_retry(Mock(side_effect=BrowserTimeout("t")), clock=clock, sleep=sleep)

    def health(self, *uptimes):
        ctx = Mock()
        replies = []
        for uptime in uptimes:
            r = Mock(ok=uptime is not None)
            r.json.return_value = {"uptime_seconds": uptime} if uptime is not None else {}
            replies.append(r)
        ctx.request.get.side_effect = replies
        return ctx

    def test_waits_for_a_process_started_after_the_push(self):
        from live_visa_directory import wait_for_fresh_process
        clock, sleep, state = self.clock(None)
        state["now"] = 1000.0
        # Old process (started at 0), gateway gap, then a process started at 1025.
        ctx = self.health(1000.0, None, 5.0)
        self.assertTrue(wait_for_fresh_process(ctx, ORIGIN, 990.0, clock=clock, sleep=sleep))
        self.assertEqual(ctx.request.get.call_count, 3)

    def test_continues_with_warning_when_no_restart_happens(self):
        from live_visa_directory import wait_for_fresh_process, smoke_since
        clock, sleep, state = self.clock(None)
        state["now"] = 1000.0
        ctx = self.health(*([1000.0] * 50))
        self.assertFalse(wait_for_fresh_process(ctx, ORIGIN, 990.0, limit=60, clock=clock, sleep=sleep))
        with patch.dict("os.environ", {"VISA_SMOKE_SINCE": "2026-12-23T03:29:00+07:00"}):
            self.assertEqual(smoke_since(), 1797971340.0)
        with patch.dict("os.environ", {"VISA_SMOKE_SINCE": ""}):
            self.assertIsNone(smoke_since())
