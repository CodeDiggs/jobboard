"""Compare public market coverage with the previous snapshot and flag sudden losses.

Signs in as a signed-out guest (one synthetic agreement), reads the market
directory and computes the homepage-visible markets, per-collection market
counts and total listed vacancies. Exits 1 when coverage drops sharply against
the previous snapshot, 2 when the site cannot be read. Writes the new snapshot
only after a successful read, so a failed run keeps the last good baseline.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import requests


def summarize(rows):
    visible = [row for row in rows if (row.get("count") or 0) > 0 or row.get("available_collection")]
    collections = Counter(row["available_collection"] for row in rows
                          if not (row.get("count") or 0) > 0 and row.get("available_collection"))
    return {
        "markets": len(rows),
        "visible": len(visible),
        "positive": sum(1 for row in rows if (row.get("count") or 0) > 0),
        "vacancies": sum(row.get("count") or 0 for row in rows),
        "collections": dict(sorted(collections.items())),
        "visible_codes": sorted(row["code"] for row in visible),
    }


def compare(previous, current, *, visible_drop=5, vacancy_ratio=0.8, collection_ratio=0.5):
    """Return human-readable flags for sharp drops. Gains are never flagged."""
    flags = []
    if not previous:
        return flags
    lost = previous["visible"] - current["visible"]
    if lost >= max(visible_drop, round(previous["visible"] * 0.05)):
        gone = sorted(set(previous["visible_codes"]) - set(current["visible_codes"]))
        flags.append(f"Visible markets fell {previous['visible']} -> {current['visible']} (lost {', '.join(gone)})")
    if previous["vacancies"] and current["vacancies"] < previous["vacancies"] * vacancy_ratio:
        flags.append(f"Listed vacancies fell {previous['vacancies']} -> {current['vacancies']}")
    for name, before in previous["collections"].items():
        after = current["collections"].get(name, 0)
        if before >= 3 and after < before * collection_ratio:
            flags.append(f"Collection {name} fell {before} -> {after} markets")
    if current["markets"] != previous["markets"]:
        flags.append(f"Directory size changed {previous['markets']} -> {current['markets']}")
    return flags


def read_directory(origin):
    with requests.Session() as client:
        client.headers.update({"User-Agent": "iJobBoard coverage watch", "Cache-Control": "no-cache"})
        terms = client.get(origin + "/terms?format=json&lang=en", timeout=(8, 20))
        terms.raise_for_status()
        terms = terms.json()
        agreement = client.post(origin + "/agreement", timeout=(8, 20), json={
            "decision": "accept", "agree": True, "lang": "en", "next": "/",
            "edition": terms["edition"], "challenge": terms["challenge"]})
        agreement.raise_for_status()
        response = client.get(origin + "/api/countries?view=directory", timeout=(8, 60))
        response.raise_for_status()
        rows = response.json()
        if not isinstance(rows, list) or not rows:
            raise ValueError("Directory response was empty or not a list")
        return rows, response.headers.get("rndr-id", "-")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="https://ijoboard.com")
    parser.add_argument("--snapshot", type=Path, required=True, help="Previous snapshot to compare and replace")
    args = parser.parse_args()
    origin = args.origin.rstrip("/")
    previous = json.loads(args.snapshot.read_text(encoding="utf-8")) if args.snapshot.is_file() else None
    try:
        rows, request_id = read_directory(origin)
        current = summarize(rows)
    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        print(f"Coverage watch could not read {origin}: {error}", file=sys.stderr)
        return 2
    current["observed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    current["request_id"] = request_id
    print(f"{current['observed_at']}  request {request_id}  markets {current['markets']}  visible {current['visible']}  "
          f"positive {current['positive']}  vacancies {current['vacancies']}")
    for name, markets in current["collections"].items():
        print(f"  collection-only via {name}: {markets} markets")
    if previous:
        print(f"Previous snapshot {previous.get('observed_at', 'unknown')}: visible {previous['visible']}, "
              f"vacancies {previous['vacancies']}")
    else:
        print("No previous snapshot; recording a baseline.")
    flags = compare(previous, current)
    args.snapshot.parent.mkdir(parents=True, exist_ok=True)
    args.snapshot.write_text(json.dumps(current, indent=1), encoding="utf-8")
    for flag in flags:
        print(f"FLAG: {flag}", file=sys.stderr)
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main())
