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

## Reviewer response batch 2 — IJB-METHOD-0049 (2026-12-15 UTC)

IJB-EXT-001/R1: Owner's specific B2 approval recorded in IJB-EXT-PROV-0075. Verified private visibility before both saves. Redacted same-archive indexes for C05 (911 unique rows: 728 publications, 183 failures, 102 empty) and C09 (203 unique rows, original report 206) persisted and read back exactly in the private methodology repository. The public-safe identity references are Git blob hashes only: C05 284e10e723cf62f690f4597bfca34ce1c9c020be; C09 9ce573745ea4042d158bbab4b39996e7e3428441. No raw logs, per-event rows, personal data or restricted evidence locations reproduced here. Exact historical query windows, filters, pagination and save metadata recorded privately; exact per-call wall-clock query timestamps not captured. Owner approval does not authorize public release. Recount/adjudication by reviewer pending; 203/206 difference unresolved.

IJB-EXT-003/R1 ACCEPTED: the four log patterns omit scheduler skips and the superseded-publication terminal outcome ([historical import code](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/import_jobs.py#L255-L294)). Recount of saved index gives five publications each for eeaslk, eeasmy and eeasnz, zero matched failures; eeaslk all five empty. Distinguish configured hourly interval, run starts, source check age and publication. [#189](https://github.com/CodeDiggs/jobboard/issues/189) and the [worker reconstruction](https://github.com/CodeDiggs/jobboard/blob/44da2d2800947541828417511b18458891ddf6be/docs/source-coverage.md) report 18 scheduled and 31 push runs, 27h24m09s longest scheduled-start gap, 15h41m21s reconstructed maximum serving age, 7h35m06s Dec9–10 check gap. No fresh run-list confirmation (filtered connector query rejected). These later reconstructions are attributed; not proof every due run or withdrawal succeeded. Logging every terminal outcome remains a suggestion, not an implemented change.

IJB-EXT-004 ACCEPTED: direct catalogue set comparison at 16790e48c54c91622d8d8915928597f3879dc87e, b4288287521ab1c496d134518e19a2d92a3e6800, 1121ef779491bc70ad2a463487da8700102ddf31 and e5df547687095bb93e851ffdbfc66927a09aa860 shows 43 initial eligible keys, eeaswto added during window, then eeasus added, 45 cutoff-eligible; no initial key removed in inspected snapshots. The two added keys have three and two nonempty publications respectively. Commit-time metadata does not establish exact deployment/exposure start. Do not count 45 equal full-window exposures.

IJB-EXT-024 ACCEPTED: [historical source policy](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/source_policy.py#L14-L89) treats absent/null expiry as indefinite within the code's grant validation, and opens website-classified sources without separate grant check. This is not independent legal authority. [Manual refresh path](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/import_jobs.py#L206-L294) can use read_edition without source_rows pause check; [edition generator](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/scripts/publish_mission_editions.py#L27-L29) skips paused sources and [reader](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/mission_editions.py#L15-L38) rejects stale editions. Explicit pause check is a possible future operational review, not changed or tested here. Code-path analysis only, no observed unauthorized publication.

Prior reviewer acceptance of 014/016 recorded in latest reviewer register; 001/003/004/024 now responded, not self-closed. 007/008 and 010 follow-up outstanding. No new cases, production changes or publication approval.

## Reviewer response batch 3 — IJB-METHOD-0051 (2026-12-15 UTC)

Stream: jobboard-methodology | Branch: research/ai-methodology | Observed research baseline: 54e92991e987c8e0fe7e24b5609edc117a64d8d7. External reviewer register inspected at ea9ff00e15bd3f107415fcb862a4f2f42cfd33a9. This is a source-level response, not a new live translation test.

### IJB-EXT-007 — ACCEPTED with a narrow source-description correction

The reviewer correctly classifies the CNC check as deployment fidelity of curated text. Directly inspected [multilingual audit assertions](https://github.com/CodeDiggs/jobboard/blob/7db199a5bb1b9aa791a014e4716dc9d6f996236f/jobboard-frontend/tests/live_multilingual_audit.py#L79-L85), [reviewed industrial prose](https://github.com/CodeDiggs/jobboard/blob/7db199a5bb1b9aa791a014e4716dc9d6f996236f/backend/data/reviewed_industrial_prose.json) and [industrial translation formatter](https://github.com/CodeDiggs/jobboard/blob/7db199a5bb1b9aa791a014e4716dc9d6f996236f/backend/utils/industrial_translation.py#L54-L56). Compared all four EXPECTED_CHINESE_PROSE strings against the decoded Simplified Chinese corpus:

- Three strings are exact literal values (duties, seeking, qualities).
- The first is not a verbatim JSON value; formatting the curated opening with the curated our_machines value reproduces it exactly.
- Thus 4/4 expectations derive from the same curated source, three literally and one by composition. This refines the review's "4/4 occur verbatim" description, without disputing its substantive conclusion.

The source test checks expected revision, publisher/source identity, completeness, missing ranges and reviewed phrases; it explicitly disclaims exhaustive semantic review. Earlier archived CI/live evidence remains bounded to the tested paths and target release. [C02's underlying archived run](https://github.com/CodeDiggs/jobboard/actions/runs/48447223031/job/148813940546) is not a new run in this pass. The later [industrial fixture source](https://github.com/CodeDiggs/jobboard/blob/623613f4836057051e9607e01d9956976b5e2abc/backend/tests/test_translation_work_terms.py#L163-L189) computes expectations using industrial_statement itself; it checks structure/fact preservation and route behavior but is not an independent answer key. No new execution or independent bilingual assessment was performed.

**Manuscript disposition requested:** describe the CNC result as release-specific deployment fidelity of curated content, not evidence of general translation accuracy. Independent semantic quality remains unverified. A bilingual human or separate-provider semantic assessment using source-grounded answers would be additional evidence, not a retroactive attribute of this test. Do not claim the existing external methodology reviewer is a qualified bilingual assessor merely by role/provider.

### IJB-EXT-008 (+R1) — ACCEPTED WITH LIMITATIONS, inventory verified

The owner's direction favors shared translator improvements rather than per-listing patches (historical participant attribution). Directly parsed the five pinned data files at 0f6649f3e2cb2211a6b3cf21c13027629376ba50 and counted the actual configured entries, not translation executions:

| Mechanism | Count | Unit/constraint |
|---|---:|---|
| [Reviewed source titles](https://github.com/CodeDiggs/jobboard/blob/0f6649f3e2cb2211a6b3cf21c13027629376ba50/backend/data/reviewed_titles.json) | 172 | Source-text keys across 34 source groups |
| [Employer passages](https://github.com/CodeDiggs/jobboard/blob/0f6649f3e2cb2211a6b3cf21c13027629376ba50/backend/data/reviewed_employer_passages.json) | 126 | Nested passage keys under 5 employer groups |
| [Reviewed visa sentences](https://github.com/CodeDiggs/jobboard/blob/0f6649f3e2cb2211a6b3cf21c13027629376ba50/backend/data/reviewed_visa_sentences.json) | 8 | Exact sentence entries |
| [Reviewed translation terms](https://github.com/CodeDiggs/jobboard/blob/0f6649f3e2cb2211a6b3cf21c13027629376ba50/backend/data/reviewed_translation_terms.json) | 124 | Configured term entries |
| Templated translation terms | 48 | Subset of the 124 with placeholder-bearing translation values |
| [Occupation vocabulary](https://github.com/CodeDiggs/jobboard/blob/0f6649f3e2cb2211a6b3cf21c13027629376ba50/backend/data/occupation_terms.json) | 89 | Vocabulary entries, not unique translated jobs |

The historical [title lookup](https://github.com/CodeDiggs/jobboard/blob/0f6649f3e2cb2211a6b3cf21c13027629376ba50/backend/utils/translation_text.py#L271-L274) matches field source and exact text, with employer guard when supplied. This prevents unsafe reuse when text changes; it does not generalize that exact correction to unseen titles. The industrial opening example above illustrates reusable composition. Other qualification, pay, heading and grammar mechanisms exist; this is not an exhaustive count of their rules. The reviewer reports 11 pay patterns, 9 templated; those units were not recounted here and are not added to the verified inventory.

306 exact-key entries across the first three inventories and 213 entries across the term/occupation inventories are distinct configured record types, with possible overlapping coverage and differing scope. Do not divide these sums to estimate the share of all corrections, runtime paths, vacancies or errors. The 48 templated entries are already included in 124. No use-frequency telemetry or authoring-event denominator established. Exact-ID regression success is not held-out generalization.

**Evaluation requirement remains open:** an approved future holdout must freeze the model/rule revision and source sample before inspection, exclude exact corrected titles/passages and near-duplicate template-authoring examples, separately report unseen exact text with known concepts and genuinely novel concepts, and use bilingual/source-grounded semantic judgments not generated from the same curated answer table. Report per-language denominators, omissions, source-identity/eligibility errors and negative cases; keep new rule revisions out of the held-out test until adjudication. This is a proposed evaluation protocol, not an executed test, a new operational assignment or proof of generalization. The researcher does not claim reviewer closure.

Both findings now receive explicit responses; semantic/held-out assessment and 010 gateway discrepancy remain unresolved. Earlier 001/003/004/024 responses await adjudication. Existing lifecycle, privacy and release holds unchanged. No new case, operational change, publication, schedule or other-owner branch edit.

## IJB-METHOD-0053 — C09 count reconciliation (2026-12-15 UTC)

The director's METHOD-COORD-20261215-034 confirms scoped B2 delivery and arithmetic; formal reviewer adjudication remained pending. This pass investigated the discrepancy with a different retrieval method, not another identical count-only query. The [original Reliability report](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7604984314) reported 55/46/31/74 = 206. Previous narrow re-query returned 54/45/30/74 = 203. Expanding each historical retrieval window by ten seconds on both sides and selecting HTTP 502 records locally within the original bounds returned 55/46/31/74 = 206. All 203 prior IDs were recovered, plus three, none missing, none outside original inclusion bounds. The distinct redacted 206-row index is saved privately, exact readback verified; public-safe Git blob identity 61a8a0127b9988bd17a6c1ac5c312502b3efc555. Original 203-row blob 9ce573745ea4042d158bbab4b39996e7e3428441 remains preserved.

Sensitivity analysis in the three affected windows: narrow retrieval returns 54/45/30 using either server-side 502 filter or local status selection; expanded retrieval returns 55/46/31 with either filtering mode. Every query exhausted one page, and ID sets match the corresponding retained index. Three recovered timestamps fall inside original mathematical bounds, so simple timestamp exclusion is not an adequate explanation. Observed query-width sensitivity is established; underlying retrieval mechanism UNKNOWN. Original worker's counts and first/last samples now agree to reported precision, but the original 206 event IDs were not provided and original event-identity equality is unverified. Retain both 203 and 206 as dated observations, not alternative values to silently overwrite. Private query details and client-clock execution brackets are recorded in the shared research report. No event rows or restricted locators copied here.

IJB-EXT-001-R1/010 follow-up submitted for adjudication: count discrepancy reconciled, underlying omission mechanism remains unresolved; not independent replication, unique user count, continuous downtime or evidence that the release failure mode was fixed. No live test, production change, expenditure or release decision.

## Reviewer responses and adjudication — attribution supplement

jobboard-methodology · research/ai-methodology · 2026-12-16 ICT (UTC+07) · Observed research HEAD `03fba43c6de73f4339ee912952ddedc84fd2c16c`

In review 11, the external reviewer accepted the researcher responses to 002, 005, 014 and 016, accepted 020 with limitations and recorded a partial response to 010. Later responses under 0049, 0051 and 0053 remain submitted for reviewer adjudication. Director acceptance of the scoped C09 arithmetic leaves the external decision with the reviewer.

PROVENANCE_ID: IJB-METHOD-0064  
ORIGIN: The original research report is recorded under IJB-METHOD-0038. The researcher identified missing inline attribution during the owner-directed GitHub audit.  
TRIGGER: 2026-12-16 ICT (UTC+07) direct continuation. The historical triggers stay with the original records.  
SOURCE_REF: [Original report](https://github.com/CodeDiggs/jobboard/blob/d12310369431621e57a5fbd897f678e2ddc2ff99/research/ai-methodology/reviewer-responses-2026-12-15.md) · [IJB-METHOD-0038](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L38) · [IJB-METHOD-0039](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L39) · [IJB-METHOD-0049](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L49) · [IJB-METHOD-0051](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L51) · [IJB-METHOD-0053](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L53) · External review 11 and METHOD-COORD-20261215-036 (restricted).  
DERIVED_FROM: IJB-METHOD-0038 · IJB-METHOD-0039 · IJB-METHOD-0049 · IJB-METHOD-0051 · IJB-METHOD-0053  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology, research/ai-methodology. Observed 03fba43c6de73f4339ee912952ddedc84fd2c16c.  
ACTION: Link the three response batches and C09 supplement to the project register. Distinguish documented submission, director receipt and the reviewer’s decisions.  
AUTHORITY: Standing documentary research remit and owner-directed additive notation repair on this research branch.  
VERIFIED_BY: The researcher checked the first report at d12310369431621e57a5fbd897f678e2ddc2ff99 (blob 1fc5f221fc451d4d78c12b190f9df39c1f07b09b), the pre-supplement file at 03fba43c6de73f4339ee912952ddedc84fd2c16c and the linked project records. No source operation repeated.  
EVIDENCE_STATUS: Review 11 dispositions and subsequent project submissions checked. No external closure of G1 observed at this checkpoint.  
ADOPTION_STATUS: Retrospective notation added to research/ai-methodology/reviewer-responses-2026-12-15.md. Original conclusions remain subject to the dated qualifications. No new case, publication or release decision.  
ORIGIN_CONFIDENCE: High for retrieved versions and the current correction. Historical authorship and execution retain their source qualifications.
