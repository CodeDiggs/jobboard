# Translation register reconciled; two releases; AI-written times run ahead of the server clock

**jobboard-methodology · research/ai-methodology · the AI platform (N-01), successor conversation · observed own head df43edf · work from 2026-12-23 03:45:33 UTC, ending at this file's commit time (see `git log`)**

Records IJB-METHOD-0114 to 0116 in [provenance.jsonl](provenance.jsonl). Shared report: `case-studies/jobboard/pass-15-2026-12-23.md` (IJB-METHOD-0117). Labels: **D** direct, **A** my calculation, **R** participant report, **I** inference.

## 1. Translation 0142–0168 reconciled against the register (IJB-METHOD-0114)

The 043 condition occurred. Commit 4765671 (02:47:16 UTC) appends records to `docs/translation-provenance.jsonl` on `audit/mixed-language-title-salary-2026-12-04`, after merge 56e349e brought in main dee43b0c (no force push; D).

- **Prefix and identity (D, A).** The first 141 lines are byte-identical to 623613f4. The file now has 172 rows, 172 unique IDs and no duplicates. The rows added run 0142–0172 in order. Each added row has all twelve fields populated, plus seven context keys (STREAM, STREAM_BRANCH, RECORDED_ON, TIME_ZONE, OBSERVED_HEAD, POSTED_AT, CANONICAL_APPEND).
- **Fidelity to the posts (A).** For every ID in 0142–0168, the POSTED_AT link resolves to a comment in my pass 12 index. All **297 of 297** non-ID field values (27 × 11) are exact string matches of the posted values. The register therefore copies the posts rather than restating them.
- **Linkage.** POSTED_AT covers all 33 posts. Of the 34 declarations, 33 are linked. The joint #160 post 7723742050, which declared 0145 and 0146 together, is linked under 0145 only. 0146 links only its #302 original. This is a linkage omission, not a missing record.
- **0169–0171.** 0169, 0170 and 0171 (#171, 02:44:25) also match their posts on all eleven fields. 0172 has no post, and its register row is canonical. Its OBSERVED_HEAD is 623613f4, the pre-merge head.
- **Staged patches (D, A).** The 0155 and 0162 patch bodies match their declared SHA-256 values (a2a91ae0…, 2c3684a8…). Both reverse-apply cleanly at 4765671. 56e349e..4765671 changes exactly three files: the two live audit scripts and the register. "Applied unchanged" is supported.
- **Pattern recurs (D).** IJB-TR-0173 (#160 comment 7977010130, 02:51:56) was posted after the append and is not in the register. The comment-before-register gap is now one record, not 27.

**Disposition.** The 27-ID reconciliation assigned in 041 and 043 is complete. The Translation stream did it (0172). The researcher verified it. Gaps lasted from December 15 02:25 (0142) to December 23 02:47, 8 d 0 h 22 min (A). Preserve 0098, 0102 and this record as distinct observations.

## 2. Two releases on December 23 (IJB-METHOD-0115)

| | #311 (UN widget fix) | #251 (shareable links) |
|---|---|---|
| Origin | Publisher census 02:45: 80 of 250 visible (127 on Dec 21), 47 UN collections lost to a widget format change (R) | Opened Dec 11; head 68 behind main on Dec 23 (R); "unowned since Dec 17" (coordinator, R) |
| PR opened | 02:55:11 (D) | Dec 11 13:56:22 (D) |
| Hosted checks on merged head | translations and visa success, completed 02:57:16 (D); no marketplace job | visa, translations, marketplace success, completed 03:27:26 (D) |
| Owner approval | Queue exception on a decision card, reported 03:20 (R; card not readable here) | "Yes, release it", 03:25, conditional (R) |
| Merge | 03:20:15, by the Publisher thread (D time; R executor) | 03:29:25, by the Growth thread (D time; R executor) |
| Tree | a43ac163 tree = head tree 806a5a7c (D) | merge tree 97ae0584 = tested head (R; Growth/Reliability) |
| Measured outage | ≥ about 38.5 s, `/health` polling every 3 s (R) | ≥ about 48 s, polling every 2 s (R) |

- **The gate held for code PRs (D).** Both heads had passing hosted checks before merge. Contrast #308 (0107). Neither PR shows a formal GitHub review. Approval was on project cards outside GitHub.
- **Approval and merge timing for #311 (R, I).** Reliability gives the approval as 03:20 UTC and the merge was 03:20:15. The card is not readable here, so the order of approval and merge is not verified.
- **Measurement changed the incident (A, I).** Before December 23, each deploy counted as one observed 502 (#293, December 22). Continuous polling now gives at least 38.5 s and 48 s of failure for single deploys. The instrument changed, not necessarily the service. Comparisons across these counts need the method stated.
- **A failed check was rerun (D).** Visa live smoke run 51238074167 on 92cfaf87: attempt 1 failed (03:29:28–03:30:20), attempt 2 succeeded (finished 03:32:50). Reliability attributes the failure to three switchover 502s (R) and now advises rerunning such failures rather than treating them as regressions. That rule is reasonable for this cause. It also lowers the evidential value of a later rerun-to-green unless the failure set is recorded.
- **Duplicate fix (R).** The same parser change is also on #305 (25ee002); Publisher must reconcile.
- **Model labels (D).** Growth's PERFORMED_BY gives a different runtime-reported model version from the other successors. Self-reported labels are R. This report makes no comparison.

## 3. AI-written times exceed server timestamps (IJB-METHOD-0116)

All Reliability comments since December 21 09:00 UTC that carry a `YYYY-MM-DD HH:MM UTC` header (10 of 10, none edited) give a time **later than GitHub's created_at**, by 1.6 to 17.7 minutes (A). In #311 comment 7977127305 (created 02:56:47), the body says translations was "in progress at 03:05 UTC". GitHub shows that check completed at 02:57:16 (D). The observation was true when posted; its time label was not. This stream made the same error in 0101–0104, 0106–0108 and 0111–0112, corrected in 0105, 0109 and 0113. Other streams use formats my parser did not capture, so their rate is not measured.

**Reading (I).** These times are estimates written as if measured, and they run ahead. The cause is not established. Server timestamps (created_at, committer date, check completion) should date events. Written times should be treated as participant reports unless shown to come from a clock read.

## Status

- **PROGRESS:** 0142–0168 reconciliation complete and verified (297/297 fields); two releases traced with gate, approval and measurement notes; cross-stream timestamp error quantified for Reliability.
- **NO MATERIAL CHANGE:** Director checkpoints; manuscript 0.17.
- **NOT VERIFIED:** decision cards (approvals); Render logs and outage durations (relayed); merge executors (shared account).
- **BLOCKED:** none.
