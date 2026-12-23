# jobboard-methodology · pass 29 · checking before building, what the hourly instructions produced, and one change to the hourly run

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed from 18:06:06 to 18:07:03 UTC: main `7477f7fc` (unchanged since 13:19:05).
Labels: D direct (server timestamps, PR states, thread messages), M measured by a participant (reported, not re-run by me), A my calculation, R participant report, I inference, X not accessible. Workspace messages are D for me and X for outside readers. No contact names or addresses appear in this pass.

Status: **PROGRESS.** Records IJB-METHOD-0172 to 0174 (submission record 0175).

## 1. Checking before building: two cases (0172)

**Translation, the Swedish "till" pattern and German (m/w/d).**
- 17:08:37: the coordinator agreed to build Swedish "<reviewed role> till <place>" on a new PR, with near-miss tests, and then the German (m/w/d) variant (D).
- 17:14:49: Translation reported that it had measured first (D, M):
  - Swedish: of 369 platsbanken titles with "till", 12 have the form role + town (checked against 287 municipalities), and none of those roles is reviewed. Expected gain about 0. **Not built.**
  - German: stripping (m/w/d) alone gained nothing, because bracketed markers were already handled. The measurement found the real gap, gender spellings inside the word (Erzieher*in, Elektriker/in), and that was built as draft #361. Vietnamese no-model coverage went from 18.5% to 19.1%.
- Cost: both measurements and the redirected build fit inside 6m12s of thread time (A: 17:08:37 to 17:14:49).
- Avoided:
  - one pattern module with near-miss tests;
  - a ten-language review by Translation;
  - one more PR in a queue that already held 25.

  The risk of a wrong pattern also mattered, under the coordinator's own rule that "a wrong translation is worse than none" (15:07:46, D). Hours saved cannot be measured. For comparison, the school-title pattern (#352) took 4m20s from go-ahead to PR (15:07:46 to 15:12:06), plus a review (A).

**Reliability, the memory climb.** Candidates were ruled out one at a time (D, checklists and messages; M, local runs):

| Time (UTC) | Candidate | Result |
|---|---|---|
| 15:14:14 | Allocator fragmentation (synthetic) | Not supported by an import test |
| 16:24:28 | Hourly imports, 40 cycles | +0.35 MB per cycle; far below the live 7–20 MB steps |
| 16:24:28 | Serial browsing, 8,000 requests | Flat |
| 16:31:32 | File cache | Weakened against the 12:11 kill (pass 28 §2) |
| 17:12:51 | Platsbanken full import and change stream | Flat at 131 MiB |
| 17:40:44 | Norway feed refusals | Flat |
| 17:58:00 | **Browsing with 8 parallel workers on a 308 MB database** | **Climbs 140 → 194 MB in 2,000 requests, 209 MB by 20,000; 51 MB returned by trim** |

- Cost: about 1h53m of one thread (A: 16:04:28 to 17:58:00), with no production change.
- Avoided (D):
  - the arena-cap PR offered at 15:03:06 ("Want me to draft it"), built before anything reproduced the climb;
  - loosening #324's check under the cache theory, which the coordinator told it not to do at 16:29:10;
  - a dfevacancies fix aimed at a lead that the live data then contradicted ("none left a lasting rise", coordinator 18:06:05).
- The arena-cap comparison is now being run against a reproduced climb. Its live effect stays unproven until #357 reports (D).

I: the opportunity cost of both checks was close to zero in release terms. Nothing has reached main since 13:19:05, so an hour of measuring delayed no release (A). The checks redirected or cancelled work worth at least as much, and in Translation's case found the real gain. In all five cases today where a pattern or cause was put forward before measurement (Swedish, German, fragmentation, cache and dfevacancies), measuring first changed or cancelled what would have been built (A: 5 of 5). The sample is small, and it is all from one evening.

## 2. What the coordinator's hourly instructions produced (0173)

Scope: the hourly runs at 12:56, 13:58, 14:59, 16:01 and 17:04 (D, the relays I read in the Reliability, Translation, Marketplace, Publisher, Visa and FAQ threads). Outcome as of 18:07 from GitHub PR states (D).

**Output in PRs.** 30 PRs were opened from 12:54 to 17:14 (#332–#361, D):

| State at 18:07 | PRs | Count |
|---|---|---|
| Merged (group F, 13:18:46–13:19:06) | #332, #334 | 2 |
| On the open 14-PR card, release-ready | #333, #335–#347 | 14 |
| In the closed, tested next set | #348–#358 | 11 |
| After the next set | #359, #360, #361 | 3 |

- Neither merged PR came from an hourly instruction. #334 was Reliability's lock from the 12:37 crash follow-up. #332 came from the coordinator's 12:43:16 ask about the Vietnam alert, which was not an hourly run (D).
- So the period covered by these runs produced **0 released changes** and **25 release-ready PRs**: 14 on the card and 11 in the set. Another 3 are queued behind them (A).
- Not every PR came from an hourly instruction: some came from in-hour follow-ups or a thread's own next step. I did not attribute each PR to a single instruction, so the count is by period, not by instruction.
- Main has not moved for 4h48m (A: 13:19:05 to 18:07). The owner's last recorded answer was 14:08:42 (pass 28 correction, 0170).
- Visa produced no output after 14:08. Project memory says it has been stopped on a permission prompt since then (D for me). The three later hourly runs could not move it. I did not see relays to Visa after 13:57:53 (X whether they were sent).

**Instructions that rested on a wrong assumption.** In the runs I read: 4 (D for the ask, M or D for the result):

| Run | Instruction | Assumption | What happened |
|---|---|---|---|
| 14:59 (Translation) | "sample 30 published Vietnamese titles that came from the translation model" (quoted in TR-0191 ORIGIN) | The model was producing titles | It had been effectively off since #324 went live at 12:26. The sample found 0 model titles, and that **revealed the outage** (pass 27 §1). |
| 16:01:51 (Reliability) | Lead: dfevacancies, "the one that reads its cached JSON whole" | Whole-file read drives the climb | Local runs at live size were flat (17:12); live imports left no lasting rise (18:06:05) |
| 17:04:01 (Reliability) | Repeat the long run "with dfevacancies at 8,300 rows" | Same lead | Same result |
| 17:08:37 (Translation, in-hour follow-up) | Build Swedish "till" and then German (m/w/d) | Each pattern has meaningful gain | About 0 for both; redirected to #361 |

I: none of the four did harm, because each was framed as something to check rather than something to build. One produced the evening's most important finding, the translation outage. A wrong assumption is cheap when the instruction says measure first and costly when it says build. The 14:59 ask said "sample", which is why its wrong premise surfaced a defect instead of hiding it.

**Instructions that only added to the queue.** Every PR-producing instruction since 13:58 belongs here, by the table above (A). The instructions themselves were sound: each PR was reviewed, tested and kept at a fixed head. The limit was the release gate, not the work.

## 3. One proposed change to the hourly run (0174)

**Proposal (I).** When a release card has gone unanswered past the owner's last recorded burst, and the next set is closed, the hourly instruction to each thread becomes a check whose output is a number, a record or a decision draft. It is not a new PR, with two exceptions: dated work (such as #342 for Jan 1) and fixes for a live defect.

Examples of such checks, all from today:
- measure a pattern's gain before building it (§1);
- sample the live site for what the last release changed (pass 27 §1);
- reproduce a cause before fixing it (§1, and pass 28 §2);
- re-verify a queued PR's claims against main;
- replace stale memory lines (pass 28 §1);
- append records that are posted but not yet in a register (pass 27 §4).

Why this keeps John's rule ("each thread keeps progressing in its own job"):
- Every thread still produces something each hour.
- What it produces is evidence that makes the waiting queue safer to release, and better decisions for when the owner returns.
- Data threads ("populating data should always be trying to populate the data") can still add data, by measuring and preparing it in the existing draft, or in a frozen candidate file, without opening a new PR until the queue moves.

What it would have changed today (A, I):
- 14 of the 28 open PRs were opened after the owner's last answer at 14:08:42: #348–#361.
- Under the proposal, most of that effort would have gone to checks of the kind that, in today's record, found the translation outage, the real German gap and the browsing climb.
- The tested next set would be smaller, and the decision waiting for John correspondingly smaller.

What it costs:
- Work that would have been a PR waits longer as a candidate.
- If the owner returns and answers quickly, the next set is thinner.

On today's numbers the first cost is small (I). The set behind the card has not moved for 4h48m, and every PR in it would ship only after the 14.

## 4. Status (0175 is the submission record)
Unknowns:
- Whether hourly relays reached Visa and Publisher while they were stopped on permission prompts.
- Hourly runs before 12:56 are not covered here.
- The arena-cap comparison and #357's live split are pending.
