"""Private-sector vacancies published through the Government of Jersey open-data RSS feed."""
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

from utils.feed_common import fetch_response, public_url

RSS_URL = "https://www.gov.je/RSSFeeds/RSSJobs.rss"
JOBS_PATH = "/working/jobcareeradvice/pages/jobdetails.aspx"


def fetch_jersey():
    with fetch_response(RSS_URL) as response:
        try:
            root = ElementTree.fromstring(response.content)
        except ElementTree.ParseError as error:
            raise ValueError("Incomplete Jersey vacancy feed") from error
    channel = root.find("channel")
    if root.tag != "rss" or channel is None or channel.findtext("title") != "Jobs In Jersey":
        raise ValueError("Unrecognized Jersey vacancy feed")
    now = datetime.now(timezone.utc)
    # The licensed feed lists current openings but includes no closing dates.
    # Stop showing entries if a withdrawal can't be checked for three hours.
    visible_until = int((now + timedelta(hours=3)).timestamp())
    seen = set()
    for item in channel.findall("item"):
        url = public_url(item.findtext("link"), {"www.gov.je"})
        location = urlsplit(url or "")
        ids = parse_qs(location.query).get("JobID", [])
        if (location.path.lower() != JOBS_PATH or len(ids) != 1 or not ids[0].isascii()
                or not ids[0].isdecimal() or ids[0] in seen or item.findtext("guid") != url):
            raise ValueError("Invalid or repeated Jersey vacancy reference")
        seen.add(ids[0])
        if parsedate_to_datetime(item.findtext("pubDate") or "") > now:
            continue
        title = (item.findtext("title") or "").strip()
        if not title:
            raise ValueError("Missing Jersey vacancy title")
        role, separator, employer = title.rpartition(" at ")
        yield {"id": ids[0], "title": role if separator and role else title,
               "company": employer if separator and role else None, "country": "Jersey", "region": "",
               "apply_url": url, "expires_at": visible_until}
