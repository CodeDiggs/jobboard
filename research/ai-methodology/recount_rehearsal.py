"""Recount eight jobs for IJB-METHOD-0088 and IJB-METHOD-0091, offline with Python 3.10+.

Pass a directory of <job-id>.log files containing GitHub's decoded UTF-8 job
texts with their original line endings. No application import or Git access.
The hashes cover returned text bytes. The inputs are not bundled with the study.
"""
import hashlib
from collections import Counter
from pathlib import Path
import re
import sys

LOGS = {
    153135891665: "ad02ea0080ff1c7ac399e815251ed573acfb637153f7350b630ce2d4df12a45d",
    153139740952: "6075c74834af40571d02059c550dc18fc4cd0079b2e1b3a90226e0f5cd857ce6",
    153141629964: "41351fc81dc9104517bbba32fd7051c949f61d01fa141aadc438cbb80ab67a5d",
    153140176546: "e305b2746b4b4e9c29aace4fb09463f57017fe113e2bd178b2c5f9790b9f3701",
    153141735386: "a202fcac7ba1fabc5c14a2d5df0f976a39d7b092c5835ac3a5f19ab24f30b31c",
    153487131496: "8a1bc0927232fd6fab317b8d9d3945903ebd1d5496c0392aac1c43f38f82141d",
    153487132185: "8d6acde46cc556a67c14dc3a880440f7155750ac59ad973a6185822276f71ad6",
    153487132040: "85f72c7ad6f7c8bb736b6df9e4f081ec6054eb94a08436f8ff56f02126f0bc90",
}
START = re.compile(r"test_\w+ \(([^)]+)\) \.\.\. (.*)")
RESULT = re.compile(r"(ok|ERROR|FAIL|skipped)(?: .*|$)")


def require(test, description):
    if not test:
        raise ValueError(description)


def recount(raw):
    results = {}
    pending = None
    totals = []
    late = 0
    for line in raw.decode("utf-8-sig").splitlines():
        # Ignore the timestamp. Some tests emit warnings before their result.
        text = line.partition(" ")[2].strip()
        start = START.fullmatch(text)
        if start:
            require(pending is None, f"Missing outcome for {pending}")
            pending, text = start.groups()
            require(pending not in results, f"Duplicate {pending}")
        if pending is not None:
            status = RESULT.fullmatch(text)
            if status:
                results[pending] = status[1]
                late += int(start is None)
                pending = None
        total = re.fullmatch(r"Ran (\d+) tests in [\d.]+s", text)
        if total:
            totals.append(int(total[1]))
    require(pending is None and sum(totals) == len(results) > 0, "Test totals disagree")
    return results, totals, late


def analyze(directory):
    sets = []
    for job, expected in LOGS.items():
        raw = (directory / f"{job}.log").read_bytes()
        require(hashlib.sha256(raw).hexdigest() == expected, f"Input changed for {job}")
        results, totals, late = recount(raw)
        sets.append(results)
        index = "".join(f"{key}\t{results[key]}\n" for key in sorted(results))
        print(job, totals, dict(Counter(results.values())), "delayed", late,
              hashlib.sha256(index.encode()).hexdigest())
    first, diagnostic, proposal, before, publisher, growth, pair, queue = sets
    for a, b in ((first, diagnostic), (diagnostic, proposal), (before, publisher)):
        require(a.keys() <= b.keys(), "Test ID disappeared")
        print("New", len(b.keys() - a.keys()), "changed outcomes",
              sorted(k for k in a if a[k] != b[k]))
    require(publisher.keys() <= proposal.keys(), "Unmatched Publisher ID")
    require(all(proposal[k] == publisher[k] == "ok" for k in publisher),
            "Outcomes differ on Publisher subset")
    require(growth.keys() <= pair.keys() <= queue.keys(), "Stage comparison changed")
    together = proposal.keys() & queue.keys()
    print("Coordinator stages", sum(map(len, (growth, pair, queue))),
          "unique", len(growth.keys() | pair.keys() | queue.keys()))
    print("Combined and queue overlap", len(together))
    print("Earlier only", sorted(proposal.keys() - queue.keys()))
    print("Later only", sorted(queue.keys() - proposal.keys()))
    print("Changed results", sorted(k for k in together if proposal[k] != queue[k]))
    print("Names shared by Publisher and the third combined job", len(publisher))
    for key in sorted(proposal):
        if key not in first or first[key] != "ok":
            print(key, *(tests.get(key, "absent") for tests in sets[:3]))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply a directory of archived job logs")
    analyze(Path(sys.argv[1]))
