"""External municipal vacancies published in the City of Edmonton's open-data portal."""
import csv
import re
import time
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from io import StringIO
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from utils.feed_common import end_of_day, fetch_response, public_url

COUNT = "https://data.edmonton.ca/resource/qaxu-bx4s.json"
EXPORT = "https://data.edmonton.ca/api/v3/views/qaxu-bx4s/export.csv"
CAREERS = "https://edmonton.taleo.net/careersection/2/jobdetail.ftl"
ZONE = "America/Edmonton"


def fetch_edmonton():
    with fetch_response(COUNT, params={"$select": "count(*) as total"}) as response:
        expected = int(response.json()[0]["total"])
        modified = response.headers.get("X-SODA2-Truth-Last-Modified") or response.headers["Last-Modified"]
        edition = parsedate_to_datetime(modified)
    # The portal requests a one-second crawl delay.
    time.sleep(1)
    with fetch_response(EXPORT) as response:
        records = csv.DictReader(StringIO(response.content.decode("utf-8-sig")), strict=True)
        if not {"Job Title", "Job Number", "Posted Date", "Closing Date", "URL"}.issubset(records.fieldnames or []):
            raise ValueError("Unrecognized Edmonton open-data export")
        try:
            rows = list(records)
        except csv.Error as error:
            raise ValueError("Incomplete Edmonton CSV") from error
    if len(rows) != expected:
        raise ValueError("Edmonton's inventory changed or the download was incomplete")
    now = datetime.now(ZoneInfo(ZONE))
    if edition.tzinfo is None or edition.timestamp() > now.timestamp() + 300:
        raise ValueError("Invalid Edmonton edition date")
    # The publisher issues four editions per day. A frozen export must age out.
    fresh_until = int(edition.timestamp()) + 48 * 3600
    seen = set()
    for row in rows:
        job_id, title = row["Job Number"], row["Job Title"].strip()
        target = public_url(row["URL"], {"recruitment.edmonton.ca"})
        if (not job_id.isascii() or not job_id.isdecimal() or job_id in seen or not title or not target
                or not re.fullmatch(rf"/job/(?:CITYA000C{job_id}EXTERNALENUS|{job_id})/[^/]+/?", urlsplit(target).path)):
            raise ValueError("Invalid or duplicate Edmonton requisition")
        seen.add(job_id)
        if date.fromisoformat(row["Posted Date"]) > now.date():
            continue
        deadline = fresh_until
        if row["Closing Date"]:
            deadline = min(deadline, end_of_day(date.fromisoformat(row["Closing Date"]), ZONE))
        if deadline > now.timestamp():
            # The city's external applicant portal accepts the public requisition number.
            yield {"id": job_id, "title": title, "country": "Canada", "region": "Alberta",
                   "apply_url": f"{CAREERS}?lang=en&job={job_id}", "expires_at": deadline}
