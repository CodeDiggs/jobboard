"""Verify Cayman statutory-authority deadlines before any future import."""
from dataclasses import dataclass
from datetime import date, datetime
import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from utils.feed_common import end_of_day, fetch_response, public_url

DIRECTORY = "https://otp.gov.ky/web/sagc-careers/home"
DETAIL_PATH = re.compile(r"/w/[a-z0-9-]+/?")
DETAIL_DEADLINES = (
    '[data-lfr-editable-id="vacancy-details-closing-date"], '
    '[data-lfr-editable-id="vacancy-deadline-content"]'
)


@dataclass(frozen=True)
class VerifiedDeadline:
    requisition_id: str
    source_url: str
    closing_date: date
    expires_at: int
    date_conflict: bool


def _dates(nodes):
    dates = []
    for node in nodes:
        value = node.get_text(" ", strip=True)
        if not value:
            continue
        for pattern in ("%d %B %Y", "%Y-%m-%d"):
            try:
                dates.append(datetime.strptime(value, pattern).date())
                break
            except ValueError:
                continue
        else:
            return []
    return dates


def verify_deadline(card, fetch_detail=fetch_response):
    """Return the earliest verified Cayman-local deadline for the same requisition."""
    key = card.select_one('[data-lfr-editable-id="vacancyRequisitionID"]')
    anchor = card.select_one('[data-lfr-editable-id="jobTitle"] a[href]')
    summary_fields = card.select('[data-lfr-editable-id="closingDate"]')
    summary = _dates(summary_fields)
    if not key or not anchor or (summary_fields and not summary):
        return None
    requisition_id = key.get_text(strip=True)
    url = public_url(urljoin(DIRECTORY, anchor["href"]), {"gov.ky", "www.gov.ky", "otp.gov.ky"})
    if not requisition_id or not url or not DETAIL_PATH.fullmatch(urlsplit(url).path):
        return None
    url = urlsplit(url)._replace(query="", fragment="").geturl()
    with fetch_detail(url) as response:
        detail = BeautifulSoup(response.content, "html.parser")
    original_key = detail.select_one('[data-lfr-editable-id="vacancy-details-requisition-id"]')
    original_dates = _dates(detail.select(DETAIL_DEADLINES))
    if not original_key or original_key.get_text(strip=True) != requisition_id or not original_dates:
        return None
    dates = original_dates + summary
    closing_date = min(dates)
    return VerifiedDeadline(
        requisition_id, url, closing_date, end_of_day(closing_date, "America/Cayman"), len(set(dates)) > 1
    )
