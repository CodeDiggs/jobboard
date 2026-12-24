"""One deliberate test agreement, then public reads only. No accounts or Stripe requests."""
import hashlib
import json
import time
from datetime import datetime, timezone

import requests

from check_billing_release import check_published_offers

ORIGIN = "https://ijoboard.com"


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]


def probe(client):
    def fetch(path, method="GET", expected=200, **kwargs):
        response = client.request(method, ORIGIN + path, allow_redirects=False, timeout=(10, 30), **kwargs)
        now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        print(now, method, path, response.status_code, response.headers.get("rndr-id", "-"),
              round(response.elapsed.total_seconds() * 1000), flush=True)
        if response.status_code != expected:
            raise ValueError(f"Unexpected response on {path}")
        return response

    def readiness():
        assert fetch("/health").json()["status"] == "ok"
        allow = fetch("/api/billing/webhook", "OPTIONS").headers["Allow"]
        assert "POST" in {method.strip().upper() for method in allow.split(",")}

    def offers():
        data = fetch("/api/plans").json()
        check_published_offers(data["plans"])
        assert data["checkout_ready"] is True and data["checkout_mode"] == "live"
        assert data["billing_portal_ready"] is True and data["public_preview"] is False
        print("Verified four public offers, live checkout and portal flags, preview disabled.")

    def revision():
        return fetch("/api/listing-version").json()["revision"]

    def counts(filters=""):
        rows = fetch("/api/countries?view=directory" + filters).json()
        result = {row["code"]: row["count"] for row in rows}
        assert len(result) == len(rows) == 250 and min(result.values()) >= 0
        print("directory", filters, fingerprint(result))
        return result

    def page(code, directory, filters=""):
        data = fetch(f"/api/jobs?country={code}&page=1&page_size=20{filters}").json()
        rank = [(row.get("placement_plan") in ("featured", "spotlight"), row["id"]) for row in data["jobs"]]
        assert len(set(job_id for _, job_id in rank)) == len(rank)
        assert rank == sorted(rank, reverse=True)
        total = data.get("total_with_collections", data["total"])
        print("page", code, filters, directory[code], total, len(rank), fingerprint(rank))
        return total == directory[code]

    readiness()
    # Open browsing (#309): guests read pages and listings without the entry agreement.
    fetch("/")
    fetch("/api/jobs?page=1")
    terms = fetch("/terms?format=json&lang=en").json()
    fetch("/agreement", "POST", json={"decision": "accept", "agree": True, "lang": "en",
                                      "edition": terms["edition"], "challenge": terms["challenge"]})
    fetch("/?view=employer")
    offers()
    before = revision()
    directory = counts()
    same = [directory == counts()]
    for code in ("NC", "US", "SE", "BE", "BN"):
        same.append(page(code, directory))
        if code in ("NC", "US", "SE"):
            regions = fetch("/api/regions?country=" + code).json()
            assert isinstance(regions, list)
            print("regions", code, len(regions), fingerprint(regions))
    for filters in ("&visa=sponsored", "&housing=offered&visa=employee-card"):
        selected = counts(filters)
        same.append(all(n <= directory[code] for code, n in selected.items()))
        same.append(page(max(selected, key=selected.get), selected, filters))
    after = revision()
    print("revisions", before, after, "comparisons", same)
    for _ in range(2):
        time.sleep(5)
        readiness()
        offers()
    if before != after:
        raise RuntimeError("Catalog changed during the check. Count comparison inconclusive.")
    if not all(same):
        raise ValueError("Inconsistent directory totals on a stable revision")
    print("Public recovery passed. Payment delivery and settlement are outside this check.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    with requests.Session() as session:
        session.headers.update({"User-Agent": "iJobBoard reliability release check", "Cache-Control": "no-cache"})
        probe(session)
