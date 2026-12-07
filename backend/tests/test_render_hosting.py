import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.fernet import Fernet
from sqlalchemy.exc import OperationalError

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import Job, SourcePublication, SourceRefresh
from render_app import create_web_app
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
