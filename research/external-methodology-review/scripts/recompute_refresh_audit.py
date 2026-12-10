"""Recompute the bounded Jobboard refresh-audit checks in IJB-EXT review 01.

Inputs are pinned Git objects only, so the result is reproducible without the
Render log archive. This checks the published per-source table and the
catalogue it depends on. It does NOT recount the underlying log events.

Usage:
    python3 -I recompute_refresh_audit.py /path/to/CodeDiggs/jobboard

The clone must contain commit e5df547 (PR #157 merge) and the research blob
3d54be35 (research/ai-methodology/publisher-policy-and-refresh.md).
"""
import json
import re
import subprocess
import sys

CATALOGUE = "e5df547687095bb93e851ffdbfc66927a09aa860:backend/data/listing_sources.json"
REPORT_BLOB = "3d54be35a8571619174d11a627c5dfc3da6f66c3"
ROW = re.compile(r"^\| ([a-z0-9]+) \| (\d+) \| (\d+) \| (\d+) \|$", re.M)


def git_show(repo, ref):
    return subprocess.run(["git", "-C", repo, "show", ref], check=True,
                          capture_output=True, text=True).stdout


def main(repo):
    catalogue = json.loads(git_show(repo, CATALOGUE))
    report = git_show(repo, REPORT_BLOB)
    rows = {k: (int(p), int(f), int(e)) for k, p, f, e in ROW.findall(report)}

    modes = {}
    for entry in catalogue.values():
        modes[entry["access"]] = modes.get(entry["access"], 0) + 1
    open_keys = [k for k, v in catalogue.items() if v["access"] == "open"]
    paused = sorted(k for k in open_keys if catalogue[k].get("publisher_check_paused"))
    eligible = {k for k in open_keys if k not in paused}

    pubs = sum(r[0] for r in rows.values())
    fails = sum(r[1] for r in rows.values())
    empty = sum(r[2] for r in rows.values())
    all_empty = sorted(k for k, (p, _, e) in rows.items() if p and p == e)
    nonempty_feeds = sum(1 for p, _, e in rows.values() if p - e > 0)
    top3 = sorted(rows.items(), key=lambda kv: -kv[1][1])[:3]

    print("catalogue keys:", len(catalogue), "modes:", dict(sorted(modes.items())))
    print("open:", len(open_keys), "paused:", paused, "eligible:", len(eligible))
    print("table rows:", len(rows), "table keys == eligible set:", set(rows) == eligible)
    print("publications:", pubs, "failures:", fails, "empty:", empty, "nonempty:", pubs - empty)
    print("feeds with >=1 publication:", sum(1 for r in rows.values() if r[0]))
    print("feeds with >=1 failure:", sum(1 for r in rows.values() if r[1]))
    print("feeds whose every publication was empty:", len(all_empty), all_empty)
    print("feeds with >=1 nonempty publication:", nonempty_feeds)
    print("top-3 failure feeds:", [(k, v[1]) for k, v in top3], "sum:", sum(v[1] for _, v in top3))

    print("\nconfigured cadence vs recorded outcomes (24 h window):")
    print("source, interval_min, expected_slots, publications, failures, recorded_outcomes")
    for key in sorted(rows, key=lambda k: (catalogue[k].get("refresh_minutes", 60 * catalogue[k].get("refresh_hours", 24)), k)):
        minutes = catalogue[key].get("refresh_minutes", 60 * catalogue[key].get("refresh_hours", 24))
        p, f, _ = rows[key]
        print(f"{key}, {minutes}, {1440 / minutes:.0f}, {p}, {f}, {p + f}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
