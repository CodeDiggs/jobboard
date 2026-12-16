"""Check six Visa release records and optional succession exhibits offline.

IJB-METHOD-0080 and IJB-METHOD-0081, jobboard-methodology.
Use Python 3.10+ with a directory containing <commit>/<path> and logs/<job ID>
as decoded UTF-8 bytes (including the BOM). For --proposals also supply Git,
the PR 300 files and comments/<comment ID>.txt (original GitHub body strings).
Only temporary copies change. No imports from the application or network calls.
"""

import argparse
import hashlib
import itertools
import json
import re
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

# Path order follows backend/utils/visa_release.py.
FILES = (
    "backend/utils/visa_release.py",
    "backend/utils/visa_monitor.py",
    "backend/routes/visa_directory.py",
    "backend/data/visa_guides.json",
    "backend/data/visa_transitions.json",
    "backend/app/templates/visa_directory.html",
    "jobboard-frontend/src/i18n/visa_ui.json",
    "jobboard-frontend/public/theme/visa.css",
)
# PR number, test checkout, job ID and SHA-256 of the decoded log.
ARCHIVE = (
    (158, "e578c493db083b585ca20088cc14dc1cf54409ef", 148500299507,
     "976c7a9121defbe4be66f27b7fcbf04992d2f5d3314d55c5ad010213a3e43ea2"),
    (162, "6436e268ae33dce73c998f62f3b049deba71bbf4", 148807637849,
     "e562934eb8eeca84b4db170c8e34ce48f92b3c7d4d481c39a2d35e0cbf3f78cf"),
    (237, "d6e39facfc8bcd26463a1867801a63f41dfe5803", 150400360429,
     "a921e101700b68c3847144e3c84bdbc46f574af46918b074cb00e9067d9fbeaf"),
    (262, "78a917adfa824d9872758f3cea375d970ec8c984", 150802115402,
     "4f4958bfc78394a4afdb55df434516e091c89febaa3c045519ab4fd60a2e627d"),
    (280, "d67ad30f934de59d63a5edef57e4385f52643c4e", 150812441229,
     "58d5733ba00452214c2504298ab95654b008ce3602466940bc663779d8a13fa8"),
    (287, "af9a8575715e27ba8466d59928d3a6fd436806f9", 151383779774,
     "e252eeaa64380d081a70eb6492a67b855aeb853c3efe48cf2876a808d62f5f97"),
)
HEAD = "3aeb301895255c6b59d00c1053a8f919c473b597"
PATCHES = {
    130: (7754165463, "de2491d87e488a9937d580667efe0eb97604e3e6a25ca609f9b46f1b31b17ffd"),
    133: (7758483857, "42943ef09619f62b224c9d46688f4f437deb04d9c9b17bc83460cf2fcb4aa5d6"),
    134: (7758489556, "715450254f64a4db1487e6f09658393209a3e6d1b66c5e5f213f013334de3876"),
}
BASE = {
    FILES[1]: "bd28f08ba33b9e1bb6528b7ebbd93ace06378b56",
    FILES[3]: "c8f22d512121643a6890e646c9c919137cfa735a",
    "backend/tests/test_visa_directory.py": "14ddc208f34fc63bf064b5b414f5ddc2f41346d2",
}


def check(value, reason):
    if not value:
        raise ValueError(reason)


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def one(pattern, text):
    match, = re.findall(pattern, text, flags=re.MULTILINE)
    return match


def source_map(data):
    pairs = [((country, row["id"]), row) for country, guide in data.items() for row in guide["sources"]]
    check(len(dict(pairs)) == len(pairs), "Duplicate configured key")
    return dict(pairs)


def snapshot(root, number, rev, job, digest):
    raw = (root / "logs" / str(job)).read_bytes()
    check(hashlib.sha256(raw).hexdigest() == digest, f"Log changed for {job}")
    text = raw.decode("utf-8-sig")
    check(one(r"^\S+ ([0-9a-f]{40})\s*$", text) == rev, "Checkout mismatch")
    edition = hashlib.sha256()
    for path in FILES:
        data = (root / rev / path).read_bytes()
        edition.update(path.encode() + b"\0" + hashlib.sha256(data).digest())
    ready = one(r"^\S+ VISA RELEASE READY: ([0-9a-f]{64}) \(2 consecutive probes\)", text)
    check(edition.hexdigest() == ready, f"Edition mismatch for {number}")
    when, payload = one(r"^(\S+) PRODUCTION VISA COVERAGE (.+)$", text)
    result = json.loads(payload)
    config = source_map(json.loads((root / rev / FILES[3]).read_bytes()))
    rows = {(r["code"], r["id"]): r for r in result["sources"]}
    check(len(rows) == len(result["sources"]) == result["source_count"], "Source count")
    check(rows.keys() == config.keys(), "Guide membership")
    groups = {}
    for key, row in rows.items():
        manual = config[key].get("monitoring") == "manual"
        check(manual == (row["status"] == "manual"), f"Mode mismatch {key}")
        check(manual or row["last_attempt"], f"No recorded attempt {key}")
        if row["status"] in {"ok", "review"}:
            check(row["last_success"], f"Missing successful fetch {key}")
        groups.setdefault(key[0], []).append(row["status"])
    counts = Counter(r["status"] for r in rows.values())
    full = sorted(k for k, values in groups.items() if set(values) == {"ok"})
    check(counts["ok"] == result["successful_sources"], "Successful sources")
    check(len(full) == result["fully_monitored_destinations"], "Full monitoring")
    check(len(groups) == result["verified"], "Guide count")
    retries = len(re.findall(r"^\S+ VISA RELEASE WAIT \d+/\d+: HTTP 502\s*$", text, re.M))
    print(number, when, len(groups), len(rows), dict(counts), full, "published", result["published"],
          "probe 502s", retries, "edition", ready)
    return {(c, i, config[c, i]["url"]): row for (c, i), row in rows.items()}


def transition(left, right):
    same = left.keys() & right.keys()
    movements = Counter((left[k]["status"], right[k]["status"]) for k in same)
    print("Matched", len(same), "identical payload rows", sum(left[k] == right[k] for k in same))
    print("Transitions", dict(sorted(movements.items())))
    print("Added", dict(Counter(right[k]["status"] for k in right.keys() - same)))
    print("Removed", dict(Counter(left[k]["status"] for k in left.keys() - same)))


def proposals(root):
    patches = {}
    for action, (number, digest) in PATCHES.items():
        body = (root / "comments" / f"{number}.txt").read_text(encoding="utf-8")
        patch = one(r"^\x60{3}diff\n([\s\S]*?\n)\x60{3}", body).encode()
        check(hashlib.sha256(patch).hexdigest() == digest, f"Unexpected diff {number}")
        patches[action] = patch
    originals = {k: (root / HEAD / k).read_bytes() for k in BASE}
    check(all(blob(originals[k]) == h for k, h in BASE.items()), "Unexpected PR file")
    before = source_map(json.loads(originals[FILES[3]]))
    passed = set()
    results = set()
    for order in [(130,), (133,), (134,), (130, 133), *itertools.permutations(PATCHES)]:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for path, data in originals.items():
                (folder / path).parent.mkdir(parents=True, exist_ok=True)
                (folder / path).write_bytes(data)
            for action in order:
                args = ["git", "apply", "--whitespace=error-all"]
                trial = subprocess.run(args + ["--check", "-"], input=patches[action],
                                       cwd=tmp, capture_output=True, env=None)
                if trial.returncode:
                    check(action == 133 and trial.returncode == 1 and
                          b"test_visa_directory.py:68" in trial.stderr, "Unexpected patch failure")
                    print(order, "rejected at", action)
                    break
                subprocess.run(args + ["-"], input=patches[action], cwd=tmp, check=True)
            else:
                after = source_map(json.loads((folder / FILES[3]).read_bytes()))
                check(before.keys() == after.keys() and all(before[k]["url"] == after[k]["url"]
                      for k in before), "Profile identities changed")
                manual = sum(row.get("monitoring") == "manual" for row in after.values())
                output = tuple(blob((folder / k).read_bytes()) for k in BASE)
                print(order, "manual", manual, "automatic", len(after) - manual, output)
                if len(order) == 3:
                    passed.add(order)
                    results.add(output)
    check(len(results) == 1 and len(passed) == 3 and
          all(s.index(130) < s.index(133) for s in passed), "Order result changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--proposals", action="store_true")
    options = parser.parse_args()
    data = {r[0]: snapshot(options.archive, *r) for r in ARCHIVE}
    for a, b in [(162, 287), (262, 280)]:
        print(a, "to", b)
        transition(data[a], data[b])
    if options.proposals:
        proposals(options.archive)
