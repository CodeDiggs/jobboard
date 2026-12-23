"""A private translation service, so the website never runs the translation model itself.

The website's 512 MB instance cannot hold its own ~300 MB process and a ~205 MiB translation child
at once (IJB-SRE-0207, 0212). Run on its own Render private service, this wraps the same
``utils.offline_translation`` child the website uses today: a memory failure here restarts only this
service, and readers see original titles meanwhile.

* Only callers with the shared token are served. The service is reachable only on Render's private
  network, and without a configured token it refuses every request.
* Requests are capped at MAX_REQUEST_BYTES and MAX_FIELDS, and one child runs at a time; a second
  request gets 503 at once instead of queueing.
* The child keeps its own limits (address space, CPU time) and WORK_SECONDS wall time. Lines it
  finished before a timeout are still returned.

Start: gunicorn -w 1 -b 0.0.0.0:$PORT 'translation_service:create_service()'
"""
import hmac
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

from flask import Flask, Response, abort, request

from utils.site_language import LANGUAGES

BACKEND = Path(__file__).resolve().parent
MAX_REQUEST_BYTES = 256 * 1024
MAX_FIELDS = 64
WORK_SECONDS = 30


def create_service(token=None, store=None, run=subprocess.run):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_BYTES
    token = os.environ.get("TRANSLATION_SERVICE_TOKEN", "") if token is None else token
    store = store or os.environ.get("JOBBOARD_TRANSLATION_MODEL_DIR") or str(Path(tempfile.gettempdir()) / "ijoboard-translation-v1")
    busy = threading.Lock()

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/translate")
    def translate():
        expected = f"Bearer {token}".encode()
        if not token or not hmac.compare_digest(request.headers.get("Authorization", "").encode(), expected):
            abort(403)
        body = request.get_data(cache=False)  # Werkzeug enforces MAX_CONTENT_LENGTH, also when chunked.
        try:
            payload = json.loads(body)
            fields, target = payload["fields"], payload["target"]
            if not (isinstance(fields, list) and 0 < len(fields) <= MAX_FIELDS and target in LANGUAGES):
                raise ValueError
        except (ValueError, TypeError, KeyError):
            abort(400)
        if not busy.acquire(blocking=False):
            return Response(status=503, headers={"Retry-After": "5"})
        try:
            try:
                result = run([sys.executable, "-m", "utils.offline_translation", store], cwd=BACKEND,
                             env={**os.environ, "MALLOC_ARENA_MAX": "1", "PYTHONDONTWRITEBYTECODE": "1"},
                             input=body, stdout=subprocess.PIPE, timeout=WORK_SECONDS, check=False)
                output = result.stdout
                if result.returncode:
                    app.logger.warning("Translation child exited with status %d", result.returncode)
            except subprocess.TimeoutExpired as error:
                output = error.stdout or b""
                app.logger.warning("Translation child reached its time budget")
        finally:
            busy.release()
        return Response(output, mimetype="application/x-ndjson")

    return app
