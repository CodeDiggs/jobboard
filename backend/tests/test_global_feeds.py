import io
import json
import os
import time
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch
from zoneinfo import ZoneInfo

from agreed_client import agreed_client
from app import create_app
from extensions import db
from models import Job, JobOrigin
from utils.approved_apis import fetch_hkcivil, fetch_reliefweb
from utils.import_jobs import publish_snapshot
from utils.jinji_feed import application_window, parse_notices
from utils.partner_feed import fetch_partner
from utils.public_datasets import fetch_czechia, fetch_taiwan
from utils.source_policy import BASE_FIELDS, CATALOG, PUBLIC_SCOPES, authorized
from utils.usajobs_feed import fetch_usajobs


def partner_job(ref, *places):
    return {"@type": "JobPosting", "identifier": str(ref), "title": "Instructor",
            "url": "https://example.invalid/job/" + str(ref), "description": "Publisher restricted full text",
            "jobLocation": [{"address": {"addressCountry": c, "addressRegion": r}} for c, r in places]}


def response(body):
    value = MagicMock()
    value.__enter__.return_value = value
    value.content, value.text = body.encode(), body
    return value


class PartnerTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        self.grants, self.feed = folder / "grants.json", folder / "jobs.json"
        self.enterContext(patch.dict(os.environ, {"JOBBOARD_SOURCE_GRANTS": str(self.grants)}))
        self.approval = {"reference": "test-only", "method": "snapshot", "scopes": sorted(PUBLIC_SCOPES), "fields": sorted(BASE_FIELDS),
                         "markets": ["US"], "snapshot_file": str(self.feed)}
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        self.client = agreed_client(self.app)

    def allow(self, source="indeed", **fields):
        self.grants.write_text(json.dumps({source: {**self.approval, **fields}}))

    def test_disabled_adapters_never_contact_providers(self):
        with patch("requests.Session.request", side_effect=AssertionError("unexpected network")):
            for source in ("gaijinpot", "jobsinjapan", "indeed", "nlx", "hellowork", "hkcivil", "reliefweb", "nav"):
                run = self.app.test_cli_runner().invoke(args=["refresh-jobs", source])
                self.assertNotEqual(run.exit_code, 0)
                self.assertIn("disabled", run.output)
            for key in ("hellowork", "nav"):
                self.allow(key)
                self.assertFalse(authorized(key))
            self.grants.write_text("{bad json")
            for fetch in (fetch_hkcivil, fetch_reliefweb):
                with self.assertRaises(ValueError):
                    list(fetch())
            self.allow(valid_through="2000-01-01")
            self.assertFalse(authorized("indeed"))
            self.allow(scopes=["commercial_public_display"])
            self.assertFalse(authorized("indeed"))

    def test_approved_geography_incomplete_transfers_revocation_and_expiry(self):
        self.allow()
        items = [partner_job(1, ("JP", "Tokyo"), ("US", "New Jersey")), partner_job(2, ("JP", "Osaka"))]
        self.feed.write_text(json.dumps({"@type": "ItemList", "numberOfItems": 2, "itemListElement": items}))
        run = self.app.test_cli_runner().invoke(args=["refresh-jobs", "indeed"])
        self.assertEqual(run.exit_code, 0, run.output)
        self.assertIn("Published 1 ", run.output)
        row, = self.client.get("/api/indeed/jobs").json
        self.assertEqual((row["country"], row["region"]), ("USA", "New Jersey"))
        self.assertNotIn("locations", row)
        self.assertIsNone(row["description"])
        self.feed.write_text(json.dumps({"@type": "ItemList", "numberOfItems": 2, "itemListElement": items[:1]}))
        self.assertNotEqual(self.app.test_cli_runner().invoke(args=["refresh-jobs", "indeed"]).exit_code, 0)
        self.assertEqual(self.client.get("/api/jobs").json, [row])
        self.allow(markets=["JP"])
        for state in ("changed", "expired", "removed"):
            if state == "expired":
                self.allow(valid_through="2000-01-01")
            if state == "removed":
                self.grants.unlink()
            self.assertEqual(self.client.get("/api/jobs/" + str(row["id"])).status_code, 404)
            self.assertEqual(self.client.get("/api/indeed/jobs").json, [])
            self.assertEqual(self.client.get("/api/aggregate/all?page=1").json["total"], 0)
            self.assertEqual(sum(x["count"] for x in self.client.get("/api/countries?counts=1").json), 0)

    def test_adding_a_grant_does_not_publish_historical_unapproved_data(self):
        with self.app.app_context():
            job = Job(title="Old cache", country="USA", region="")
            db.session.add(JobOrigin(job=job, source="indeed", external_id="a", active=True))
            db.session.commit()
        self.allow()
        self.assertEqual(self.client.get("/api/jobs").json, [])

    def test_sitemap_enforces_approved_host_prefix_robots_and_markup(self):
        self.allow(method="sitemap", sitemap_url="https://www.indeed.com/jobs.xml",
                   listing_prefix="https://www.indeed.com/approved/", request_interval_seconds=2)
        xml = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{}</loc></url></urlset>'
        link = "https://www.indeed.com/approved/10"
        robot = "User-agent: *\nAllow: /"
        schema = '<script type="application/ld+json">' + json.dumps(partner_job(10, ("US", "Ohio"))) + '</script>'
        with patch("utils.partner_feed.time.sleep"), patch("utils.partner_feed.fetch_response") as fetch:
            fetch.side_effect = [response(robot), response(xml.format(link)), response(schema)]
            self.assertEqual(list(fetch_partner("indeed"))[0]["apply_url"], link)
            fetch.side_effect = [response("User-agent: *\nDisallow: /approved/"), response(xml.format(link))]
            with self.assertRaisesRegex(ValueError, "robots"):
                list(fetch_partner("indeed"))
            fetch.side_effect = [response(robot), response(xml.format("https://example.invalid/job"))]
            with self.assertRaisesRegex(ValueError, "Unexpected"):
                list(fetch_partner("indeed"))

    def test_declined_hong_kong_terms_override_an_existing_grant(self):
        self.allow("hkcivil", method="api", markets=["HK"])
        hong_kong = {"common": [{"vacancies": [{"jobid": 17, "jobname": "Teacher", "deptnamejve": "Education",
                      "pubdate": "2020-01-01", "enddate": "2099-02-01 09:00:00"}]}, {"timestamp": "2026-11-30 12:00:00"}, {"language": "en"}]}
        # Model a publication made before the owner declined the terms.
        with patch.dict(CATALOG["hkcivil"], access="agreement"), self.app.app_context():
            with patch("utils.approved_apis.fetch_response") as net:
                net.return_value.__enter__.return_value.json.return_value = hong_kong
                rows = list(fetch_hkcivil())
            self.assertEqual(rows[0]["id"], "17")
            publish_snapshot("hkcivil", rows, 1)
            job, = self.client.get("/api/jobs?country=HK").json

        with patch("utils.approved_apis.fetch_response") as net:
            with self.assertRaisesRegex(ValueError, "hkcivil is disabled"):
                list(fetch_hkcivil())
            run = self.app.test_cli_runner().invoke(args=["refresh-jobs", "hkcivil"])
            self.assertNotEqual(run.exit_code, 0)
            self.assertIn("hkcivil is disabled", run.output)
            net.assert_not_called()
        self.assertEqual(self.client.get("/api/jobs?country=HK").json, [])
        self.assertEqual(self.client.get(f"/api/jobs/{job['id']}").status_code, 404)

    def test_documented_reliefweb_adapter_on_fixtures(self):
        self.allow("reliefweb", method="api", markets=["KE"], publisher_ids=[12])
        fields = {"title": "Analyst", "url": "https://reliefweb.int/job/12", "date": {"closing": "2099-02-01T12:00:00Z"},
                  "source": [{"id": 12, "name": "Example"}], "country": [{"iso3": "KEN"}]}
        records = [{"id": 1, "fields": fields}, {"id": 2, "fields": {**fields, "source": [{"id": 99, "name": "Outside scope"}]}}]
        with patch.dict(os.environ, {"RELIEFWEB_APPNAME": "fixture"}), patch("utils.approved_apis.fetch_response") as net:
            net.return_value.__enter__.return_value.json.return_value = {"count": 2, "totalCount": 2, "data": records}
            row, = fetch_reliefweb()
            self.assertEqual((row["id"], row["country"]), ("1", "Kenya"))


class OpenFeedTests(unittest.TestCase):
    def test_secondary_locations_match_pairs_and_deadlines_apply_between_imports(self):
        app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
        client = agreed_client(app)
        row = {"id": "1", "title": "Engineer", "country": "USA", "region": "Texas", "expires_at": int(time.time()) + 3600,
               "locations": [("Japan", "Tokyo"), ("Japan", "Osaka"), ("USA", "New Jersey")]}
        with app.app_context():
            publish_snapshot("usajobs", [row, dict(row, id="2", expires_at=1)], 1)
        result = client.get("/api/jobs?country=Japan&region=JP-13&page=1").json
        self.assertEqual((result["total"], result["jobs"][0]["region"]), (1, "Tokyo"))
        self.assertEqual(client.get("/api/jobs?country=USA&region=Tokyo&page=1").json["total"], 0)
        counts = {c["name"]: c["count"] for c in client.get("/api/countries?counts=1").json}
        self.assertEqual((counts["Japan"], counts["USA"]), (1, 1))
        job_id = result["jobs"][0]["id"]
        self.assertEqual(len(client.get(f"/api/jobs/{job_id}").json["locations"]), 4)
        with patch("routes.job_routes.time.time", return_value=row["expires_at"]):
            self.assertEqual(client.get(f"/api/jobs/{job_id}").status_code, 404)
            self.assertEqual(client.get("/api/jobs?page=1").json["total"], 0)
        with app.app_context():
            publish_snapshot("usajobs", [dict(row, locations=[], expires_at=None)], 2)
        self.assertEqual(client.get("/api/jobs?country=Japan&page=1").json["total"], 0)
        self.assertEqual(client.get("/api/jobs?country=USA&page=1").json["jobs"][0]["id"], job_id)

    def test_czech_publication_codes_anonymity_and_hourly_pay(self):
        template = {"portalId": 1, "referencniCislo": "X", "expirace": None,
                    "pozadovanaProfese": {"cs": "Mechanik"}, "mesicniMzdaOd": 180,
                    "zamestnavatel": {"nazev": "Private employer"}, "mistoVykonuPrace": {"adresaText": "Private address"}}
        cases = [("ano", "mesic"), ("anoeu", "hod"), ("anosp", "hod"), ("ne", "mesic"), ("other", "hod")]
        rows = [dict(template, portalId=i, zverejnovat={"id": "ZverejnovatVpm/" + mode},
                     typMzdy={"id": "TypMzdy/" + unit}) for i, (mode, unit) in enumerate(cases, 1)]
        rows[0].update(zamestnaneckaKarta=True, modraKarta=True, vyhodyVolnehoMista=[{"vyhoda": {"id": "VyhodyVolnehoMista/ubyt"}}])
        rows[1].update(zamestnaneckaKarta="false", modraKarta=False, vyhodyVolnehoMista=[{"vyhoda": {"id": "VyhodyVolnehoMista/jine"}}])
        with patch("utils.public_datasets.fetch_response") as net, patch("utils.public_datasets.czech_district_regions", return_value={}):
            net.return_value.__enter__.return_value.raw = io.BytesIO(json.dumps({"polozky": rows}).encode())
            jobs = list(fetch_czechia())
        self.assertEqual([j["id"] for j in jobs], ["1", "2", "3"])
        self.assertEqual([j["salary_text"] for j in jobs], ["From CZK 180 monthly", "From CZK 180 hourly", "From CZK 180 hourly"])
        self.assertEqual([job["support_facts"] for job in jobs], [["employee-card", "blue-card", "housing-offered"], [], []])
        self.assertNotIn("Private", json.dumps(jobs))

    def test_taiwan_salary_note_or_published_endpoint_survives_a_complete_import(self):
        notice = "依學經歷、證照核薪(每月經常性薪資達4萬元以上)"
        def posting(identifier, low, high, label):
            return {"OCCU_DESC": "行政專員", "URL_QUERY": f"https://job.taiwanjobs.gov.tw/x?HIRE_ID={identifier}",
                    "NT_L（薪資範圍下限）": low, "NT_U（薪資範圍上限）": high, "SALARYCD（核薪方式）": label}
        rows = [posting(1, "-", "-", notice), posting(2, "31000", "-", "月薪"),
                posting(3, "-", "-", "月薪"), posting(4, "31000", "31000", "月薪")]
        with patch("utils.public_datasets.fetch_response") as net:
            net.return_value.__enter__.return_value.json.return_value = rows
            pay = [row["salary_text"] for row in fetch_taiwan()]
        self.assertEqual(pay, [notice, "From TWD 31,000 月薪", None, "TWD 31,000 月薪"])

    def test_usajobs_terminal_page_and_incomplete_inventory(self):
        records = [{"usajobsControlNumber": n, "positionOpeningStatus": "Accepting applications", "positionTitle": "Teacher",
                    "positionOpenDate": "2020-01-01", "positionCloseDate": "2099-02-01"} for n in ("1", "2")]
        page = {"data": records[:1], "paging": {"metadata": {"totalCount": 2}, "next": "?continuationtoken=example"}}
        with patch("utils.usajobs_feed.fetch_response") as net:
            net.return_value.__enter__.return_value.json.side_effect = [page, {"data": records[1:]}]
            self.assertEqual([r["id"] for r in fetch_usajobs()], ["1", "2"])
            net.return_value.__enter__.return_value.json.side_effect = [page, {"data": []}]
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                list(fetch_usajobs())

    def test_japanese_tables_prefectures_rolling_windows_and_local_closings(self):
        now = datetime(2026, 11, 30, 17, 45, tzinfo=ZoneInfo("Asia/Tokyo"))
        deadline = "令和8年11月30日(月)18時まで"
        html = """<table><tr><th>採用機関</th><th>勤務地</th><th>公募内容</th><th>募集人数</th><th>応募受付期間</th></tr>
        <tr><td rowspan="2">省</td><td rowspan="2">東京都、北海道</td><td>A <a href="/a">※詳細</a></td><td>1</td><td>%s</td></tr>
        <tr><td>B <a href="/b">※詳細</a></td><td>2</td><td>随時</td></tr></table>""" % deadline
        rows = list(parse_notices(html, now))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["locations"], [("Japan", "Tokyo")])
        self.assertEqual(rows[0]["expires_at"], int(now.replace(hour=18, minute=0).timestamp()))
        self.assertFalse(application_window(deadline, now.replace(hour=19))[0])
        self.assertFalse(application_window("令和8年10月8日まで 令和9年1月18日から2月16日まで", now)[0])
        self.assertEqual(application_window("随時(詳細参照)", now), (True, None))
