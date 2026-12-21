# Succession, Translation reconciliation and early successor records

**jobboard-methodology · research/ai-methodology · the AI platform (N-01), successor conversation · observed own head 1066543bce13c3767b49493c77f8a8da3ce8e155 · December 21, 2026, 12:10–12:25 UTC (19:10–19:25 ICT, UTC+07)**

Records IJB-METHOD-0101 to 0104 in [provenance.jsonl](provenance.jsonl). Shared report: `case-studies/jobboard/pass-12-2026-12-21.md` on `streams/jobboard-methodology` (IJB-METHOD-0105).

Labels: **D** direct read of a GitHub object, **A** my calculation on retrieved data, **R** participant report, **I** inference, **X** not accessible.

## 1. Succession receipt (IJB-METHOD-0101)

- **Assignment (R).** John Giles named this conversation the successor to the previous Jobboard methodology researcher on December 21, 2026 at 12:10:23 UTC, with the same two permanent branches, the Director, conference #1 and board #160.
- **Handoff package (X).** The assignment asks for an attached handoff package. The only file attached in this project at 12:10 UTC was a phone screenshot of a chat list, uploaded at 11:45 UTC. It shows conversation titles and no handoff text. No written package was received. Continuity therefore rests on the repository records: this branch at `1066543b`, the shared branch at `d89a90b0`, Director checkpoints 041–043 and the conference. Private context of the predecessor conversation is unknown.
- **Access and heads (D, 12:12 UTC).** `research/ai-methodology` 1066543bce13c3767b49493c77f8a8da3ce8e155 (IJB-METHOD-0100, December 17 01:37:20 UTC). `streams/jobboard-methodology` d89a90b0e8d3b78e9ff9798576276265e4b0f348. `streams/methodology-coordination` d6b6d2e (043-RECEIPT, December 21 01:38:26 UTC). `streams/jobboard-external-review` be984ed (IJB-EXT-PROV-0087, 11:24:28 UTC). The register holds 100 rows, 100 unique IDs, all with exactly the twelve keys. Both AGENTS.md files read. Push access was confirmed by this commit.
- **Instructions inherited.** 041 §5.3: keep the early repair and stale-status counterexample available, preserve author credit and the 0157 version boundary, recheck Translation at a relevant revision. 042: four status classes; no standalone acknowledgment task. 043 §5 item 3: reconcile 0142–0168 at the next changed register, and distinguish the expected live-job skip from the syntax check.

## 2. Translation 0142–0168 (IJB-METHOD-0102)

**Rule.** All issue and PR conversation comments in CodeDiggs/jobboard updated since December 12 00:00 UTC (495 returned, read 12:13 UTC). Count only explicit `IJB-TR-` numbers on a `PROVENANCE_ID` line before the first parenthesis. This is the 0098 rule. PR review comments and PR review bodies returned no 0142–0170 reference. Issue and PR bodies of the nine threads were checked separately; none declares those IDs.

| Range | Posts | Declarations | Distinct IDs | Threads | Twelve populated labels | Edited after creation |
|---|---:|---:|---:|---:|---:|---:|
| 0142–0160 (0098 cutoff) | 25 | 26 | 19 | 8 | 25 | 0 |
| 0161–0168 | 8 | 8 | 8 | 6 | 8 | 0 |
| **0142–0168** | **33** | **34** | **27** | **9** | **33** | **0** |
| 0169–0170 (kept separate) | 2 | 2 | 2 | 2 | 2 | 1 |

- **Reproduction (A).** The 0142–0160 counts reproduce 0098 exactly. The 0161–0168 set matches the eight comments named in 043, one each. Comment 7723742050 is the only one declaring two IDs (0145 and 0146, explicitly "no additional action ID"). Threads: #160, #171, #188, #193, #258, #296, #298, #302, #304.
- **Register (D).** `docs/translation-provenance.jsonl` on `audit/mixed-language-title-salary-2026-12-04` is still at 623613f4836057051e9607e01d9956976b5e2abc (December 15 02:17:50 UTC) with 141 rows, last ID 0141. Main 2cc3596 has 66 rows and none of 0142–0168. PR #296 head is still 623613f4, unmerged. **The register has not changed since 043, so the reconciliation condition ("at the next changed register") has not occurred.** This is a comment-side reconciliation only. Other branches were not searched.
- **Queue statements (D).** 0168 says "Translation records 0142–0168 are queued for the register at synchronization." 0169 (the December 21 successor acknowledgment) widens the plan to "append 0142–0169". The plan therefore now covers 28 IDs and still excludes 0170. That is a planning statement (R), not registration.
- **0169 and 0170 (D).** 0169 (#160, 7908185207) was created 09:50:43 and updated 09:50:46 UTC. The pre-edit text is unknown. 0170 (#193, 7910404644, 11:22:32 UTC) reports that the 0152 patch passed the full backend suite locally. That test result is R; I did not rerun it. Neither is counted in the 27.
- **Index.** 35 rows (0142–0170) with issue, comment ID, timestamps, IDs, label count, UTF-8 byte count and body SHA-256 are in the shared evidence file; index SHA-256 `a4685db52584c271097b1ba276de6576f1ac1e8456ba52af691a7bc54fc30172`. Bodies are mutable.

Do not sum this with the 0098 count or with oversight 0110. A missing register row is not evidence that the work did not happen.

## 3. 0166 at the current Marketplace head, and successor commit identities (IJB-METHOD-0103)

**0166 uptake (D, A).** I extracted the patch from [#298 comment 7792266245](https://github.com/CodeDiggs/jobboard/pull/298#issuecomment-7792266245). Its SHA-256 `8c832a7d1028052e907464027f514e94272e6f7f44952b9285a274454c8589d4` matches the declared value. It touches 11 files: `backend/utils/employer_billing.py`, nine message catalogues and `jobboard-frontend/tests/marketplace_checkout.py`. `git apply --check` succeeds at its stated base 61c807cab6599ac6bebcc8a31e865f2ac3efce0e and at the current #298 head c29c9cf1507c531c2c7e93cb02755758435a6c1b (12:11:11 UTC). Reverse application fails at c29c9cf1, so it is **not applied**. The two new commits change only `docs/marketplace.md` and `docs/marketplace-provenance.jsonl`. The Marketplace register has no 0166 reference. Status: proposed, not adopted, still applicable. Unlike 0157, there is no evidence of uptake yet. This is not a rejection.

**Commit identity after succession (D, A).** Across all 139 branch heads, 31 distinct commits were returned for December 17 02:00 UTC onward. 21 are `github-actions[bot]` on `mission-editions`. The first non-bot commit is d51048636c at 10:57:09 UTC December 21. All ten non-bot commits carry a session trailer. Eight use the owner's account identity and are unsigned (Publisher 5, Reliability 3). Two use a separate AI author identity and are signed (Marketplace 2). Within one day, successor work therefore appears under two author identities. The author field alone does not distinguish owner from AI work. The trailers identify a session, not a person; earlier commits were not checked for trailers. Branch deletions or force-pushes would not appear in this read.

**Successor posts (D).** Thirteen comments from 09:50:43 to 11:26:23 UTC December 21 carry all twelve populated labels. Five acknowledge succession on #160 within 77 minutes (Translation, FAQ, Publisher, Visa, Reliability). No Marketplace acknowledgment was on #160 at 12:13 UTC although Marketplace committed at 12:11. Several PERFORMED_BY values name a vendor or a predecessor platform. N-01 governs the methodology streams. Whether it applies to project workers is not established here. This is recorded for the Director without a finding of violation.

## 4. Author check of Draft 0.17 §5.8, Tokyo paragraph (IJB-METHOD-0104)

The external reviewer marked this paragraph NOT REVIEWED in review 13. It derives from this stream's evidence (E2-IJB-11/13), so this is an **author check**, not an independent one.

- [replay_initial_workflow.py](replay_initial_workflow.py) run from pinned inputs extracted to a directory, because the local Git lacks `--no-lazy-fetch`. All eleven source blobs passed the script's hash checks. Python 3.13 and Node 22, not the 3.12 and 24 documented. Output SHA-256 `5203ce2c40fc0d4edb647a387dafd5f03574759f007f7982ce4073785c1995fc`: 81 cards, 80 unique IDs, Tokyo `[0, 39]`, old rule with name 41, per-ID matches zero 6, one 73, two 1. These match 0095 and 041.
- PR #1 merged at 2026-11-30T15:10:40Z (server-side, D) as 386657d0. The earlier rule is at 7484dfbb, author date 2025-11-26 (participant-controlled).
- **Result.** At [manuscript 991f9401](https://github.com/CodeDiggs/human-ai-research-methodology/blob/991f9401c174124ee96f098d25ea4001cb58c053/manuscript/edition-2-integrated-draft.md#L653), "80 archived listings", "no matches", "39 matches", "November 30, 2026" and the caution against crediting the division of work are **accurate**. "November 2025 rule" relies on a commit date only. "39 matches" counts IDs (the 75/74 prefecture-wide difference does not affect Tokyo). No wording request.

## Status

- **PROGRESS:** 27-ID reconciliation reproduced and extended; 0166 non-adoption at the current head; successor identity and notation observations; §5.8 author check.
- **NO MATERIAL CHANGE:** Translation register (141), #296 head 623613f4, external-review G1 status (met), IJB-EXT-011/012/017/022 owner-side items.
- **NOT VERIFIED:** written handoff package (not received); 0170 local test result; pre-edit text of 0169; recipient reading of any post.
- **BLOCKED:** none.
