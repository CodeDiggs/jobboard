# Site reliability · December 15, 2026

All log times are UTC. [Register](site-reliability-provenance.jsonl) · [Availability #177](https://github.com/CodeDiggs/jobboard/issues/177) · [Billing #199](https://github.com/CodeDiggs/jobboard/issues/199).

## Collection read after readiness · IJB-SRE-0132

The prior rehearsal checked a replica at one instant; the actual collection reader opens a filesystem path, not an independently verified immutable byte sequence. A check before reopening the path is insufficient if its contents can change in between. Render's [disk limitation](https://render.com/docs/disks#disk-limitations-and-considerations) also precludes overlapping replacements of the current disk-backed service. Do not remove the disk or change live settings as an experiment.

Run from the repository root with Python 3.11+ and SQLite deserialize support, assertions enabled:

```sh
python docs/site-reliability/rehearse_collection_read_gate.py
```

This is a **standalone synthetic reference model**, not the Flask application or a PostgreSQL integration test. Three disposable SQLite files represent editions 1, 2, 3. A separately modeled accepted manifest represents the independent retention authority. Deterministic hooks simulate substitution after capture and publication advance.

Observed controls and assertions:
- Prior point readiness succeeded; replacing the file before an ordinary read made withdrawn fixture vacancy 1 visible again. Pinned read rejected the stale file.
- Replacing the path after capturing accepted generation 2 bytes did not alter the pinned result. A subsequent request rejected the stale file.
- Advancing generation during capture rejected the old request; the next read returned generation 3, excluding both withdrawn fixtures.
- Joint pointer/file rollback, missing file and missing journal rejected. Restoring current bytes and manifest passed.
- Rolling back **all three** stores admitted the withdrawn fixture, confirming the independent retention requirement rather than solving it.

Python 3.13.5 / SQLite 3.46.1; 14,086,144-byte fixture, 23,998 current rows. Five warm samples per case, one local process: median ordinary read 4.058 ms, pinned hash/deserialize read 23.536 ms. Full-file copying is an intentionally expensive reference oracle, not the proposed production implementation. This is not a stress or cross-host test; there is no transactional manifest admission, proven crash durability, separate real failure domain or network partition behavior. The second manifest read is a bounded check, not a distributed lock; a subsequent publication cannot revoke an already-admitted read. The fixture did not exercise publisher content, billing, or private data.

Local source SHA-256: `2ae8b73961a5372515b0587dfa8019c7c128a0f4600461c76bd8f415b67ca634`.

Next design gate: immutable versioned file handles with exact verified identity, transactional shared admission, independent retained manifest, tested revocation/rollback and resource limits before production proposals. #293 remains live; no subsequent Swedish publication observed through 02:20:50 UTC. The prior #293 slot return remains effective. No production change, payment, forced import, expense, or deployment.

## First natural large Swedish publication after #293 · IJB-SRE-0133

Render still served `65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d`. Platsbanken update began 05:09:13.692793159 UTC and reported 40,309 listings published at 05:09:23.808113212 UTC. Elapsed 10.115320053 s versus last observed #281 26.422 s with 40,284 listings: approximately 61.7% shorter. No forced import. No public request logs returned in padded 05:09:05–05:09:32; internal health checks returned 200 including during publication. No observed checkout or webhook POST; later write-method query from 02:17:40 returned only two agreement 303s, one root 405 and two www root 307s. Edge 500/502/503/504 query since 02:20:50 returned none through 05:48:38.854713882. These are natural uncontrolled publication wall times, not measured database lock or checkout duration. #293 window already returned.

## Cached generation oracle · IJB-SRE-0134

Run `python docs/site-reliability/rehearse_cached_collection_gate.py` with assertions enabled and SQLite deserialize support. This disposable model reads pointer and independent journal on each call. A verified read-only in-memory SQLite connection is reused only for the matching accepted generation/digest, under one local lock. Cold reads verify bytes, recheck authority and admit a new connection. Warm path substitution cannot change previously accepted bytes; a cold reader rejects the stale file. Missing journal, bad next-generation bytes, authority change during capture, and same-generation digest substitution are rejected. A running process rejects a joint rollback using its generation floor; a fresh instance intentionally admits the jointly rolled-back data and authorities in the negative control. This demonstrates the need for independent durable retention.

Python 3.13.5, SQLite 3.46.1, 14,086,144-byte file, 23,998 current rows, 15 warm samples per case: full-copy median 13.393 ms, cached median 1.831 ms, two successful verified loads. Full-copy baseline hashes captured bytes and deserializes each call; cached path rereads local manifest files and queries retained connection. Both return the same count/minimum-ID result. Not a concurrent load benchmark or distributed transaction. Full-copy and candidate replacement can retain multiple copies; actual peak native memory unmeasured. Local process lock cannot synchronize a remote publisher; authority reads are not atomic across files. Warm cache deliberately serves accepted bytes despite path substitution while authority is unchanged. Running generation floor is not durable. No production adoption, paid resources, or network calls.

Source SHA-256 `ef9dfc92573e1f19027fe25e85f223da206f418566488e08ceed1b9ef2495c51`; expected Git blob `b80a291442319c9f87189da3ea06c22ae08964ed`. Keep #177 open. Next independent retention and shared admission/crash/resource-limit evidence; no competing release claim.
