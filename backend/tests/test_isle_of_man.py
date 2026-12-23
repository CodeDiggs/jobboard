from contextlib import nullcontext
from datetime import datetime
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from utils import isle_of_man as iom


def card(job_id, title, closing, department="Manx Care", salary="£29,336 - £35,386 Per Annum"):
    return f"""
    <div tabindex="-1" class="card mb-7 job-card btnJobMore"><div class="card-body p-20">
      <div class="job-row__details"><a class="mb-15" href="/iomgovjobs/Job/JobDetail?JobId={job_id}">
        {title}</a></div>
      <p class="jobdetailsitem salary"><strong>Salary:</strong> {salary}</p>
      <p class="jobdetailsitem closingdate"><strong>Closing Date:</strong> {closing}</p>
      <p class="jobdetailsitem department"><strong>Department:</strong> {department}</p>
      <p class="jobdetailsitem location"><strong>Location:</strong> Nobles Hospital</p>
      <a class="job-card__link" href="/iomgovjobs/Job/JobDetail?JobId={job_id}">More..</a>
    </div></div>"""


def page(total, *cards):
    return f'<input type="hidden" id="totalMatchRecords" value="{total}">' + "".join(cards)


class IsleOfManTests(unittest.TestCase):
    def run_pages(self, pages, now=datetime(2026, 12, 23, 12, tzinfo=ZoneInfo("UTC"))):
        requested = []

        def fetch(url):
            requested.append(url)
            return nullcontext(SimpleNamespace(content=pages[len(requested) - 1].encode()))

        pauses = []
        with patch("utils.isle_of_man.time.time", return_value=now.timestamp()):
            rows = list(iom.fetch_isle_of_man(fetch, pauses.append))
        return rows, requested, pauses

    def test_reads_every_page_and_keeps_public_dated_openings(self):
        first = [card(i, f"Role {i}", "07/01/2027") for i in range(1, 13)]
        rows, requested, pauses = self.run_pages([
            page(15, *first),
            page(15, card(13, "Retail Assistant - Internal Only", "07/01/2027"),
                 card(14, "Registered Midwife Talent Pool", "31/12/2026"),
                 card(15, "Electrician", "22/12/2026", department="Department of Infrastructure")),
        ])
        self.assertEqual(requested, [f"{iom.CARDS}?Skip=0", f"{iom.CARDS}?Skip=12"])
        self.assertEqual(pauses, [iom.PAUSE_SECONDS])
        self.assertEqual([r["id"] for r in rows], [str(i) for i in range(1, 13)])
        row = rows[0]
        self.assertEqual(row["title"], "Role 1")
        self.assertEqual(row["company"], "Manx Care")
        self.assertEqual(row["country"], "Isle of Man")
        self.assertEqual(row["region"], "")
        self.assertEqual(row["salary_text"], "£29,336 - £35,386 Per Annum")
        self.assertEqual(row["apply_url"], f"{iom.SITE}/Job/JobDetail?JobId=1")
        # A closing date runs to the end of that day on the island.
        self.assertEqual(row["expires_at"], datetime(2027, 1, 8, tzinfo=ZoneInfo("Europe/Isle_of_Man")).timestamp())

    def test_rejects_unrecognized_or_shifting_lists(self):
        with self.assertRaisesRegex(ValueError, "Unrecognized"):
            self.run_pages(["<html>maintenance</html>"])
        with self.assertRaisesRegex(ValueError, "changed during"):
            self.run_pages([page(13, *[card(i, "Role", "07/01/2027") for i in range(12)]),
                            page(14, card(12, "Role", "07/01/2027"))])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.run_pages([page(13, *[card(i, "Role", "07/01/2027") for i in range(12)]), page(13)])
        with self.assertRaisesRegex(ValueError, "Invalid"):
            self.run_pages([page(1, card("x", "Role", "07/01/2027"))])

    def test_empty_list_is_allowed(self):
        self.assertEqual(self.run_pages([page(0)])[0], [])

    def test_source_is_open_and_apply_gated(self):
        import json
        from pathlib import Path
        sources = json.loads((Path(__file__).resolve().parents[1] / "data" / "listing_sources.json").read_text())
        entry = sources["iompublicservice"]
        self.assertEqual((entry["markets"], entry["access"], entry["apply_gate"]), (["IM"], "open", "account_resume"))
        self.assertIn("Open Government Licence", entry["credit"])


if __name__ == "__main__":
    unittest.main()
