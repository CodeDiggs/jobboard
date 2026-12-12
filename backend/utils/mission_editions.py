"""Dated public editions from the country offices checked by the recurring publisher job."""
import time

from utils.countries import COUNTRIES
from utils.feed_common import fetch_response, public_url
from utils.source_policy import CATALOG

DAY = 24 * 60 * 60
MISSION_SOURCES = frozenset(key for key, policy in CATALOG.items()
                            if policy.get("collector") in {"dfat", "eeas", "enest", "eeas_civil_posts", "peacecorps", "dutch_embassies"})
EDITION_SOURCES = ("eeaslk", "eeasmy", "eeasnz", "peacecorpscm", "peacecorpssn", "peacecorpstz")
EDITION_ROOT = "https://raw.githubusercontent.com/CodeDiggs/jobboard/mission-editions"


def read_edition(source):
    policy = CATALOG[source]
    with fetch_response(f"{EDITION_ROOT}/{source}.json") as response:
        edition = response.json()
    checked = edition["checked_at"]
    now = time.time()
    if type(checked) is not int or not now - DAY < checked <= now:
        raise ValueError(f"No current verified edition of {source}")
    if edition["source"] != source or edition["publisher"] != policy["site"] or not isinstance(edition["jobs"], list):
        raise ValueError(f"Invalid publisher edition for {source}")
    country = COUNTRIES[policy["markets"][0]].name
    hosts = ({"www.eeas.europa.eu"} if policy["collector"] == "eeas"
             else {"www.peacecorps.gov", "files.peacecorps.gov"})
    allowed_fields = {"id", "title", "company", "country", "region", "apply_url", "expires_at"}
    for row in edition["jobs"]:
        if (set(row) != allowed_fields or row["country"] != country
                or not all(isinstance(row[k], str) and row[k].strip() for k in ("id", "title", "company"))
                or not isinstance(row["region"], str) or type(row["expires_at"]) is not int
                or not public_url(row["apply_url"], hosts)):
            raise ValueError(f"Invalid vacancy in {source}'s edition")
    ids = {row["id"] for row in edition["jobs"]}
    if len(ids) != len(edition["jobs"]):
        raise ValueError(f"Duplicate vacancy in {source}'s edition")
    return checked, edition["jobs"]
