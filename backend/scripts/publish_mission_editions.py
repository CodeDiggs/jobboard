"""Collect complete publisher editions, retaining the previous file when a source fails."""
import argparse
import json
import sys
import time
from pathlib import Path

import requests

from utils.eeas_delegations import fetch_delegation
from utils.feed_common import PublisherRateLimit
from utils.mission_editions import EDITION_SOURCES
from utils.peace_corps_jobs import fetch_peace_corps
from utils.source_policy import CATALOG


def last_check(path):
    if not path.exists():
        return 0
    return json.loads(path.read_text(encoding="utf-8"))["checked_at"]


def collect(directory):
    failed = []
    pause_file = directory / "eeas-retry-after.json"
    resume_at = json.loads(pause_file.read_text()) if pause_file.exists() else 0
    for source in sorted(EDITION_SOURCES, key=lambda name: last_check(directory / f"{name}.json")):
        policy = CATALOG[source]
        if policy.get("publisher_check_paused"):
            print(f"{source}: awaiting a supported publisher feed", flush=True)
            continue
        if policy["collector"] == "eeas" and time.time() < resume_at:
            print(f"{source}: respecting the EEAS rate limit until {resume_at}", file=sys.stderr, flush=True)
            failed.append(source)
            continue
        reader = fetch_delegation if policy["collector"] == "eeas" else fetch_peace_corps
        checked = int(time.time())
        try:
            jobs = sorted(reader(source), key=lambda row: row["id"])
        except PublisherRateLimit as error:
            if policy["collector"] == "eeas":
                resume_at = error.retry_at
                pause_file.write_text(f"{resume_at}\n", encoding="utf-8")
            print(f"{source}: {error}", file=sys.stderr, flush=True)
            failed.append(source)
            continue
        except (ValueError, KeyError, OSError, requests.RequestException) as error:
            print(f"{source}: {error}", file=sys.stderr, flush=True)
            failed.append(source)
            continue
        edition = {"source": source, "publisher": policy["site"], "credit": policy["credit"],
                   "terms": policy["terms"], "checked_at": checked, "jobs": jobs}
        path = directory / f"{source}.json"
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(edition, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)
        print(f"{source}: {len(jobs)} current notices", flush=True)
    return bool(failed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    sys.exit(collect(args.directory))
