"""After a deploying push to main, run the live checks that [skip render] merges skipped.

A release group merges several PRs with [skip render] and deploys with the last
one. GitHub path filters only see each push's own files, so a live check whose
paths were touched only by a skipped merge (for example the visa smoke for a
visa change) would never run against the deployed code. This script lists the
skipped first-parent commits since the last deploying one, collects their
files, and prints the push-triggered workflows whose path filters match those
files but not the deploying push's own files (GitHub already started those).
Workflow file names go to stdout, one per line; notes go to stderr.
"""
import argparse
from pathlib import Path
import re
import subprocess
import sys

SKIP = "[skip render]"


def glob_regex(pattern):
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif pattern[i] == "*":
            out += "[^/]*"
            i += 1
        elif pattern[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pattern[i])
            i += 1
    return re.compile(out + r"\Z")


def matches(paths, files):
    """GitHub path-filter semantics: later patterns win, '!' negates."""
    for name in files:
        included = False
        for pattern in paths:
            negate = pattern.startswith("!")
            if glob_regex(pattern[1:] if negate else pattern).match(name):
                included = not negate
        if included:
            return True
    return False


def load_yaml(text):
    import yaml  # Installed by the release-live-checks workflow, not the app.
    return yaml.safe_load(text)


def push_paths(workflow_text, parse=load_yaml):
    data = parse(workflow_text) or {}
    triggers = data.get("on", data.get(True)) or {}
    if not isinstance(triggers, dict) or "push" not in triggers or "workflow_dispatch" not in triggers:
        return None
    push = triggers["push"] or {}
    branches = push.get("branches")
    if branches is not None and "main" not in branches:
        return None
    return push.get("paths")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def skipped_range(head="HEAD", limit=50):
    """Return (last deploying commit, [skipped commits]) on the first-parent chain before head."""
    log = git("log", "--first-parent", f"--max-count={limit}", "--format=%H%x1f%B%x1e", f"{head}^")
    skipped = []
    for entry in filter(str.strip, log.split("\x1e")):
        sha, message = entry.strip().split("\x1f", 1)
        if SKIP not in message:
            return sha, skipped
        skipped.append(sha)
    return None, skipped


def select(workflows, skipped_files, head_files, own_name, parse=load_yaml):
    chosen = []
    for name, text in sorted(workflows.items()):
        # Only workflows that skip [skip render] pushes missed anything; others already ran.
        if name == own_name or SKIP not in text:
            continue
        paths = push_paths(text, parse)
        if paths is None:
            continue
        # A workflow without paths runs on every push, including the deploying one.
        if not paths or matches(paths, head_files):
            continue
        if matches(paths, skipped_files):
            chosen.append(name)
    return chosen


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workflows", type=Path, default=Path(".github/workflows"))
    parser.add_argument("--self", default="release-live-checks.yml")
    args = parser.parse_args(argv)
    deployed, skipped = skipped_range()
    if not skipped:
        print("No [skip render] merges since the last deploying commit.", file=sys.stderr)
        return 0
    if deployed is None:
        print("No deploying commit found in the recent history; not dispatching.", file=sys.stderr)
        return 1
    skipped_files = git("diff", "--name-only", deployed, "HEAD^").split()
    head_files = git("diff", "--name-only", "HEAD^", "HEAD").split()
    workflows = {p.name: p.read_text(encoding="utf-8") for p in args.workflows.glob("*.yml")}
    print(f"Skipped merges since {deployed[:8]}: {', '.join(s[:8] for s in skipped)} ({len(skipped_files)} files)", file=sys.stderr)
    for name in select(workflows, skipped_files, head_files, args.self):
        print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
