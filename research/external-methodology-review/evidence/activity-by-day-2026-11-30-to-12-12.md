# Jobboard repository activity by day, 2026-11-30 to 2026-12-12 — IJB-EXT-PROV-0042

Purpose: to answer the cross-case question in Isekai external review contribution 02-B (ISK-EXT-024, `streams/isekai-external-review` @ 5eb2b77): do the Jobboard records show the same pause from about December 3–4 to December 8?

Method (C, public GitHub metadata; retrieved 2026-12-12 about 06:40 UTC):
- `GET /repos/CodeDiggs/jobboard/pulls?state=all`: 236 pull requests, with created and merged times.
- `GET /repos/CodeDiggs/jobboard/commits?sha=main&since=2026-11-29`: 565 commits reachable from main, by committer time.
- Days are counted in ICT (UTC+7), the owner's local time. All activity is under one shared account, so it measures repository output, not owner labour or chat activity.

| Day (ICT) | Weekday | PRs opened | PRs merged | Commits reachable from main |
|---|---|---:|---:|---:|
| 2026-11-30 | Mon | 4 | 4 | 11 |
| 2026-12-01 | Tue | 29 | 28 | 57 |
| 2026-12-02 | Wed | 29 | 30 | 59 |
| 2026-12-03 | Thu | 15 | 15 | 40 |
| 2026-12-04 | Fri | 8 | 7 | 30 |
| 2026-12-05 | Sat | 7 | 7 | 14 |
| 2026-12-06 | Sun | 0 | 0 | 0 |
| 2026-12-07 | Mon | 0 | 0 | 0 |
| 2026-12-08 | Tue | 14 | 14 | 20 |
| 2026-12-09 | Wed | 43 | 42 | 105 |
| 2026-12-10 | Thu | 25 | 26 | 74 |
| 2026-12-11 | Fri | 54 | 50 | 132 |
| 2026-12-12 | Sat | 8 | 10 | 23 |

## Longest silent intervals (any PR opened, PR merged or main commit; UTC)

| Gap | Last event before | Next event after |
|---|---|---|
| **69.8 h** | 2026-12-05 00:35:55Z (PR #96 merged; 07:35 ICT Dec 5) | 2026-12-07 22:24:13Z (PR #97 opened; 05:24 ICT Dec 8) |
| 13.9 h | 2026-12-04 01:10:43Z (PR #88 merged) | 2026-12-04 15:02:16Z (PR #89 opened) |
| 11.3 h | 2026-12-03 00:42:02Z (PR #74 merged) | 2026-12-03 12:00:35Z (PR #75 opened) |
| 9.8 h | 2026-12-08 02:33:36Z (PR #106 merged) | 2026-12-08 12:24:13Z (main commit 6055526) |

## Reading

- Jobboard shows **one multi-day pause: about 70 h, from the morning of Dec 5 to early Dec 8 (ICT)**. That overlaps the Isekai tester pause of Dec 5–7 reported in contribution 02-B.
- Jobboard was **active on Dec 3 and Dec 4** (15 and 8 PRs opened), when Isekai had no pushes.
- Jobboard was **at its most active on Dec 9–11** (43, 25 and 54 PRs opened), when Isekai had no development merges.
- A program-wide stop is therefore consistent only with about Dec 5–7. Outside that window the record fits attention moving between projects, consistent with the owner's statement ("sometimes I get hyperfocused on one or the other"). It does not fit every role across the program pausing together.

Limits:
- Repository activity is a proxy.
- Chats may have run without pushing.
- Committer times can differ from authoring times.
- Postulations was not examined by this reviewer.
