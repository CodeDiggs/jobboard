import asyncio
import json
import os
import sqlite3
import tempfile
import time
import unittest
from contextlib import closing
from pathlib import Path
from threading import Event
from unittest.mock import AsyncMock, patch

from cryptography.fernet import Fernet
from sqlalchemy import event
from sqlalchemy.exc import OperationalError

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import Job, SourcePublication, SourceRefresh, VisitorAgreement
from render_app import create_web_app
from routes.visitor_terms import RECEIPT
from utils.live_board import LiveBoard
from utils.source_policy import CATALOG
from utils.preview_catalog import build_catalog


class RenderTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.database = "sqlite:///" + str(directory / "jobboard.db")
        self.env = {"DATABASE_URL": self.database, "JOBBOARD_ENV": "production",
                    "JWT_SECRET_KEY": Fernet.generate_key().decode(), "RESUME_ENCRYPTION_KEY": Fernet.generate_key().decode(),
                    "PUBLIC_APP_URL": "", "RENDER_EXTERNAL_URL": "https://assigned.example"}
        self.enterContext(patch.dict(os.environ, self.env))
        self.frontend = directory / "dist"
        (self.frontend / "assets").mkdir(parents=True)
        (self.frontend / "index.html").write_text('<html lang="en" data-auto-language=""><main>Job Board</main></html>')
        (self.frontend / "assets/app-test.js").write_text("export {}")
        self.enterContext(patch("render_app.FRONTEND", self.frontend))

    def test_draft_route_measurement(self):
        # Temporary isolated integration with Growth #251 at c960291f.
        # The only backend delta is the following patch against main fcf4693d.
        import hashlib
        import shutil
        import subprocess
        import sys
        root = Path(__file__).resolve().parents[2]
        patch_data = """--- a/backend/routes/job_routes.py
+++ b/backend/routes/job_routes.py
@@ -23,6 +23,19 @@
 from utils.locations import COUNTRY_REGIONS, JAPAN_GROUPS, region_terms
 
 job_bp = Blueprint("job", __name__)
+
+
+@job_bp.post("/campaigns/hanoi_jobs/<placement>/<event>")
+def hanoi_campaign_event(placement, event):
+    if placement not in {"page", "group", "dav-alumni", "test-page", "test-group", "test-dav-alumni"}:
+        abort(404)
+    if event not in {"vacancy_view", "employer_click"}:
+        abort(404)
+    if request.headers.get("X-iJobBoard-Event") != "1" or request.headers.get("Sec-Fetch-Site", "same-origin") != "same-origin":
+        abort(403)
+    # Render timestamps the line. Only the two allowlisted labels enter the campaign log.
+    print(f"jobseeker_campaign hanoi_jobs {placement} {event}", flush=True)
+    return "", 204
 
 
 def visible_jobs(*, indexed_demo=False):
@@ -174,7 +187,11 @@
     job = db.session.scalar(visible_jobs().where(Job.id == job_id))
     if job is None:
         abort(404)
-    result = job.to_dict(editions=source_editions())
+    country = location_country(request.args.get("country"))
+    result = job.to_dict(country=country, editions=source_editions())
+    if country and result["country"].casefold() != country.casefold():
+        abort(404)
+    result["country_code"] = country_code(result["country"])
     translate_listings([result], request.args.get("lang"))
     return jsonify(result)
 
"""
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            shutil.copytree(root / "backend", work / "backend",
                            ignore=shutil.ignore_patterns("__pycache__", ".venv", "instance"))
            for asset in ("docs", "jobboard-frontend"):
                (work / asset).symlink_to(root / asset, target_is_directory=True)
            subprocess.run(["git", "apply", "-"], input=patch_data, text=True, cwd=work, check=True)
            target = work / "backend/routes/job_routes.py"
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
            self.assertEqual(digest, "08fa14ace89933b930c5cba95a2e7e099cfdd72ed28e4cab53635dc24512f94d")
            print("Growth shared route SHA-256", digest, flush=True)
            env = dict(os.environ, PYTHONPATH=str(work / "backend") + os.pathsep + str(work / "backend/tests"))
            subprocess.run([sys.executable, "-B", "-m", "unittest", "-v",
                            "test_render_hosting.RenderTests.test_large_country_pages_match_existing_cards_and_skip_filtered_searches",
                            "test_marketplace.MarketplaceTests.test_first_checkout_during_repeat_publication_skips_unchanged_jobs"],
                           cwd=work, env=env, check=True)
            subprocess.run([sys.executable, "-B", "docs/site-reliability/rehearse_listing_route.py", "--repeats"],
                           cwd=work, env=env, check=True)

    def test_web_api_and_storage_share_one_origin_and_survive_restart(self):
        app = create_web_app()
        client = agreed_client(app)
        self.assertEqual(app.config["PUBLIC_APP_URL"], self.env["RENDER_EXTERNAL_URL"])
        self.assertEqual(app.config["JWT_SECRET_KEY"], self.env["JWT_SECRET_KEY"])
        with client.get("/") as home:
            self.assertEqual(home.status_code, 200)
            self.assertTrue(home.cache_control.no_cache)
        with client.get("/assets/app-test.js") as bundle:
            self.assertEqual(bundle.status_code, 200)
            self.assertTrue(bundle.cache_control.immutable)
        self.assertEqual(client.get("/health").json["status"], "ok")
        self.assertEqual(len(client.get("/api/plans").json["plans"]), 4)
        self.assertEqual(client.get("/jobboard.db").status_code, 404)
        with app.app_context():
            db.session.add(Job(title="Persistent position", country="USA", region="New Jersey"))
            db.session.commit()
            db.engine.dispose()
        again = agreed_client(create_web_app())
        self.assertEqual(again.get("/api/jobs?country=US&page=1").json["total"], 1)

    @unittest.skipIf(sqlite3.sqlite_version_info < (3, 35), "SQLite lacks materialized CTEs")
    def test_large_country_pages_match_existing_cards_and_skip_filtered_searches(self):
        app = create_web_app()
        client = agreed_client(app)
        with app.app_context():
            engine = db.engine
        with closing(sqlite3.connect(engine.url.database)) as catalog, catalog:
            catalog.executescript("""
                WITH RECURSIVE ids(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM ids WHERE n<16383)
                INSERT INTO job(id,title,country,region,description)
                    SELECT n, 'Role '||n, 'Sweden', 'North', 'Private to detail' FROM ids;
                INSERT INTO job_deadline(job_id,expires_at) VALUES (16381,1);
                INSERT INTO job_origin(job_id,source,external_id,active)
                    VALUES (16382,'platsbanken','old',0),(16383,'unapproved-fixture','hidden',1);
                INSERT INTO job(id,title,country,region,apply_url) VALUES
                    (16385,'Also in Sweden','Germany','West',NULL),
                    (16386,'Software Engineer','Japan','Tokyo','https://example.com/apply'),
                    (16387,'Notice','Guadeloupe','East',NULL);
                INSERT INTO job_place(job_id,country,region) VALUES
                    (16385,'SE','North'),(16385,'Sweden','South'),(16386,'SE','North'),(3,'SE','West');
                INSERT INTO user(id,email,password,role) VALUES (1,'fixture@example.invalid','unused','employer');
                INSERT INTO placement(id,owner_id,job_id,plan,amount,days,status,title,company,description,created_at,attempt)
                    VALUES ('a',1,2,'featured',5900,30,'active','Role 2','Fixture','Detail',1,1),
                           ('b',1,3,'spotlight',9900,30,'active','Role 3','Fixture','Detail',1,1);
                INSERT INTO job_support_fact(job_id,kind) VALUES (2,'sponsored'),(2,'housing-offered');
            """)
        plans = []

        def trace(conn, cursor, sql, params, context, many):
            if "page_ids AS MATERIALIZED" in sql:
                plans.append(sql)

        event.listen(engine, "before_cursor_execute", trace)
        self.addCleanup(event.remove, engine, "before_cursor_execute", trace)
        url = "/api/jobs?country=SE&page_size=5"
        self.assertEqual(client.get(url).json["total"], 16381)
        self.assertFalse(plans)
        with closing(sqlite3.connect(engine.url.database)) as catalog, catalog:
            catalog.execute("INSERT INTO job(id,title,country,region) VALUES (16384,'Alias','SE','East')")
        for suffix in ("", "&page=2", "&page=99999"):
            with patch("routes.job_routes._large_market", return_value=False):
                expected = client.get(url + suffix).json
            actual = client.get(url + suffix).json
            self.assertEqual(actual, expected)
            self.assertEqual(actual["total"], 16382)
            if not suffix:
                self.assertEqual([row["id"] for row in actual["jobs"]], [3, 2, 16385, 16384, 16380])
                self.assertEqual(actual["jobs"][2]["country"], "Sweden")
                self.assertNotIn("description", actual["jobs"][0])
        self.assertEqual(len(plans), 3)
        with patch("routes.job_routes._large_market", side_effect=AssertionError("unexpected size probe")):
            self.assertEqual(client.get(url + "&region=West").json["total"], 1)
            self.assertEqual(client.get(url + "&visa=sponsored&housing=offered").json["total"], 1)
            self.assertEqual(client.get("/api/jobs?country=GP&page=1").json["total"], 1)
            self.assertEqual(client.get("/api/jobs?page_size=1").status_code, 200)
        self.assertEqual(client.get(url + "&page=0").status_code, 400)
        self.assertEqual(app.test_client().get(url).status_code, 428)

    def test_fresh_visitor_can_accept_while_catalog_writer_holds_lock(self):
        app = create_web_app()
        returning = agreed_client(app)
        fresh = app.test_client()
        with app.app_context():
            db.session.add(Job(title="Open position", country="USA", region="New Jersey"))
            db.session.commit()
            catalog = db.engine.url.database

        with closing(sqlite3.connect(catalog)) as writer:
            writer.execute("BEGIN IMMEDIATE")
            self.assertEqual(returning.get("/health").json["status"], "ok")
            listing = returning.get("/api/jobs?country=US&page=1").json["jobs"][0]
            self.assertEqual(fresh.get("/").status_code, 303)
            terms = fresh.get("/terms?format=json&lang=en").json
            decision = {"decision": "accept", "agree": True, "lang": "en",
                        "edition": terms["edition"], "challenge": terms["challenge"]}
            self.assertEqual(fresh.post("/agreement", json=decision).status_code, 200)
            self.assertTrue(fresh.get("/agreement/status").json["accepted"])
            self.assertEqual(fresh.get("/").status_code, 200)
            self.assertEqual(fresh.get(f"/api/jobs/{listing['id']}").json["title"], listing["title"])
            self.assertEqual(fresh.post("/agreement", json=decision).status_code, 200)
        with create_web_app().app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 2)

    def test_existing_receipts_survive_cutover_replay_and_rollback_writes(self):
        legacy = create_app({"JOBBOARD_ENV": "development", "SQLALCHEMY_DATABASE_URI": self.database,
                             "JWT_SECRET_KEY": self.env["JWT_SECRET_KEY"]})
        original = agreed_client(legacy)
        with legacy.app_context():
            row = db.session.scalars(db.select(VisitorAgreement)).one()
            original_id, original_time = row.id, row.accepted_at

        current = create_web_app()
        returning = current.test_client()
        returning.set_cookie(RECEIPT, original.get_cookie(RECEIPT).value)
        self.assertTrue(returning.get("/agreement/status").json["accepted"])
        agreed_client(current)
        agreed_client(legacy)  # Another choice recorded by the previous release.
        with create_web_app().app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 3)
            self.assertEqual(db.session.get(VisitorAgreement, original_id).accepted_at, original_time)
        with legacy.app_context():
            self.assertEqual(db.session.query(VisitorAgreement).count(), 2)

    def test_unavailable_receipt_store_keeps_fresh_visitor_gated(self):
        app = create_web_app()
        fresh = app.test_client()
        terms = fresh.get("/terms?format=json&lang=en").json
        data = {"decision": "accept", "agree": True, "lang": "en",
                "edition": terms["edition"], "challenge": terms["challenge"]}
        with app.app_context(), db.engines["agreements"].begin() as storage:
            storage.exec_driver_sql("ALTER TABLE visitor_agreement RENAME TO unavailable")
        failure = fresh.post("/agreement", json=data)
        self.assertEqual(failure.status_code, 503)
        self.assertIsNone(fresh.get_cookie(RECEIPT))
        self.assertEqual(fresh.get("/api/jobs").status_code, 428)
        with app.app_context(), db.engines["agreements"].begin() as storage:
            storage.exec_driver_sql("ALTER TABLE unavailable RENAME TO visitor_agreement")
        self.assertEqual(fresh.post("/agreement", json=data).status_code, 200)

    def test_first_visit_uses_reader_country_and_supported_browser_languages(self):
        client = agreed_client(create_web_app())
        cases = [
            ("VN", "en-US", "vi"), ("JP", "vi-VN", "ja"), ("CZ", "en", "cs"), ("MY", "ja", "ms"),
            ("TW", "zh,en;q=0.8", "zh-Hant"), ("HK", "ja", "zh-Hant"), ("CN", "en", "zh-Hans"),
            ("SG", "zh-Hant,ms;q=0.8", "zh-Hant"), ("CA", "ja,fr-CA;q=0.9,en;q=0.7", "fr"),
            ("CH", "ja", "de"), ("BR", "pt,vi;q=0.8", "vi"), ("XX", "zh-MO", "zh-Hant"),
            ("T1", "zz-ZZ", "en"), ("", "de", "de"), ("VN", "en,vi;q=0", "en"),
        ]
        for country, accepted, expected in cases:
            with self.subTest(country=country, accepted=accepted):
                response = client.get("/?country=MY", headers={"CF-IPCountry": country, "Accept-Language": accepted})
                self.assertEqual(response.headers["Content-Language"], expected)
                self.assertIn(f'lang="{expected}" data-auto-language="{expected}"', response.get_data(as_text=True))
                self.assertTrue(response.cache_control.private and response.cache_control.no_store)
                self.assertTrue({"Cookie", "Accept-Language", "CF-IPCountry"}.issubset(response.vary))
                self.assertNotIn("Set-Cookie", response.headers)
        client.set_cookie("ijoboard.language", "zh-Hant")
        manual = client.get("/?country=MY", headers={"CF-IPCountry": "VN", "Accept-Language": "en"})
        self.assertEqual(manual.headers["Content-Language"], "zh-Hant")
        self.assertIn('lang="zh-Hant" data-auto-language="vi"', manual.get_data(as_text=True))

    def test_dependent_health_and_required_host_secrets(self):
        client = agreed_client(create_web_app())
        with patch.object(db.session, "execute", side_effect=OperationalError(None, None, Exception())):
            self.assertEqual(client.get("/health").status_code, 503)
        with patch.object(db.session, "scalars", side_effect=OperationalError(None, None, Exception())):
            busy = client.get("/api/banners")
            self.assertEqual(busy.status_code, 503)
            self.assertEqual(busy.headers["Retry-After"], "10")
        for key, value in (("JWT_SECRET_KEY", ""), ("RESUME_ENCRYPTION_KEY", "invalid"),
                           ("DATABASE_URL", "sqlite:///relative.db")):
            with self.subTest(key=key), patch.dict(os.environ, {key: value}), self.assertRaises(RuntimeError):
                create_web_app()

    def test_waiting_checkouts_leave_ordinary_requests_and_resume_available(self):
        waiting = [Event(), Event()]
        release = Event()

        def app(environ, start_response):
            path = environ["PATH_INFO"]
            for i, started in enumerate(waiting):
                if path == f"/api/placements/{i}/checkout":
                    started.set()
                    release.wait(5)
            start_response("200 OK", [])
            return [b"ok"]

        async def exercise():
            server = LiveBoard(app)

            async def request(path, method="POST"):
                scope = {"type": "http", "path": path, "method": method, "headers": [],
                         "http_version": "1.1", "query_string": b""}
                send = AsyncMock()
                await server(scope, AsyncMock(), send)
                self.assertEqual(send.await_args_list[0].args[0]["status"], 200)

            tasks = [asyncio.create_task(request(f"/api/placements/{i}/checkout")) for i in range(2)]
            try:
                for started in waiting:
                    self.assertTrue(await asyncio.to_thread(started.wait, 2))
                ordinary = asyncio.gather(request("/agreement"), request("/api/plans", "GET"),
                                          request("/api/placements/saved/checkout"))
                await asyncio.wait_for(ordinary, 2)
            finally:
                release.set()
                await asyncio.gather(*tasks)

        asyncio.run(exercise())

    def test_worker_shutdown_finishes_current_and_late_listing_streams(self):
        app = create_web_app()
        receipt = agreed_client(app).get_cookie(RECEIPT)
        scope = {"type": "http", "path": "/api/listing-events", "method": "GET",
                 "headers": [(b"cookie", f"{RECEIPT}={receipt.value}".encode())]}

        async def exercise():
            running = Event()
            running.set()
            server = LiveBoard(app, worker_running=running.is_set)
            server.revision = "fixture-version"
            frames = [[], [], []]
            received = [asyncio.Event() for _ in frames]

            async def stream(index):
                async def send(message):
                    frames[index].append(message)
                    if b"data: fixture-version" in message.get("body", b""):
                        received[index].set()

                await server(scope, asyncio.Event().wait, send)

            subscribers = [asyncio.create_task(stream(i)) for i in range(2)]
            try:
                await asyncio.wait_for(asyncio.gather(received[0].wait(), received[1].wait()), 2)
                running.clear()
                await server.watch()
                await asyncio.wait_for(asyncio.gather(*subscribers), 2)
                await asyncio.wait_for(stream(2), 2)
            finally:
                for task in subscribers:
                    task.cancel()
                await asyncio.gather(*subscribers, return_exceptions=True)
            for messages in frames:
                self.assertEqual(messages[0]["status"], 200)
                self.assertIn(b"retry: 3000", messages[1]["body"])
                self.assertEqual(messages[-1], {"type": "http.response.body", "body": b"", "more_body": False})
            self.assertFalse(server.listeners)
            self.assertFalse(received[2].is_set())

        asyncio.run(exercise())

    def test_busy_listing_and_directory_requests_leave_billing_navigation_and_health_available(self):
        app = create_web_app()
        cookie = agreed_client(app).get_cookie(RECEIPT)
        headers = [(b"cookie", f"{RECEIPT}={cookie.value}".encode())]
        with app.app_context():
            vacancy = Job(title="Open position", country="USA", region="New Jersey")
            db.session.add(vacancy)
            db.session.commit()
            detail = f"/api/jobs/{vacancy.id}"

        async def exercise():
            server = LiveBoard(app)
            loop = asyncio.get_running_loop()
            entered = asyncio.Queue()
            release = Event()
            original = app.wsgi_app

            def busy(environ, start_response):
                path = environ["PATH_INFO"]
                if path in {"/api/jobs", detail, "/api/countries", "/api/regions", "/api/banners"}:
                    loop.call_soon_threadsafe(entered.put_nowait, path)
                    release.wait(10)
                return original(environ, start_response)

            app.wsgi_app = busy

            async def request(path, method="GET"):
                queries = {"/api/jobs": b"page=1", "/api/countries": b"view=directory", "/api/regions": b"country=US"}
                scope = {"type": "http", "method": method, "path": path, "http_version": "1.1",
                         "query_string": queries.get(path, b""), "headers": headers if method == "GET" else []}
                send = AsyncMock()
                await server(scope, AsyncMock(), send)
                messages = [call.args[0] for call in send.await_args_list]
                return messages[0]["status"], b"".join(m.get("body", b"") for m in messages[1:])

            queued = [asyncio.create_task(request(path)) for path in ("/api/jobs", detail) * 2]
            try:
                for _ in range(2):
                    await asyncio.wait_for(entered.get(), 2)
                status, body = await asyncio.wait_for(request("/"), 2)
                self.assertEqual(status, 200)
                self.assertIn(b"Job Board", body)

                # Two tabs revalidating the directory must leave the region picker
                # available, even while the first country count is still blocked.
                queued.append(asyncio.create_task(request("/api/countries")))
                self.assertEqual(await asyncio.wait_for(entered.get(), 2), "/api/countries")
                queued.append(asyncio.create_task(request("/api/countries")))
                queued.append(asyncio.create_task(request("/api/regions")))
                self.assertEqual(await asyncio.wait_for(entered.get(), 2), "/api/regions")
                plans, webhook, home = await asyncio.wait_for(asyncio.gather(
                    request("/api/plans"), request("/api/billing/webhook", "OPTIONS"), request("/")), 2)
                self.assertEqual((plans[0], webhook[0], home[0]), (200, 200, 200))
                self.assertEqual(len(json.loads(plans[1])["plans"]), 4)

                # Fill the remaining ordinary workers while the catalogue reads are still busy.
                queued.extend(asyncio.create_task(request("/api/banners")) for _ in range(2))
                for _ in range(2):
                    self.assertEqual(await asyncio.wait_for(entered.get(), 2), "/api/banners")
                status, body = await asyncio.wait_for(request("/health"), 2)
                self.assertEqual((status, json.loads(body)["status"]), (200, "ok"))
                with patch.object(db.session, "execute", side_effect=OperationalError(None, None, Exception())):
                    status, body = await asyncio.wait_for(request("/health"), 2)
                    self.assertEqual((status, json.loads(body)["status"]), (503, "unavailable"))
            finally:
                release.set()
                responses = await asyncio.gather(*queued)
            self.assertTrue(all(status == 200 for status, _ in responses))

        asyncio.run(exercise())

    def test_free_build_packages_only_public_jobs_and_refuses_private_requests(self):
        catalog = self.frontend.parent / "public-build" / "catalog.db"
        def rows(source, publish_progress=None):
            self.assertEqual(CATALOG[source]["access"], "open")
            if source == "usajobs":
                return [{"id": "public-us", "title": "Open US position", "country": "USA", "region": "New York",
                         "apply_url": "https://www.usajobs.gov/job/123456789"}]
            return [{"id": "public-1", "title": "Open position", "country": "Japan", "region": "Tokyo"}]
        with patch("utils.import_jobs.source_rows", side_effect=rows), \
                patch("utils.import_jobs.read_edition", side_effect=lambda source: (int(time.time()), rows(source))):
            build_catalog(catalog)
        with patch("utils.preview_catalog.refresh_due"), self.assertRaises(RuntimeError):
            build_catalog(catalog)
        with patch("render_app.CATALOG_FILE", catalog), patch.dict(os.environ, {
                "JOBBOARD_PUBLIC_PREVIEW": "true", "JWT_SECRET_KEY": "", "RESUME_ENCRYPTION_KEY": "",
                "DATABASE_URL": "sqlite:////unused/private.db"}):
            client = agreed_client(create_web_app())
            self.assertTrue(client.get("/health").json["public_preview"])
            self.assertTrue(client.get("/api/plans").json["public_preview"])
            self.assertFalse(client.get("/api/plans").json["checkout_ready"])
            self.assertEqual(client.get("/api/jobs?country=JP&page=1").json["total"],
                             sum(s["access"] == "open" and not s.get("publisher_check_paused")
                                 for k, s in CATALOG.items() if k != "usajobs"))
            us = client.get("/api/jobs?country=US&page=1").json["jobs"][0]
            detail = client.get(f"/api/jobs/{us['id']}").json
            self.assertEqual(detail["application_method"], "publisher")
            self.assertEqual(detail["apply_url"], "https://www.usajobs.gov/job/123456789")
            self.assertEqual(client.get("/api/banners").json, [])
            for path in ("/api/profile", "/api/me/resume", "/api/placements"):
                self.assertEqual(client.get(path).status_code, 503)
            for path in ("/api/register", "/api/placements", "/api/billing/webhook", "/api/jobs/1/applications"):
                self.assertEqual(client.post(path).status_code, 503)
            self.assertEqual(client.put("/api/me/resume").status_code, 503)

    def test_shutdown_rolls_back_withdrawals_and_replacement_can_publish(self):
        from sqlalchemy import event
        from models import JobOrigin, ListingRevision
        from utils.import_jobs import RefreshStopped, publish_snapshot

        app = create_web_app()
        running = Event()
        running.set()
        app.extensions["refresh_worker_running"] = running.is_set
        rows = [dict(id=str(i), title="Older edition", country="Sweden", region="Stockholm") for i in range(252)]
        newer = [dict(rows[0], title="New edition")]
        with app.app_context():
            self.assertTrue(publish_snapshot("platsbanken", rows, 1))
            withdrawals = []

            @event.listens_for(db.engine, "after_cursor_execute")
            def stop_during_withdrawals(conn, cursor, sql, params, context, many):
                if sql.lower().startswith("update job_origin set active="):
                    withdrawals.append(cursor.rowcount)
                    running.clear()

            with self.assertRaises(RefreshStopped):
                publish_snapshot("platsbanken", newer, 2)
            self.assertEqual(withdrawals, [250])
            with patch("utils.import_jobs._claim_refresh") as claim, self.assertRaises(RefreshStopped):
                publish_snapshot("platsbanken", newer, 3)
            claim.assert_not_called()
            self.assertEqual(db.session.query(JobOrigin).filter_by(active=True).count(), len(rows))
            self.assertEqual(db.session.query(Job).filter_by(title="Older edition").count(), len(rows))
            self.assertEqual(db.session.get(SourceRefresh, "platsbanken").started_ns, 1)
            self.assertEqual(db.session.get(ListingRevision, 1).version, 1)
        with create_web_app().app_context():
            self.assertTrue(publish_snapshot("platsbanken", newer, 2))
            self.assertEqual(db.session.query(JobOrigin).filter_by(active=True).one().job.title, "New edition")
            self.assertEqual(db.session.get(ListingRevision, 1).version, 2)

    @unittest.skipUnless(os.name == "posix", "Render uses POSIX file locking")
    def test_indexed_publisher_retry_deadline_survives_worker_restart(self):
        from utils import hosted_refresh
        from utils.feed_common import PublisherRateLimit
        from utils.import_jobs import publish_snapshot

        app = create_app({"SQLALCHEMY_DATABASE_URI": self.database})
        sources = {key: CATALOG[key] for key in ("eucareers", "dfatsg")}
        old = {"id": "test", "country": "Belgium", "region": "Brussels", "title": "Policy officer",
               "apply_url": "https://eu-careers.europa.eu/jobs_en"}
        with app.app_context():
            publish_snapshot("eucareers", [old], 1)
            deadline_file = Path(db.engine.url.database).with_suffix(".eucareers-retry-at")
        limit = PublisherRateLimit("eu-careers.europa.eu", "7200")

        def collect(source):
            if source == "eucareers":
                raise limit
            return []

        with patch.object(hosted_refresh, "CATALOG", sources), patch("utils.import_jobs.source_rows", side_effect=collect) as fetch:
            with self.assertLogs(app.logger, level="WARNING") as messages:
                hosted_refresh.refresh_due(app, retry_after={})
            self.assertIn("Publisher delayed eucareers", " ".join(messages.output))
            self.assertEqual(int(deadline_file.read_text()), limit.retry_at)
            self.assertEqual([c.args[0] for c in fetch.call_args_list], ["dfatsg", "eucareers"])
            restarted = create_app({"SQLALCHEMY_DATABASE_URI": self.database})
            hosted_refresh.refresh_due(restarted, retry_after={})
            self.assertEqual(fetch.call_count, 2)
            with restarted.app_context():
                self.assertEqual(db.session.scalar(db.select(Job.title).where(Job.title == old["title"])), old["title"])
            deadline_file.write_text("1")
            fetch.side_effect = lambda source: [old]
            hosted_refresh.refresh_due(restarted, retry_after={})
            self.assertEqual(fetch.call_count, 3)
            self.assertEqual(fetch.call_args.args, ("eucareers",))

    @unittest.skipUnless(os.name == "posix", "Render uses POSIX file locking")
    def test_refresher_only_runs_due_open_sources_and_excludes_overlaps(self):
        import fcntl
        from utils.hosted_refresh import refresh_due
        app = create_app({"SQLALCHEMY_DATABASE_URI": self.database})
        with app.app_context():
            for key, source in CATALOG.items():
                if source["access"] == "open" and key not in {"jinji", "usajobs"}:
                    db.session.add(SourceRefresh(source=key, started_ns=time.time_ns()))
                    if source.get("import_version"):
                        db.session.add(SourcePublication(source=key, digest=source["import_version"]))
            db.session.commit()
            path = Path(db.engine.url.database).with_suffix(".refresh.lock")
        with patch("utils.hosted_refresh.refresh_source") as run:
            with path.open("a") as held:
                fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
                refresh_due(app)
                run.assert_not_called()
            refresh_due(app)
            self.assertEqual([c.args[0] for c in run.call_args_list], ["jinji", "usajobs", "werkennl"])
            with app.app_context():
                db.session.add(SourcePublication(source="werkennl", digest=CATALOG["werkennl"]["publication_version"]))
                two_hours_ago = time.time_ns() - 2 * 3600 * 1_000_000_000
                for key in ("jerseyjobs", "platsbanken", "euskadiope"):
                    db.session.get(SourceRefresh, key).started_ns = two_hours_ago
                db.session.commit()
            run.reset_mock()
            refresh_due(app)
            self.assertEqual([c.args[0] for c in run.call_args_list], ["jinji", "usajobs", "jerseyjobs"])
