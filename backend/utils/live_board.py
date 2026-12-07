"""Fan out one database version check to asynchronous browser connections."""
import asyncio
from contextlib import suppress

from a2wsgi import WSGIMiddleware

from werkzeug.http import parse_cookie

from routes.visitor_terms import RECEIPT, has_agreement
from utils.listing_version import listing_version


class LiveBoard:
    def __init__(self, flask_app):
        self.app = flask_app
        self.http = WSGIMiddleware(flask_app, workers=4)
        self.listeners = set()
        self.revision = None

    def read_revision(self):
        with self.app.app_context():
            return listing_version()

    async def watch(self):
        while True:
            if self.listeners:
                try:
                    current = await asyncio.to_thread(self.read_revision)
                    if current != self.revision:
                        self.revision = current
                        for inbox in self.listeners:
                            if inbox.full():
                                inbox.get_nowait()
                            inbox.put_nowait(current)
                except Exception:
                    self.app.logger.exception("Public listing version unavailable")
                    await asyncio.sleep(5)
            await asyncio.sleep(1)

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
            while True:
                try:
                    revision = await asyncio.wait_for(inbox.get(), timeout=15)
                    frame = f"id: {revision}\ndata: {revision}\n\n".encode()
                except asyncio.TimeoutError:
                    frame = b": keep-alive\n\n"
                await send({"type": "http.response.body", "body": frame, "more_body": True})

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
