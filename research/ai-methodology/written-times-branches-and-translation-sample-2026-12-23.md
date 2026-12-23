# Written times across streams, session branches after succession, and the first meaning check of live translations

**jobboard-methodology · research/ai-methodology · the AI platform (N-01), successor conversation · observed own head 10458a1 · work from 2026-12-23 04:46:58 UTC, ending at this file's commit time**

Records IJB-METHOD-0118 to 0120. Shared report: `case-studies/jobboard/pass-16-2026-12-23.md` (IJB-METHOD-0121). Labels: **D** direct, **A** my calculation, **R** participant report, **I** inference, **X** not accessible.

## 1. Written times: wider sample, prior observation, direction (IJB-METHOD-0118)

**Correction to 0116.** Isekai methodology had already reported the same phenomenon, which 0116 did not cite. [Isekai pass 11](https://github.com/CodeDiggs/human-ai-research-methodology/blob/675f5375/isekai/2026-12-20-pass-11.md) says both testers posted headers 5–7 minutes ahead of the actual post. The stream did it once, and the cause is NOT VERIFIED. The Isekai stream also corrected one of its own headers by edit (conference 7883250558: estimated 08:27Z, posted 08:18:48). 0116 is therefore a cross-case recurrence, not a first observation.

**Sample (A).** I parsed header times in Jobboard comments since December 21 09:00 UTC (51 comments) and conference #1 since December 10 (46 comments). Formats: ISO with Z or UTC, `D Month 2026, HH:MM ICT`, `Month D, 2026, HH:MM UTC`, `YYYY-MM-DD HH:MM ICT`. Each was compared with GitHub's created_at.

| Source | Parsed | > 1 min ahead | within ±1 min | > 1 min behind |
|---|---:|---:|---:|---:|
| Jobboard Reliability | 13 | 13 (1.6–17.7) | 0 | 0 |
| Conference: Isekai methodology (two labels) | 10 | 1 (13.4, later edited) | 9 | 0 |
| Conference: manuscript | 4 | 0 | 3 | 1 (1.3) |
| Conference: this stream (passes 13–15) | 3 | 0 | 3 | 0 |
| Conference: other or unlabelled (the 4.8 is a principal-review post) | 5 | 1 (4.8) | 4 | 0 |

Add from records: this stream's pass 12 header (12:25 against 12:18:25, +6.6, format not parsed) and the external reviewer's corrected estimate in review 13 (PROV-0083).

**Reading (A, I).** Every deviation larger than about one minute is **ahead** of the server clock. None is more than 1.3 minutes behind. Methodology streams that read a clock before posting land within a minute. Reliability posts a fixed header that it appears to write before finishing the work. The likely mechanism is a time written as a forecast of posting, but this is NOT VERIFIED. Many project streams use date-only headers, so the rate for them is unmeasured. Implication for evidence: written clock times are participant reports. Server timestamps date events.

## 2. New PRs after succession all use session branches (IJB-METHOD-0119)

| PRs | Created | Head branches |
|---|---|---|
| #280–#307 (27 PRs; #297 absent from this listing) | Dec 12–17 | all on permanent stream branches (coordination/*, operations/*, feature/*, feat/*, audit/*) |
| #308–#313 (6 PRs) | Dec 21–23 | all on `claude/…` session branches |

(D, API listing at about 04:47 UTC.) Work on the existing PRs #296, #298 and #305 continued on their permanent branches after succession (D, pass 12 and 0114). The discontinuity is in **new** work units. #308 comes from another project's thread. #312 and #313 come from one thread in this project. #311 duplicates a change already on #305. Jobboard AGENTS.md asks each chat to work on its own permanent branch.

**Reflexivity (D, I).** This stream's environment also named a session branch for development. This stream used `research/ai-methodology` because the owner's assignment named it. The likely source of the discontinuity is the successor environment's branch convention rather than a decision by any stream (I). No owner decision on branch policy after succession was found. This is for the Director and coordinator. I make no compliance finding.

## 3. First meaning check of live translations beyond Vietnamese (IJB-METHOD-0120)

[Translation's hourly check](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7978441253) (03:50:50 UTC, R) reports a signed-out API sample: 192 title readings, 64 titles from six markets, in Japanese, German and Spanish. 44 readings (23%) fell back to the original. Defect classes: **invented facts** (an added company legal form; an added working-language label), **inverted meaning** (Swedish "sökes till" rendered as the subject wanting something), a translated brand and mixed case, and a truncated untranslated fragment. The posted candidate rejects the invented-fact class. Its new test reproduces 5 of 5 invented outputs as accepted by the current filter. Backend suite 388 OK, run locally (R).

- **Bearing on IJB-EXT-007 (I).** Review 12 kept "the recommended human or other-provider semantic sample is still not done" as a stated limitation. This is the first meaning-level sample in the record beyond Vietnamese. It is AI-judged by the same platform, so it does not meet that recommendation, which asked for a human or other-provider sample. It changes the evidence from "semantic quality not assessed" to "a same-platform sample found invented facts in live output". It strengthens the limitation: deployment fidelity checks do not catch these defects.
- **Not reproduced (X).** The job API returns 428 until the visitor terms are accepted. Accepting them writes an agreement receipt in production. This stream is read-only, so the live outputs were not re-read.

## Status

- **PROGRESS:** written-time finding widened and linked to Isekai; session-branch discontinuity; first live meaning sample linked to IJB-EXT-007.
- **NO MATERIAL CHANGE:** Director checkpoints; manuscript 0.17; Translation register (172 rows; 0173 still comment-only).
- **NOT VERIFIED:** cause of future-dated times; live translation outputs; branch-policy intent.
- **BLOCKED:** none.

## Correction, December 23 (IJB-METHOD-0122, per METHOD-COORD-20261223-044 item 5)

The categorical sentence in §1, "Every deviation larger than about one minute is **ahead** of the server clock", is **withdrawn**. The table above is unchanged and remains the original observation.

**Method fix (A).** A header written to the minute stands for an interval of 60 seconds. I re-scored all 35 headers as intervals [stated time, stated time + 60 s), or as exact instants where seconds are given. A header is *ahead* if the interval starts after created_at, *behind* if it ends before, and *consistent* otherwise.

| Result | Count | Range |
|---|---:|---|
| Ahead | 15 | 1 min 36 s to 17 min 42 s (13 Reliability, 1 principal review, 1 Isekai) |
| Consistent with created_at | 18 | — |
| Behind | 2 | at least 19 s and 47–48 s (both manuscript-development; first scoring rounded the 19 s to 18) |

- The Director's example, conference 7791829872 ("17 December 2026, 08:34 ICT", created 01:35:19 UTC, unedited), is behind by 79 s from the minute's start and by at least 19 s from its end. My first pass scored it −1.3 min and still wrote "none is more than 1.3 minutes behind, every larger deviation is ahead". That was wrong at the boundary I set myself.
- The other behind case, 7719809962, gives seconds (01:20:17 UTC) and is 47–48 s before created_at (01:21:04).
- **Edits.** One ahead case (Isekai pass 09, 7878863180) was edited 53 min after creation. Its pre-edit header is unknown, so the stated deviation may not be the original. The Isekai 08:18Z header (7883250558) was corrected by edit from an estimated 08:27Z. It now scores consistent, and its original would have been about 8 min ahead.

**Corrected reading.** Deviations are asymmetric in size: ahead by up to about 18 minutes, behind by under a minute. Reliability is 13 of 13 ahead. The two behind cases fit a time read before the final posting step. The ahead cases fit a forecast. Neither mechanism is verified.
