"""Fan out one database version check to asynchronous browser connections."""
import asyncio
import logging
from contextlib import suppress

from a2wsgi import WSGIMiddleware

from werkzeug.http import parse_cookie

from routes.visitor_terms import RECEIPT, has_agreement
from utils.listing_version import listing_version


LOG = logging.getLogger("gunicorn.error.live-board")


class LiveBoard:
    def __init__(self, flask_app, worker_running=lambda: True):
        self.app = flask_app
        self.worker_running = worker_running
        # Keep ordinary requests independent of slow listing reads and draft
        # reservations. Two waiting writers still leave room to resume a checkout.
        self.http = WSGIMiddleware(flask_app, workers=2)
        self.listings = WSGIMiddleware(flask_app, workers=2)
        # Directory rebuilds serialize on the cache lock. A second waiting
        # tab must not occupy the worker that serves region pickers.
        self.countries = WSGIMiddleware(flask_app, workers=1)
        self.regions = WSGIMiddleware(flask_app, workers=1)
        self.checkouts = WSGIMiddleware(flask_app, workers=3)
        # Readiness still exercises the Flask route and its catalogue query.
        self.health = WSGIMiddleware(flask_app, workers=1)
        self.listeners = set()
        self.revision = None

    def read_revision(self):
        with self.app.app_context():
            return listing_version()

    def notify_listeners(self, revision):
        for inbox in self.listeners:
            if inbox.full():
                inbox.get_nowait()
            inbox.put_nowait(revision)

    async def watch(self):
        while self.worker_running():
            if self.listeners:
                try:
                    current = await asyncio.to_thread(self.read_revision)
                    if current != self.revision:
                        self.revision = current
                        self.notify_listeners(current)
                except Exception:
                    self.app.logger.exception("Public listing version unavailable")
                    await asyncio.sleep(5)
            await asyncio.sleep(1)
        # Wake open EventSource requests so Gunicorn can drain ordinary HTTP work.
        LOG.info("Listing stream shutdown: %d active subscriptions", len(self.listeners))
        self.notify_listeners(None)

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            await receive()
            task = asyncio.create_task(self.watch())
            await send({"type": "lifespan.startup.complete"})
            try:
                await receive()
            finally:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
            await send({"type": "lifespan.shutdown.complete"})
            LOG.info("Listing board ASGI shutdown complete")
        elif scope["type"] == "http" and scope["method"] in {"GET", "HEAD"} and scope["path"] == "/health":
            await self.health(scope, receive, send)
        elif (scope["type"] == "http" and scope["method"] in {"GET", "HEAD"}
              and (scope["path"] == "/api/jobs" or scope["path"].startswith("/api/jobs/"))):
            await self.listings(scope, receive, send)
        elif scope["type"] == "http" and scope["method"] in {"GET", "HEAD"} and scope["path"] == "/api/countries":
            await self.countries(scope, receive, send)
        elif scope["type"] == "http" and scope["method"] in {"GET", "HEAD"} and scope["path"] == "/api/regions":
            await self.regions(scope, receive, send)
        elif (scope["type"] == "http" and scope["method"] == "POST"
              and scope["path"].startswith("/api/placements/") and scope["path"].endswith("/checkout")):
            await self.checkouts(scope, receive, send)
        elif scope["type"] == "http" and scope["path"] == "/api/listing-events" and scope["method"] == "GET":
            cookie = dict(scope.get("headers", [])).get(b"cookie", b"").decode("latin1")
            if has_agreement(self.app, parse_cookie(cookie).get(RECEIPT)):
                await self.subscribe(scope, receive, send)
            else:
                await send({"type": "http.response.start", "status": 428, "headers": [
                    (b"content-type", b"application/json"), (b"cache-control", b"private, no-store"),
                    (b"link", b'</terms>; rel="terms-of-service"')]})
                await send({"type": "http.response.body", "body": b'{"terms":"/terms"}'})
        else:
            await self.http(scope, receive, send)

    async def subscribe(self, scope, receive, send):
        headers = [(b"content-type", b"text/event-stream"), (b"cache-control", b"no-store, no-transform"),
                   (b"x-accel-buffering", b"no")]
        origin = dict(scope["headers"]).get(b"origin", b"")
        if origin and origin.decode("latin1") in self.app.config["CORS_ORIGINS"]:
            headers.extend([(b"access-control-allow-origin", origin), (b"access-control-allow-credentials", b"true"),
                            (b"vary", b"Origin, Cookie")])
        await send({"type": "http.response.start", "status": 200, "headers": headers})
        await send({"type": "http.response.body", "body": b"retry: 3000\n: connected\n\n", "more_body": True})
        inbox = asyncio.Queue(maxsize=1)
        self.listeners.add(inbox)
        if self.revision is not None:
            inbox.put_nowait(self.revision)

        async def write_events():
            while self.worker_running():
                try:
                    revision = await asyncio.wait_for(inbox.get(), timeout=15)
                    if revision is None:
                        break
                    frame = f"id: {revision}\ndata: {revision}\n\n".encode()
                except asyncio.TimeoutError:
                    frame = b": keep-alive\n\n"
                await send({"type": "http.response.body", "body": frame, "more_body": True})
            await send({"type": "http.response.body", "body": b"", "more_body": False})

        async def disconnected():
            while (await receive())["type"] != "http.disconnect":
                pass

        tasks = [asyncio.create_task(write_events()), asyncio.create_task(disconnected())]
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            self.listeners.discard(inbox)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
