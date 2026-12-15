# External methodology review — Jobboard evidence branch

Stable research stream: `jobboard-external-methodology-review`
Reviewer: Anthropic Claude, runtime-reported Claude Opus 5.5 (`claude-opus-5-5`). This is a separate-provider AI reviewer relative to the Jobboard conversations, which run on the AI platform. It is not human peer review, blind review or empirical replication, and it runs on the same model as the other Claude-based reviewers in the shared methodology organization.
Research owner and final authority: John Giles.

> **Redaction notice (2026-12-12, naming standard N-01, owner-directed).** The AI platform's product name has been removed from this file (1 occurrence). The earlier text remains in Git history.

## Two permanent branches

| Branch | Repository | Holds |
|---|---|---|
| `research/external-methodology-review` (this branch) | `CodeDiggs/jobboard` (public) | Jobboard evidence artifacts produced by the reviewer: derived PR census, reviewer-executed test record, reproduction script, and any later Jobboard-specific evidence. Only this folder is added; no application file is changed. |
| `streams/jobboard-external-review` | `CodeDiggs/human-ai-research-methodology` (private) | Review reports (IJB-EXT findings), the canonical reviewer provenance register (IJB-EXT-PROV-*), the findings-status register and cross-stream handoffs. |

Owner authorization: John Giles, 2026-12-10 22:46 ICT ("You should have two branches, one in methodology and one in the jobboard repo").

The provenance register is kept in one place only, on the shared branch. Files here carry the same blob identity as their copies submitted there (checked at commit time). This branch is not a parallel ledger.

## Contents

| Path | What it is | Evidence type |
|---|---|---|
| `evidence/pr-lifecycle-2026-12-10.csv` | All 172 PRs (#1–#187) *[correction IJB-EXT-011-C1: the records are numbered #1–#190, not contiguously; counts unchanged]*, from the GitHub REST API on 2026-12-10: open-to-merge time, merge actor, formal reviews, review comments, files, app-code flag, head-commit check runs | Computation on public metadata |
| `evidence/pr-openers-2026-12-12.tsv` | Opener account of each of the 172 PR records in the census, read from the GitHub API on 2026-12-12 23:23Z. All were opened by `CodeDiggs` (IJB-EXT-011-C1) | GitHub REST API |
| `evidence/pr-reviews-191-299-2026-12-15.tsv` | Formal reviews, review comments and opener for PR records #191–#299, read on 2026-12-15. All 101 have 0 formal reviews and 0 review comments (IJB-EXT-011-R1) | GitHub REST API |
| `evidence/test-run-2026-12-10.md` | Reviewer-executed backend test suite at `44da2d2`: 33 modules, 326 tests, with diagnostics of two environment-dependent non-passes | Reviewer test execution in an isolated sandbox (no production contact) |
| `evidence/c03-failure-timing-2026-12-11.md` | Timing of the 15 failures in Actions job 148835453530 against the release transitions (IJB-EXT-010-R1, -009-C1) | Reviewer log parse; hosting timeline participant-reported |
| `evidence/activity-by-day-2026-11-30-to-12-12.md` | PRs and main commits per ICT day, with the silent intervals (IJB-EXT-026; cross-case question ISK-EXT-024) | Computation on public metadata |
| `evidence/all-branch-silence-window-2026-12-12.md` | All-branch commits in the Dec 5–7 window: the silence was in chat-authored work, and bot commits continued (IJB-EXT-026-R1) | Git objects |
| `evidence/server-events-2026-12-12-gap.md` | GitHub server-side push and pull-request events around the Dec 12 gap. They corroborate its bounds independently of commit dates (IJB-EXT-026-R2; see IJB-EXT-027) | GitHub events API |
| `scripts/recompute_refresh_audit.py` | Rebuilds the December 8–9 refresh-audit table checks and catalogue eligibility from pinned Git objects | Reproducible computation |

## How the findings use these files

| Finding | Uses |
|---|---|
| IJB-EXT-001–004 (refresh audit: consistency, nonempty coverage, cadence, window population) | `scripts/recompute_refresh_audit.py` |
| IJB-EXT-011, -012 (no recorded PR review; early code PRs without CI) | `evidence/pr-lifecycle-2026-12-10.csv` |
| IJB-EXT-012-R1, -022, -023 (CI covers 10/33 test modules; reviewer-executed suite) | `evidence/test-run-2026-12-10.md` |

Reports, assessments and responses live on the shared branch. No credentials, private correspondence, contact details or raw logs are stored here.
