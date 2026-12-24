"""Wait until the live site serves a process that started after a given commit time.

Render replaces the single disk-backed instance after each deploying push, so a
live check that starts straight away can test the old revision or hit the
40-50 s of 502s in between. Exits 0 once /health has answered 200 three times
in a row from a process that started at or after --since. Exits 1 if that does
not happen before --timeout (the release did not appear), 2 on bad arguments.
"""
import argparse
from datetime import datetime, timezone
import json
import sys
import time
import urllib.error
import urllib.request


def process_start(origin, timeout=10):
    """Return the serving process's start time (epoch seconds), or None if unhealthy."""
    request = urllib.request.Request(origin + "/health", headers={
        "User-Agent": "iJobBoard release wait", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.load(response)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return None
    if body.get("status") != "ok" or not isinstance(body.get("uptime_seconds"), (int, float)):
        return None
    return time.time() - body["uptime_seconds"]


def wait(origin, since, *, timeout, interval, needed=3, slack=5, probe=process_start, clock=time.monotonic,
         sleep=time.sleep):
    deadline = clock() + timeout
    streak = 0
    while clock() < deadline:
        started = probe(origin)
        if started is not None and started >= since - slack:
            streak += 1
            if streak >= needed:
                return True
        else:
            streak = 0
        sleep(interval)
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="https://ijoboard.com")
    parser.add_argument("--since", required=True, help="ISO 8601 commit time, e.g. github.event.head_commit.timestamp")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--interval", type=int, default=5)
    args = parser.parse_args(argv)
    try:
        since = datetime.fromisoformat(args.since.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp()
    except ValueError:
        print(f"Unreadable --since value: {args.since!r}", file=sys.stderr)
        return 2
    print(f"Waiting for {args.origin} to serve a process started after {args.since}", flush=True)
    if wait(args.origin.rstrip("/"), since, timeout=args.timeout, interval=args.interval):
        print("New process is serving. Starting live checks.", flush=True)
        return 0
    print(f"No process started after {args.since} was serving within {args.timeout} s. "
          "The release did not appear; live checks were not run.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
