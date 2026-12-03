from contextlib import nullcontext
from datetime import date, datetime
import unittest
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from utils.cayman_sagc import verify_deadline


class CaymanDeadlineTests(unittest.TestCase):
    def test_uses_earliest_summary_header_or_submission_date(self):
        card = BeautifulSoup("""
            <span data-lfr-editable-id="vacancyRequisitionID">2026123</span>
            <h3 data-lfr-editable-id="jobTitle">
                <a href="https://gov.ky/w/administrative-assistant-ucci">Administrative Assistant</a>
            </h3>
            <span data-lfr-editable-id="closingDate">11 December 2026</span>
        """, "html.parser")
        detail = BeautifulSoup("""
            <span data-lfr-editable-id="vacancy-details-requisition-id">2026123</span>
            <div data-lfr-editable-id="vacancy-details-closing-date">12 December 2026</div>
            <span data-lfr-editable-id="vacancy-deadline-content">11 December 2026</span>
        """, "html.parser")

        def fetch_detail(url):
            self.assertEqual(url, "https://gov.ky/w/administrative-assistant-ucci")
            return nullcontext(SimpleNamespace(content=detail.encode()))

        deadline = verify_deadline(card, fetch_detail)
        self.assertEqual(deadline.closing_date, date(2026, 12, 11))
        self.assertEqual(deadline.expires_at, datetime(2026, 12, 12, tzinfo=ZoneInfo("America/Cayman")).timestamp())
        self.assertTrue(deadline.date_conflict)

        for field in ("closingDate", "vacancy-details-closing-date"):
            document = card if field == "closingDate" else detail
            document.select_one(f'[data-lfr-editable-id="{field}"]').string = "13 December 2026"
        self.assertEqual(verify_deadline(card, fetch_detail).closing_date, date(2026, 12, 11))

        detail.select_one('[data-lfr-editable-id="vacancy-details-requisition-id"]').string = "2026124"
        self.assertIsNone(verify_deadline(card, fetch_detail))
