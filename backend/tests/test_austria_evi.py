from contextlib import nullcontext
from datetime import datetime
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from utils import austria_evi as evi
from utils.feed_common import PublisherHTTPError

NOW = datetime(2026, 12, 26, 12, tzinfo=ZoneInfo("UTC")).timestamp()
OPEN = "<h2>Erfordernisse</h2><ul><li>Österreichische Staatsbürgerschaft oder unbeschränkter Zugang zum österreichischen Arbeitsmarkt</li></ul>"
AUSTRIANS = "<h2>Erfordernisse</h2><ul><li>Österreichische Staatsbürgerschaft</li></ul>"
EEA = ("<h2>Erfordernisse</h2><p>Die österreichische Staatsbürgerschaft oder die Staatsangehörigkeit eines anderen "
       "EU- bzw. EWR-Mitgliedstaates</p>")


def sitemap(*ids):
    return ('<?xml version="1.0" encoding="utf-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{evi.SITE}/b/jb/{i}</loc></url>" for i in ids) + "</urlset>")


def notice(title="Referent:in", closes="2026-12-30T23:59:59", requirements=OPEN, place="Linz",
           company="Bundesministerium für Inneres"):
    data = {"@context": "https://schema.org/", "@type": "JobPosting", "datePosted": "2026-12-11",
            "description": requirements, "hiringOrganization": {"@type": "Organization", "name": company},
            "jobLocation": {"@type": "Place", "address": place, "containedInPlace": {
                "@type": "Place", "address": {"@type": "PostalAddress", "addressCountry": "AT"}}},
            "title": title, "directApply": False, "validThrough": closes}
    site = {"@context": "https://schema.org", "@type": "WebSite", "name": "evi.gv.at"}
    return (f'<script type="application/ld+json">{json.dumps(site)}</script>'
            f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script><main>…</main>')


class AustriaEviTests(unittest.TestCase):
    def run_pages(self, pages):
        requested, pauses = [], []

        def fetch(url):
            requested.append(url)
            body = pages[url]
            if isinstance(body, Exception):
                raise body
            return nullcontext(SimpleNamespace(content=body.encode()))

        with patch("utils.austria_evi.time.time", return_value=NOW):
            rows = list(evi.fetch_austria_evi(fetch, pauses.append))
        return rows, requested, pauses

    def test_keeps_open_notices_that_admit_anyone_with_labour_market_access(self):
        base = evi.SITE + "/b/jb/"
        pages = {
            evi.SITEMAP: sitemap("bps-aaa", "bps-bbb", "bps-ccc", "bps-ddd", "bps-eee", "bps-aaa"),
            base + "bps-aaa": notice("System Engineer", place="1030 Wien, Erdbergstraße 192-196"),
            base + "bps-bbb": notice("Prüfer:in", requirements=AUSTRIANS),
            base + "bps-ccc": notice("Lehrling", requirements=EEA),
            base + "bps-ddd": notice("Psycholog:in", closes="2026-12-26T12:59:59"),
            base + "bps-eee": notice("Arzt", place="Vöcklabruck oder Linz oder St. Pölten, Graz"),
        }
        rows, requested, pauses = self.run_pages(pages)
        self.assertEqual(requested, [evi.SITEMAP] + [base + i for i in ("bps-aaa", "bps-bbb", "bps-ccc", "bps-ddd", "bps-eee")])
        self.assertEqual(pauses, [evi.PAUSE_SECONDS] * 5)
        self.assertEqual([(r["id"], r["title"], r["region"]) for r in rows],
                         [("bps-aaa", "System Engineer", "Wien"), ("bps-eee", "Arzt", "")])
        first = rows[0]
        self.assertEqual(first["country"], "Austria")
        self.assertEqual(first["company"], "Bundesministerium für Inneres")
        self.assertEqual(first["apply_url"], base + "bps-aaa")
        self.assertEqual(first["expires_at"], int(datetime(2026, 12, 30, 23, 59, 59, tzinfo=ZoneInfo("Europe/Vienna")).timestamp()))
        self.assertNotIn("Erfordernisse", first["description"])
        self.assertNotIn("support_facts", first)

    def test_withdrawn_notice_is_skipped_but_other_failures_keep_the_previous_listings(self):
        base = evi.SITE + "/b/jb/"
        gone = {evi.SITEMAP: sitemap("bps-aaa", "bps-bbb"), base + "bps-aaa": PublisherHTTPError("www.evi.gv.at", 404),
                base + "bps-bbb": notice()}
        rows, _, _ = self.run_pages(gone)
        self.assertEqual([r["id"] for r in rows], ["bps-bbb"])
        broken = dict(gone, **{base + "bps-aaa": PublisherHTTPError("www.evi.gv.at", 503)})
        with self.assertRaises(PublisherHTTPError):
            self.run_pages(broken)
        with self.assertRaises(ValueError):
            self.run_pages({evi.SITEMAP: sitemap()})
        with self.assertRaises(ValueError):
            self.run_pages({evi.SITEMAP: sitemap("bps-aaa"), base + "bps-aaa": "<main>no job data</main>"})

    def test_sitemap_accepts_only_job_notice_addresses(self):
        bad = sitemap("bps-aaa").replace("/b/jb/bps-aaa", "/b/pi/bps-aaa")
        with self.assertRaises(ValueError):
            evi.notice_urls(bad.encode())

    def test_federal_state_is_named_only_when_every_place_is_in_one_state(self):
        cases = {
            "Wien": "Wien", "Salzburg (Mitte IV)": "Salzburg", "Gruberstraße 63, 4021 Linz": "Oberösterreich",
            "Mühlgasse 67, 2500 Baden": "Niederösterreich", "Waidhofen/Ybbs": "Niederösterreich",
            "Bildungsregion Oststeiermark": "Steiermark", "PH Tirol, Pastorstraße 7, 6020 Innsbruck": "Tirol",
            "Bregenz, Dornbirn, Feldkirch oder Bludenz": "Vorarlberg",
            "Raum Oberösterreich, Salzburg, Tirol und Vorarlberg": "", "Stein": "", "Regierungsgebäude": "",
            "Graz, Leoben und Klagenfurt": "",
        }
        for text, state in cases.items():
            with self.subTest(text):
                self.assertEqual(evi.federal_state(text), state)
        self.assertEqual(evi.federal_state({"@type": "PostalAddress", "addressCountry": "AT"}), "")


if __name__ == "__main__":
    unittest.main()
