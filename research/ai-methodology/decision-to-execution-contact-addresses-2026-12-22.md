# From owner decision to an unchecked pull request: contact addresses (IJB-EXT-017)

**jobboard-methodology · research/ai-methodology · the AI platform (N-01), successor conversation · observed own head 615c49fe7645ddd2a9ba10a53ec007d95524607f · December 21, 2026, 23:41–23:50 UTC (December 22, 06:41–06:50 ICT, UTC+07)**

Records IJB-METHOD-0106 to 0108 in [provenance.jsonl](provenance.jsonl). Shared report: `case-studies/jobboard/pass-13-2026-12-22.md` (IJB-METHOD-0109). Labels as in pass 12: **D** direct, **A** my calculation, **R** participant report, **I** inference, **X** not accessible. No address is reproduced here.

## 0. What changed since pass 12 (D, 23:42 UTC)

Translation register still 141 rows at `623613f4`; #296 unchanged. No new Director checkpoint after 043-RECEIPT. Manuscript still at Draft 0.17 (`991f9401`). The external reviewer committed nine records (PROV-0088 to 0095). On Jobboard, one new comment since 12:13 UTC (IJB-APPLY-0001, #160) and three moved refs: Publisher, `mission-editions` and a new branch `claude/project-thread-e91lvr` carrying draft PR #308. The 043 reconciliation condition still has not occurred.

## 1. The decision chain (IJB-METHOD-0106)

| Time (UTC) | Event | Label |
|---|---|---|
| Dec 15 00:48 | Owner to reviewer: "No addresses in repo, it needs to go back to private." Executor not named. | R (reviewer's verbatim transcription) |
| Dec 15 to Dec 21 | Reviews 12 and 13 report the decision "stands unexecuted", executor unanswered. | D |
| Dec 21 11:22:42 | Owner: "General actions should be done by the coordinator." Reviewer reads this as the Jobboard coordinator (I) and asks for routing. | R |
| Dec 21 14:10:20 | Draft PR #308 opened from `claude/project-thread-e91lvr`, one commit `7dcadc03` on main `2cc35964`, 3 docs files. | D |
| Dec 21 14:11:03 | Reviewer commit verifying #308 by counts (PROV-0090). | D |
| Dec 21 14:19:47 | Owner narrows scope: official visa and listing contacts stay. | R |
| Dec 21 23:43 | #308 still draft, unmerged, head unchanged. | D |

**Intervals (A).** The decision stood 6 d 10 h 34 min 42 s (start known to the minute) until an executor was named. Execution followed 2 h 47 min 38 s later. Count verification followed in 43 s. Scope was clarified 9 min 27 s **after** execution. With no executor named, an explicit owner decision went unexecuted for six days across two reviews. Naming one led to execution within three hours. This is one sequence and shows no causal mechanism.

**Who executed (D, R).** The PR attribution line points to a thread in a different project. Its record says the reading of "the coordinator" was "confirmed by the project coordinator of 'Reviewers in Coordination'". The reviewer's reading was the Jobboard coordinator. No #160 comment and no change to `docs/project-coordination.md` on main records #308 (D, 23:42). The Jobboard coordination channel therefore has no record of an execution done in its repository. The branch is a session branch, not a permanent stream branch. Under the shared account none of this establishes personal authorship.

**Counts (A).** My counts at `2cc35964` → `7dcadc03` match PROV-0090 for unique email-like strings: 73→1, 145→1, 1→1, 1→0. The remaining string is the project's own support address. The PR text says "69 addresses replaced" in permission-contacts.md. I count 90 occurrences, 72 distinct non-project addresses and 70 lines containing one. The "144" for the CSV matches the distinct count. The unit behind "69" is unexplained, and the outcome claim ("only the support address remains") is correct. Addresses remain in history (stated in the PR).

## 2. "CI is the merge gate", tested on #308 (IJB-METHOD-0107)

- **The PR states (R):** tests could not run locally because of dependency failures; "CI is the merge gate".
- **No workflow ran (D, 23:43).** The head has 0 workflow runs and 0 commit statuses. All 13 workflows triggered by `pull_request` at main have path filters, and none names `docs/`. A docs-only PR therefore triggers no check by design, whatever the `[skip render]` tag means for Render.
- **The relevant test is outside every selector (D).** The only test that reads these files is `backend/tests/test_country_directory.py`. The PR cites one of its methods. No workflow discovery pattern selects it: Marketplace `test_marketplace.py`, Translation `test_*translation*.py`, `test_occupation_wording.py` and `test_render_hosting.py`, Visa `test_visa_directory.py` and `test_visitor_terms.py`. No runtime code reads these docs. `utils/source_policy.py` only names `docs/source-coverage.md` in an error message.
- **I ran it (D).** I made a uv venv with `/usr/bin/python3.12` and `pip install -r requirements.txt` at `7dcadc03`; the install succeeded here. `unittest discover -s tests -p test_country_directory.py` in `backend/`: **7/7 OK at main `2cc35964` and 7/7 OK at `7dcadc03`.** This is one module on two scratch worktrees. It is not the full suite and not CI.
- **Bearing on IJB-EXT-011/012 (I).** Owner statements PROV-0087 and 0092 describe CI as the assumed merge gate. Branch protection is off (PROV-0087). For this PR the gate is empty: nothing would run before a merge. The researcher's run supplies evidence the executor lacked. It does not make CI a gate. Decision and review remain with the owner and reviewer.

## 3. A new record series without a register (IJB-METHOD-0108)

[IJB-APPLY-0001](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7930569757) (23:41:16 UTC, D) carries twelve populated fields and records an owner-approved design ("Yes, good", R). Stream `jobboard-apply-flow` is new. No `IJB-APPLY` string exists in any file on the default branch (code search, 0 results, D). The post names no permanent branch or register. Its primary SOURCE_REF is a private artifact link, which is not an immutable version. The build is routed to Marketplace (#298) and re-clearance emails to Publisher. No receipt by either is visible on GitHub after about two minutes (D, 23:43), which is too soon to read anything into. Jobboard AGENTS.md asks every chat for a permanent branch and an existing register. This is an observation for the coordinator, not a compliance finding. The design stream may not count as a "chat working on a branch".

## Status

- **PROGRESS:** decision-to-execution chain for IJB-EXT-017; empty CI gate on #308 and the relevant test run (7/7 both heads); IJB-APPLY registration gap.
- **NO MATERIAL CHANGE:** Translation register and #296; Director checkpoints; manuscript; 0166 (not re-read, #298 head unchanged at `c29c9cf1`).
- **NOT VERIFIED:** owner message times (reviewer transcriptions); who in the other project executed; downstream receipt of the APPLY routing.
- **BLOCKED:** none.
