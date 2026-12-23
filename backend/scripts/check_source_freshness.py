"""Read /health/sources and flag feeds that have newly stopped publishing.

Exits 1 when a scheduled feed is stale that was not stale in the previous
snapshot, so each break is reported once rather than every hour. A first run
reports every feed that is already stale. Exits 2 when the endpoint cannot be
read after retries (a release swap lasts about 50 s). Exits 0 and keeps the old
snapshot while the endpoint is not deployed yet (404). Needs no visitor
agreement, so it records nothing on the site.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

import requests


def newly_stale(previous, current):
    before = set(previous["stale"]) if previous else set()
    return sorted(set(current["stale"]) - before), sorted(before - set(current["stale"]))


def read_sources(origin, attempts=4, pause=25):
    last = None
    for attempt in range(attempts):
        if attempt:
            time.sleep(pause)
        try:
            response = requests.get(origin + "/health/sources", timeout=(8, 30), headers={
                "User-Agent": "iJobBoard source freshness watch", "Cache-Control": "no-cache"})
        except requests.RequestException as error:
            last = error
            continue
        if response.status_code == 404:
            return None
        if response.status_code >= 500:
            last = f"HTTP {response.status_code}"
            continue
        response.raise_for_status()
        body = response.json()
        if not isinstance(body.get("sources"), dict) or not isinstance(body.get("stale"), list):
            raise ValueError("Unexpected /health/sources response")
        return body
    raise ValueError(f"/health/sources unavailable after {attempts} attempts: {last}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="https://ijoboard.com")
    parser.add_argument("--snapshot", type=Path, required=True, help="Previous snapshot to compare and replace")
    args = parser.parse_args()
    origin = args.origin.rstrip("/")
    previous = json.loads(args.snapshot.read_text(encoding="utf-8")) if args.snapshot.is_file() else None
    try:
        body = read_sources(origin)
    except (requests.RequestException, ValueError) as error:
        print(f"Source freshness watch could not read {origin}: {error}", file=sys.stderr)
        return 2
    if body is None:
        print(f"{origin}/health/sources is not deployed yet; nothing to check.")
        return 0
    current = {"observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "checked": body.get("checked", len(body["sources"])), "stale": sorted(body["stale"])}
    print(f"{current['observed_at']}  checked {current['checked']} feeds  stale {len(current['stale'])}")
    for source, entry in sorted(body["sources"].items()):
        if entry.get("status") != "ok":
            print(f"  {source}: {entry.get('status')}  age {entry.get('age_minutes')} min  "
                  f"interval {entry.get('interval_minutes')} min")
    new, recovered = newly_stale(previous, current)
    for source in recovered:
        print(f"Recovered: {source}")
    args.snapshot.parent.mkdir(parents=True, exist_ok=True)
    args.snapshot.write_text(json.dumps(current, indent=1), encoding="utf-8")
    for source in new:
        entry = body["sources"].get(source, {})
        print(f"FLAG: {source} stopped publishing ({entry.get('status')}, last publication "
              f"{entry.get('age_minutes')} min ago, expected every {entry.get('interval_minutes')} min)",
              file=sys.stderr)
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
