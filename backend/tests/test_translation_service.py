import json
import subprocess
import threading
import unittest
from unittest.mock import Mock, patch

import requests
from flask import Flask

from translation_service import MAX_FIELDS, MAX_REQUEST_BYTES, create_service
from utils import listing_translation as lt, memory_turns
from utils.memory_turns import MemoryTurns
from utils.translation_text import ListingField

FIELD = ["title", "Undersköterska till hemtjänsten", "sv"]


def body(fields=(FIELD,), target="vi"):
    return json.dumps({"fields": list(fields), "target": target, "pivots": {}})


class ServiceTests(unittest.TestCase):
    def service(self, token="s3cret", run=None):
        self.calls = []

        def fake(command, **kwargs):
            self.calls.append(kwargs["input"])
            return subprocess.CompletedProcess(command, 0, stdout=b'[0, "\\u0110i\\u1ec1u d\\u01b0\\u1ee1ng"]\n')
        return create_service(token=token, store="/tmp/none", run=run or fake).test_client()

    def post(self, client, data=None, token="s3cret"):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return client.post("/translate", data=body() if data is None else data, headers=headers,
                           content_type="application/json")

    def test_only_the_token_holder_is_served(self):
        client = self.service()
        self.assertEqual(self.post(client, token=None).status_code, 403)
        self.assertEqual(self.post(client, token="wrong").status_code, 403)
        answer = self.post(client)
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(json.loads(answer.data.splitlines()[0])[0], 0)
        self.assertEqual(self.calls, [body().encode()])  # the child gets the request as sent

    def test_without_a_configured_token_every_request_is_refused(self):
        client = self.service(token="")
        self.assertEqual(self.post(client, token="").status_code, 403)
        self.assertEqual(self.post(client, token=" ").status_code, 403)
        self.assertEqual(self.calls, [])

    def test_requests_are_bounded(self):
        client = self.service()
        self.assertEqual(self.post(client, data="x" * (MAX_REQUEST_BYTES + 1)).status_code, 413)
        self.assertEqual(self.post(client, data=body([FIELD] * (MAX_FIELDS + 1))).status_code, 400)
        self.assertEqual(self.post(client, data=body(target="xx")).status_code, 400)
        self.assertEqual(self.post(client, data=body(fields=())).status_code, 400)
        self.assertEqual(self.post(client, data="not json").status_code, 400)
        self.assertEqual(self.calls, [])

    def test_one_child_at_a_time_and_a_second_request_is_told_to_retry(self):
        running, release = threading.Event(), threading.Event()

        def slow(command, **kwargs):
            running.set()
            release.wait(5)
            return subprocess.CompletedProcess(command, 0, stdout=b"")
        client = self.service(run=slow)
        first = threading.Thread(target=lambda: self.post(client))
        first.start()
        running.wait(5)
        second = self.post(client)
        self.assertEqual((second.status_code, second.headers.get("Retry-After")), (503, "5"))
        release.set()
        first.join(5)

    def test_finished_lines_survive_a_timeout(self):
        def late(command, **kwargs):
            raise subprocess.TimeoutExpired(command, kwargs["timeout"], output=b'[0, "done"]\n')
        answer = self.post(self.service(run=late))
        self.assertEqual((answer.status_code, answer.data), (200, b'[0, "done"]\n'))


class WebsiteSideTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.config.update(LOCAL_TRANSLATION_ENABLED=True, TRANSLATION_SERVICE_URL="http://translate:10000",
                          TRANSLATION_SERVICE_TOKEN="s3cret")
        self.app = app
        context = app.app_context()
        context.push()
        self.addCleanup(context.pop)
        self.field = ListingField(*FIELD)

    def test_off_unless_both_address_and_token_are_set(self):
        self.assertEqual(lt.translation_service(), "http://translate:10000")
        self.app.config["TRANSLATION_SERVICE_TOKEN"] = ""
        self.assertIsNone(lt.translation_service())
        self.app.config.update(TRANSLATION_SERVICE_TOKEN="s3cret", TRANSLATION_SERVICE_URL="")
        self.assertIsNone(lt.translation_service())

    def test_batches_go_to_the_service_with_the_token(self):
        answer = Mock(status_code=200, content=b'[0, "\xc4\x90i\xe1\xbb\x81u d\xc6\xb0\xe1\xbb\xa1ng"]\n')
        with patch.object(lt.requests, "post", return_value=answer) as post, \
                patch.object(lt.subprocess, "run") as child:
            result = lt.run_local_fields([self.field], "vi", timeout=30)
        self.assertEqual(result, {self.field: "Điều dưỡng"})
        child.assert_not_called()
        self.assertEqual(post.call_args.args[0], "http://translate:10000/translate")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer s3cret")

    def test_a_down_or_busy_service_leaves_the_original(self):
        for failure in (requests.ConnectionError(), requests.Timeout()):
            with self.subTest(failure=type(failure).__name__), patch.object(lt.requests, "post", side_effect=failure):
                self.assertEqual(lt.run_local_fields([self.field], "vi", timeout=30), {})
        for status, content in ((503, b""), (500, b""), (200, b"x" * (lt.MAX_SERVICE_RESPONSE + 1))):
            with self.subTest(status=status), patch.object(lt.requests, "post", return_value=Mock(status_code=status, content=content)):
                self.assertEqual(lt.run_local_fields([self.field], "vi", timeout=30), {})

    def test_website_memory_checks_do_not_block_the_service(self):
        turns = MemoryTurns()
        with patch.object(memory_turns, "TURNS", turns), \
                patch.object(lt, "memory_available", return_value=False), \
                patch.object(lt, "run_local_fields", return_value={self.field: "Điều dưỡng"}) as remote:
            with turns.large_import("platsbanken"):
                self.assertEqual(lt.local_translations([self.field], "vi"), {self.field: "Điều dưỡng"})
        remote.assert_called_once()


if __name__ == "__main__":
    unittest.main()
