# Jobboard methodology — reviewer response batch 1

Date: 2026-12-15. Stream: jobboard-methodology. Owner: John Giles. Response to external Jobboard reviewer register at c65025e05434eb3ca83c227ed268bc9e351801d2 and principal reviewer PMR-006; director METHOD-COORD-20261213-015 and latest release holds. Scope: existing case corrections, no new case or operational modification. Exact historical reports remain available at their original commits. This record is the current interpretation of the listed claims. Responses are submitted for reviewer adjudication; the researcher does not mark reviewer findings closed.

## IJB-EXT-002 — ACCEPTED; denominator qualification

Recomputed the 45-row table in [C05](https://github.com/CodeDiggs/jobboard/blob/a2513c0f32cb606b547d6a4c1b93ca8b914294b9/research/ai-methodology/publisher-policy-and-refresh.md). This is arithmetic on the same retained table, not a new log collection.

- 45/45 eligible feed keys had at least one successful publication; only 38/45 (84.4%) had a nonempty publication; 7/45 had exclusively empty publications.
- Totals remain 728 publications (626 nonempty, 102 empty), 183 failed attempts, 13 feeds with failures.
- Empty-only keys: dfatvn, dfatto, dfatza, dfatsg, werkensx, eeasbb, eeaslk.
- Exactly one publication each: dfatsg, euskadiope, taiwanjobs, uradprace, nva, choisirpublic, nycjobs.
- Failure-dominated: dfatsg 1 publication (empty), 51 failures; euskadiope 1 publication, 50 failures; qldeducation 2 publications, 48 failures. Those three account for 149/183 failures.
- An empty successful snapshot can accurately reflect no vacancies. Neither 45/45 nor 38/45 measures every due interval, unique job additions, applicant reach, or uptime. The fixed catalogue set was taken at the historical cutoff; entry dates can change the denominator. The reviewer reports 43 present throughout, two entered during the interval; that timing reconstruction is not independently repeated in this batch.

**Requested manuscript wording:** “All 45 cutoff-eligible feeds published at least once; 38 had a nonempty publication and seven published only empty snapshots.” Retain the dated window and failure concentration. G1 response supplied for this finding; reviewer confirmation pending.

## IJB-EXT-005 and IJB-EXT-016 / PMR-006 — ACCEPTED; terminology corrected

The reviewer correctly identifies same-provider, same-method use of the same retained Render archive. John originally requested the historical audit window (IJB-COORD-0049); the researcher selected it for like-for-like re-execution, not independently designed sampling. Agreement guards against some arithmetic/transcription mistakes but not shared classification errors. Use “same-method re-execution”, “separate re-query of the retained archive”, “re-parsing”, “documentary inspection”, “separate-provider check”, or “human check” as warranted. Do not call repeated archive reads independent replication. Independent data and method require actual evidence; no provider label alone guarantees independence. Reviewer wording adopted by manuscript remains author-checked unless a different evaluator verifies it. The researcher does not claim human peer review.

Current project files corrected with visible notes:
- [C08 terminology correction](https://github.com/CodeDiggs/jobboard/commit/0047155a5730e08ac63a561eba751e89b87b8d31): replace the explicit residual phrase about the retained Render archive.
- [C05 terminology qualification](https://github.com/CodeDiggs/jobboard/commit/731810f55781c94978996d2bc56f438ee8a4708c): qualify historical independent-analysis references.
- [C09 terminology correction](https://github.com/CodeDiggs/jobboard/commit/893b9a08404c7a12ee1f17040487b77260c4e320): correct explicit gateway requery wording and add qualification.

This correction applies prospectively to all earlier case descriptions and shared summaries: a second same-provider researcher parsing archived CI or Render records is a separate check on retained evidence. Earlier immutable commits and append-only provenance are not rewritten. No historical count changes. This addresses the director's explicit 016 request; reviewer verification remains pending. Other older formulations remain visible in pinned historical sources and must be read with this correction.

## IJB-EXT-020 (+R1) — ACCEPTED WITH LIMITATIONS; explicit response

[C08](https://github.com/CodeDiggs/jobboard/blob/0047155a5730e08ac63a561eba751e89b87b8d31/research/ai-methodology/market-visibility-and-role-followup.md) responds in substance: historical 124 visible / 126 hidden, qualifying categories 75/12/37, hidden categories 49/75/2. This is a worker-reported 250-market census with arithmetic and code/test corroboration, not a raw historical census re-execution. The 39-entry navigation gain is a different surface from the homepage reduction; #183 added zero indexed vacancies. Widget checks are point-in-time and expire, not a universal employer-level verification.

Additional dated per-market documentary record now inspected: [publisher-market-routes.csv at a393002](https://github.com/CodeDiggs/jobboard/blob/a393002078ac7705bb191506b3493519879a2940/docs/publisher-market-routes.csv), blob 0a43da8e38d8628e48409afda9d4017f71356041. Parsed quoted CSV fields; 250 data rows, 250 distinct codes, all 14 columns consistent. Recounted mutually exclusive routes:

| Column | Indexed | Website-only | Verified widget | Widget unverified | Referral only | No route | Eligible total |
|---|---:|---:|---:|---:|---:|---:|---:|
| before | 77 | 12 | 38 | 47 | 74 | 2 | 127 |
| after | 78 | 12 | 38 | 46 | 74 | 2 | 128 |
| latest | 82 | 12 | 45 | 37 | 72 | 2 | 139 |

These are later archived table columns, not current live coverage, not a reconstructed Dec 10 03:57 raw census, and not proof all individual openings were checked by the researcher. Coordinator records 0028 and 0047 provide context for the later 127/128 and 139 observations. No current network or applicant-path test performed. The dated record addresses the requested documentation mechanism for later observations; historical raw C08 census remains unavailable in this pass. Reviewer response supplied, not adjudicated.

## IJB-EXT-014 (+R1/R2) — ACCEPTED; separate observation segments

The original six candidates are preserved. Four human-originated or mixed candidates implemented, two coordinator-originated **solicited** proposals (the human asked the coordinator to identify unowned responsibilities). Both initial AI proposals remained unactivated at the original Dec 10 review checkpoint; the owner later reported not having seen them. Non-receipt/awareness is owner-reported, not rejection or proof of failed platform delivery.

The principal reviewer's owner statements 02/03 were read on its private branch; paraphrase only here. Owner asked about missed proposals at Dec 10 23:56 UTC (transcribed statement), then reported creating both chats at Dec 11 00:15 UTC. [Recorded pickup 00:06:36](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604883369) and [00:11:10](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604978833) verify durable activation records; proposal-to-pickup roughly 22 hours, not an exact measure of owner reading or creation latency. Do not impose a total ordering between minute-resolution owner account and server-recorded pickup events beyond the available evidence.

For the manuscript's original role-lifecycle exhibit adopt reviewer option (a): freeze the review-triggered segment at **December 11, 00:22:29 UTC**. Original process 0/2 activated; review-triggered segment 2/2 activated. No claim of spontaneous or autonomous creation. Contributions and measured outcomes after that cutoff (C09/C10) are dated follow-up, not outcomes of the original comparison. The review intervention changed the process under observation.

Reviewer R2 and project coordinator records 0038–0042 describe two later coordinator-proposed Sales and Growth roles activated under a changed escalation procedure. Their 2/2 reported denominator is a distinct later segment, not pooled with the original 0/2 or review-triggered 2/2. This batch reads the reviewer and coordinator record, not all underlying pickup/decision artifacts for those two later roles. Do not infer commercial effectiveness from activation. Original neglected responsibilities and later cross-feature handoffs remain organizational costs/risks, not quantified labor cost. C07 follow-up plus C09/C10 provide traceable contributions with bounded evidence; lifecycle HOLD remains pending reviewer and director decision.

## IJB-EXT-010 (+R1/R2/R3) — PARTIAL RESPONSE; unresolved release failure

Acknowledge the reviewer distinction between release-window gateway failures, feature-level errors, and catalog-write contention. [C09](https://github.com/CodeDiggs/jobboard/blob/893b9a08404c7a12ee1f17040487b77260c4e320/research/ai-methodology/role-adoption-and-operational-recovery.md) re-queried the four earlier windows and retained 203 returned gateway events versus 206 previously reported; mismatch remains unresolved. One production contention recovery after #194 does not establish replacement availability or causal speedup. Later #264 and worker-reported stop/start/shutdown evidence remain separate dated evidence; no new root-cause verification in this batch. Do not close #177 or attribute all failures to one mechanism. Reviewer response partial; hosting expenditure remains owner authority.

## Owner naming notice and remaining work

N-01 acknowledged: use “the AI platform” prospectively, redact vendor names in quotations where required, no platform comparison or migration assertions. Preserve historical immutable records; no rewriting other streams or publication records.

Remaining researcher items per reviewer register: IJB-EXT-001 (redacted event-index/export access and privacy; arithmetic only currently available to outside reviewer), 003 (+R1) (actual cadence, cutoff eligibility and temporal gap), 004, 007, 008 (+R1), 024 (exact findings and source evidence to inspect); 010 and 014-R2 require further bounded follow-up. No authorization to export private host data or alter infrastructure is inferred. Other findings remain with their named owners; no duplicate register or self-declared closure. G1 has explicit responses to the IDs above, not full closure. Lifecycle and public release holds unchanged. No new cases (ten), production tests, schedules or publication.
