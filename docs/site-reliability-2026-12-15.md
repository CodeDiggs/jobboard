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
