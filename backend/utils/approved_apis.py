"""Provider-specific feeds which require configured approval before any request."""
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from utils.feed_common import date_iso, fetch_response, location_country, public_url
from utils.source_policy import grants, require_permission


def fetch_hkcivil():
    require_permission("hkcivil")
    url = "https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-en.json"
    with fetch_response(url) as response:
        data = response.json()["common"]
    records = data[0]["vacancies"]
    if data[2]["language"] != "en" or not isinstance(records, list) or not data[1]["timestamp"]:
        raise ValueError("Unrecognized Hong Kong Civil Service export")
    now = datetime.now(ZoneInfo("Asia/Hong_Kong"))
    for item in records:
        close = datetime.fromisoformat(item["enddate"]).replace(tzinfo=now.tzinfo)
        if close <= now or date_iso(item["pubdate"]) > now.date():
            continue
        ref = str(item["jobid"])
        if not ref.isdecimal() or not item["jobname"]:
            raise ValueError("Invalid Civil Service vacancy")
        yield {"id": ref, "title": item["jobname"], "company": item["deptnamejve"], "region": "",
               "country": "Hong Kong", "salary_text": item.get("entrypay"), "expires_at": int(close.timestamp()),
               "description": f"Search Government Vacancies for job number {ref}."}


def fetch_reliefweb():
    require_permission("reliefweb")
    appname = os.environ.get("RELIEFWEB_APPNAME")
    approved_publishers = grants()["reliefweb"].get("publisher_ids")
    if not appname or not isinstance(approved_publishers, list) or not approved_publishers:
        raise ValueError("Supply an approved ReliefWeb appname and the authorized originating publisher IDs")
    publisher_ids = {str(key) for key in approved_publishers}
    offset, expected, seen = 0, None, set()
    fields = ["title", "url", "date.closing", "source.id", "source.name", "country.iso3"]
    while expected is None or offset < expected:
        require_permission("reliefweb")
        params = {"appname": appname, "limit": 500, "offset": offset, "sort[]": "id:asc", "fields[include][]": fields,
                  "filter[field]": "source.id", "filter[value][]": approved_publishers}
        with fetch_response("https://api.reliefweb.int/v2/jobs", params=params) as response:
            page = response.json()
        if expected is None:
            expected = int(page["totalCount"])
        batch = page["data"]
        if page["totalCount"] != expected or len(batch) != page["count"] or (not batch and offset < expected):
            raise ValueError("Incomplete ReliefWeb snapshot")
        for item in batch:
            key, record = str(item["id"]), item["fields"]
            if key in seen:
                raise ValueError("Repeated ReliefWeb posting")
            seen.add(key)
            src = record["source"]
            if not src or any(str(s["id"]) not in publisher_ids for s in src):
                continue
            close = datetime.fromisoformat(record["date"]["closing"].replace("Z", "+00:00"))
            if close.tzinfo is None:
                raise ValueError("Unspecified ReliefWeb closing time zone")
            if close <= datetime.now(timezone.utc):
                continue
            link = public_url(record["url"], {"reliefweb.int", "www.reliefweb.int"})
            if not link or not record.get("title"):
                raise ValueError("Missing ReliefWeb vacancy link or title")
            places = list(dict.fromkeys(location_country(c.get("iso3")) for c in record.get("country", []) if c.get("iso3")))
            places = places or ["Location unspecified"]
            yield {"id": key, "title": record["title"], "country": places[0], "region": "",
                   "locations": [(c, "") for c in places[1:]], "company": ", ".join(s["name"] for s in src),
                   "apply_url": link, "expires_at": int(close.timestamp())}
        offset += len(batch)
    if len(seen) != expected:
        raise ValueError("Incomplete ReliefWeb inventory")
