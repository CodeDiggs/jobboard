from contextlib import nullcontext
from datetime import datetime
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from utils import irish_hse as hse
from utils.feed_common import PublisherHTTPError

NOW = datetime(2026, 12, 23, 12, tzinfo=ZoneInfo("UTC")).timestamp()


def search(start, end, total, *slugs):
    items = "".join(
        f'<li class="hse-listing__item" data-testid="hse-listing__item"><article><h3>'
        f'<a class="hse-listing__link" data-testid="hse-listing__link" href="/jobs/job-search/{slug}/">{slug}</a>'
        f"</h3><p>County: Cork</p></article></li>" for slug in slugs)
    return (f'<h2 class="hse-heading-m" data-testid="hse-listing__title">Showing {start} to {end} of {total} results</h2>'
            f"<ul>{items}</ul>")


def detail(title, closing="29/12/2026  14:00:00", source="HSE", info="This job is in the HSE.",
           kind="Open to all", counties=("Waterford",)):
    rows = [("Reference", f"<p>REF1</p>"), ("Advertisement source", f"<p>{source}</p>"),
            ("Advertisement Type", f"<p>{kind}</p>"), ("Important Information", f"<p>{info}</p>"),
            ("County", "<ul>" + "".join(f"<li>{c}<!-- --> </li>" for c in counties) + "</ul>"),
            ("Closing date", f"<p>{closing}</p>")]
    body = "".join(f'<h2 class="hse-heading-m">{label}</h2>{value}' for label, value in rows)
    return f'<main><h1 data-testid="hse-page-title">{title}</h1>{body}</main>'


class IrishHseTests(unittest.TestCase):
    def run_pages(self, pages):
        requested, pauses = [], []

        def fetch(url):
            requested.append(url)
            body = pages[url]
            if isinstance(body, Exception):
                raise body
            return nullcontext(SimpleNamespace(content=body.encode()))

        with patch("utils.irish_hse.time.time", return_value=NOW):
            rows = list(hse.fetch_irish_hse(fetch, pauses.append))
        return rows, requested, pauses

    def test_reads_every_page_and_keeps_the_hse_open_current_adverts(self):
        pages = {
            hse.SEARCH + "?page=1": search(1, 2, 5, "staff-nurse-a1", "care-assistant-b2"),
            hse.SEARCH + "?page=2": search(3, 4, 5, "porter-c3", "chef-d4"),
            hse.SEARCH + "?page=3": search(5, 5, 5, "sho-urology-e5"),
            hse.SITE + "/jobs/job-search/staff-nurse-a1/": detail("Staff Nurse A1"),
            hse.SITE + "/jobs/job-search/care-assistant-b2/": detail("Care Assistant", source="Section 38"),
            hse.SITE + "/jobs/job-search/porter-c3/": detail("Porter", kind="Internal and Confined competition"),
            hse.SITE + "/jobs/job-search/chef-d4/": detail("Chef", closing="20/12/2026  12:00:00"),
            hse.SITE + "/jobs/job-search/sho-urology-e5/": detail("SHO Urology", counties=("Limerick", "Clare")),
        }
        rows, requested, pauses = self.run_pages(pages)
        self.assertEqual([row["id"] for row in rows], ["staff-nurse-a1", "sho-urology-e5"])
        self.assertEqual(rows[0], {
            "id": "staff-nurse-a1", "title": "Staff Nurse A1", "company": "Health Service Executive",
            "country": "Ireland", "region": "Waterford",
            "expires_at": int(datetime(2026, 12, 29, 14, tzinfo=ZoneInfo("Europe/Dublin")).timestamp()),
            "apply_url": hse.SITE + "/jobs/job-search/staff-nurse-a1/"})
        self.assertEqual(rows[1]["region"], "")
        self.assertEqual(len(requested), 8)
        self.assertEqual(pauses.count(hse.PAGE_PAUSE_SECONDS), 2)
        self.assertEqual(pauses.count(hse.DETAIL_PAUSE_SECONDS), 5)

    def test_any_failed_or_changing_page_stops_the_import(self):
        first = search(1, 1, 2, "staff-nurse-a1")
        nurse = detail("Staff Nurse")
        broken = [
            {hse.SEARCH + "?page=1": "<html>maintenance</html>"},
            {hse.SEARCH + "?page=1": first, hse.SITE + "/jobs/job-search/staff-nurse-a1/": nurse,
             hse.SEARCH + "?page=2": PublisherHTTPError("about.hse.ie", 503)},
            {hse.SEARCH + "?page=1": first, hse.SITE + "/jobs/job-search/staff-nurse-a1/": nurse,
             hse.SEARCH + "?page=2": search(2, 2, 3, "chef-d4")},
            {hse.SEARCH + "?page=1": search(1, 2, 2, "staff-nurse-a1")},
            {hse.SEARCH + "?page=1": first,
             hse.SITE + "/jobs/job-search/staff-nurse-a1/": PublisherHTTPError("about.hse.ie", 500)},
            {hse.SEARCH + "?page=1": search(1, 1, 1, "x").replace("/jobs/job-search/x/", "https://example.com/x/")},
        ]
        for pages in broken:
            with self.subTest(pages=list(pages)), self.assertRaises(ValueError):
                self.run_pages(pages)

    def test_withdrawn_advert_is_skipped(self):
        rows, _, _ = self.run_pages({
            hse.SEARCH + "?page=1": search(1, 2, 2, "gone-a1", "staff-nurse-b2"),
            hse.SITE + "/jobs/job-search/gone-a1/": PublisherHTTPError("about.hse.ie", 404),
            hse.SITE + "/jobs/job-search/staff-nurse-b2/": detail("Staff Nurse")})
        self.assertEqual([row["id"] for row in rows], ["staff-nurse-b2"])

    def test_source_is_open_gated_and_never_empty(self):
        sources = json.loads((Path(__file__).resolve().parents[1] / "data" / "listing_sources.json").read_text())
        entry = sources["irishhse"]
        self.assertEqual((entry["access"], entry["apply_gate"], entry["markets"]), ("open", "account_resume", ["IE"]))
        self.assertTrue(entry["publisher_apply"])
        self.assertNotIn("allow_empty", entry)
        self.assertGreaterEqual(entry["refresh_minutes"], 360)


if __name__ == "__main__":
    unittest.main()
