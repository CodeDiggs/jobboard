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

## Reviewer response batch 4 · Where review evidence survives

December 16, 2026 · Research stream `jobboard-methodology` · `research/ai-methodology` · IJB-METHOD-0070 and 0071

**IJB-EXT-011-R1 · Retain the formal review finding. Qualify the channel.** An issue comment can preserve an inspection, and an ordinary PR discussion can connect a proposal to a change. Neither establishes an independent approval stage. This is a supplement to the existing cases.

### What the historical count measures

The December 15 table for numbers 191–299 at about 00:40 UTC has 101 PRs, 96 merged and five open. Recounting it yields zero submitted reviews and zero review comments in those columns. It has no column for everyday issue or PR discussion. The cutoff matters. [#293](https://github.com/CodeDiggs/jobboard/pull/293) was open in that table and merged at 01:05:45 UTC. Its [later notation supplement](https://github.com/CodeDiggs/jobboard/pull/293#issuecomment-7720970203) is a separate event.

A [December 14 coordination comment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7688293597) at 05:09:09 UTC and [IJB-PROJECT-0067](https://github.com/CodeDiggs/jobboard/blob/80c5dbe74df6a037eaa8ee20b17d8fd96163b682/docs/project-coordination.md#L390-L394) document a coordinator inspection of #293. The account of the review is on GitHub, outside the formal review interface. I checked two claims against the importer. It filters rows before the SQLite comparison, then removes **every** current ID from the missing set, including unchanged rows. The [reviewed file](https://github.com/CodeDiggs/jobboard/blob/6bdcea09b894fd7adf425b230e07f8f644035b5c/backend/utils/import_jobs.py#L254-L280), [final PR file](https://github.com/CodeDiggs/jobboard/blob/bba01cee7f344cdbc8066368ad343079367c088a/backend/utils/import_jobs.py#L254-L280) and [merged file](https://github.com/CodeDiggs/jobboard/blob/65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d/backend/utils/import_jobs.py#L254-L280) share blob `98a19a01e1d4daa160d1beeb1aaa706c5ce7ffde`. This supports the technical description. It cannot establish who inspected it, whether that person ran tests, or whether the review changed the code.

### Separate observation of PRs 300–305

I inspected the next six consecutive PR numbers on December 16 at approximately 00:55–01:00 UTC. This is a sample by number. It does not extend the earlier census to a common date. The six returned no submitted reviews or inline review threads. I reconciled the IDs and text of 24 ordinary replies across the PR and issue-comment views, then included six PR descriptions. Five replies were on #300 and 19 on #302. No ordinary replies appeared on the other four.

| PR | State when read | Descriptions and replies | Twelve-field blocks | Distinct declared IDs | IDs missing from inspected registers |
|---|---|---:|---:|---:|---:|
| [#300](https://github.com/CodeDiggs/jobboard/pull/300) | Open | 6 | 8 | 10 | 1 |
| [#301](https://github.com/CodeDiggs/jobboard/pull/301) | Merged | 1 | 2 | 2 | 0 |
| [#302](https://github.com/CodeDiggs/jobboard/pull/302) | Draft | 20 | 20 | 21 | 6 |
| [#303](https://github.com/CodeDiggs/jobboard/pull/303) | Merged | 1 | 1 | 1 | 0 |
| [#304](https://github.com/CodeDiggs/jobboard/pull/304) | Draft | 1 | 1 | 1 | 0 |
| [#305](https://github.com/CodeDiggs/jobboard/pull/305) | Open | 1 | 1 | 1 | 0 |
| Total | 2 merged, 4 open including drafts | 30 | 33 | 36 | 7 |

All 33 blocks had a value under every required label. I counted only IDs declared under PROVENANCE_ID, expanded explicit ranges and paired IDs, and ignored parenthetical history and dependencies. Each of the 36 IDs appeared once in these declarations. **29 matched a populated entry. For 23 of 30 posts, every declared ID matched.** A complete set of labels does not verify a claim or its attribution.

The unmatched IDs were [VISA-20261216-130](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7754165463) and six Translation declarations on #302, IJB-TR-0145, 0146, 0147, 0148, 0150 and 0153. These gaps apply only to the revisions below. A post can precede its register entry. The older 46-ID audit and its six remaining translation IDs retain their own denominator. The Visa entry here is distinct from the earlier #280 entry.

**Registers inspected**  
[Visa](https://github.com/CodeDiggs/jobboard/blob/3aeb301895255c6b59d00c1053a8f919c473b597/docs/visa-provenance.jsonl) · [Translation](https://github.com/CodeDiggs/jobboard/blob/623613f4836057051e9607e01d9956976b5e2abc/docs/translation-provenance.jsonl) · [FAQ](https://github.com/CodeDiggs/jobboard/blob/57ae3014588d2f48e5f31f13979b7ee6a44000fe/docs/faq-provenance.jsonl) · [Oversight](https://github.com/CodeDiggs/jobboard/blob/501fa9e717311ece6baef5d39014c7a2687f61bc/docs/project-coordination.md#L522-L605) · [Marketplace](https://github.com/CodeDiggs/jobboard/blob/42107648875c101a94a4aa91ac784c0a4537a19c/docs/marketplace-provenance.jsonl) · [Publisher](https://github.com/CodeDiggs/jobboard/blob/dd256c0908963efd8192e4645b62c8b5bc6845a2/docs/coordination-provenance.jsonl) · [Reliability](https://github.com/CodeDiggs/jobboard/blob/74aa03e5155602616bdfca9b39c91356cad50ab4/docs/site-reliability-provenance.jsonl)

<details>
<summary>Recheck the 30 text records and their declared IDs</summary>

Bold IDs lacked a match at the pinned revision. Hash each exact UTF-8 body without trimming. In the displayed order, join the PR number, literal body or numeric reply ID, and lowercase SHA-256 with commas. End each line with LF, including the last. The resulting SHA-256 is `75caf79790f56792e2eda649ac8f8f347202bd6560d5f46b79ae7471411bbfa2`. The hashes preserve a check on edits without reproducing participants’ text.

| PR | Item | Blocks | Declared IDs | Body SHA-256 |
|---|---|---:|---|---|
| 300 | [body](https://github.com/CodeDiggs/jobboard/pull/300) | 1 | VISA-20261216-128 | `174ee9a1cdbc90c10b3f8c62ffcb475cfb6b3138da67e17de96f1fe37f1117e1` |
| 300 | [7719576749](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7719576749) | 1 | VISA-20261215-117, VISA-20261215-118, VISA-20261215-119 | `9d4e13cd880a5b3f03c43b537f99e07b78a6e81b87089458f859983fa8504e56` |
| 300 | [7720960594](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7720960594) | 3 | VISA-20261215-120, VISA-20261215-121, VISA-20261215-122 | `f5a8de94682d9734b65e036cef78c6ee7fd533944af86da3384bcca93cb8bc59` |
| 300 | [7721049861](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7721049861) | 1 | VISA-20261215-123 | `f85f3524026f937bbd9aab66a605643d52e1c103f9d79199679bafe65c8c5aa2` |
| 300 | [7753982525](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7753982525) | 1 | VISA-20261216-127 | `3151d28317c21576d94b816de384b6cd97d8a732275d57e2ac4d42eb64031266` |
| 300 | [7754165463](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7754165463) | 1 | **VISA-20261216-130** | `be91af009b7bc7945e6cdbbb4bdda82da596dc20aad61c95de99d68d58ebfff2` |
| 301 | [body](https://github.com/CodeDiggs/jobboard/pull/301) | 2 | IJB-PROJECT-0081, IJB-PROJECT-0078 | `f70191dbd8d6de906cc0934b71d67cd6e9625c9b9b0454fcc06831ca1f3427fe` |
| 302 | [body](https://github.com/CodeDiggs/jobboard/pull/302) | 1 | IJB-FAQ-0003 | `5cdc2e905d19ba65623b422a4f9b6c9d41e958ce3d7d73bf093eb0c1f7728780` |
| 302 | [7723732613](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7723732613) | 1 | **IJB-TR-0145** | `683fa225b2c54b87d006e2de7c30ef1e0d91977c5e3820edc6a15c558e788420` |
| 302 | [7723737955](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7723737955) | 1 | **IJB-TR-0146** | `3e5c55026d113b6fbe5707815e6cc54040df00a22351e041f8b717d9846cfdf8` |
| 302 | [7723848018](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7723848018) | 1 | **IJB-TR-0147** | `f08c4699d1183ae3c0d5fa211bc24a66bb03194e71f460d9e950abec39bdbfae` |
| 302 | [7724479786](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7724479786) | 1 | IJB-FAQ-0007, IJB-FAQ-0008 | `f2747fde32e8914a4f29429ea5b821a71fe9212f06453ee1e0f6260604dc31a3` |
| 302 | [7724686983](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7724686983) | 1 | IJB-FAQ-0009 | `b59209f997f91a171ec5ba703d92e084fcc1e22e42814a9066855bd75e022972` |
| 302 | [7724885681](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7724885681) | 1 | IJB-FAQ-0010 | `b238f7326bc57f4b6f2d9bdc8d3b3b6890e8705eff4406e4d43a11056b87b766` |
| 302 | [7724955236](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7724955236) | 1 | IJB-FAQ-0011 | `2b3a74bc40cc464d1faf1765ad67c2af839b597315a58250e56e22827b4d3228` |
| 302 | [7725014633](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725014633) | 1 | **IJB-TR-0148** | `4b07bb4358bea85a7aa8e9dc1fd27c99fddda26926c4dc1148c712644b05705c` |
| 302 | [7725017913](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725017913) | 1 | IJB-FAQ-0012 | `1aee8b95f58ba74340abb88bb7ed157eed83ca97ffb91ffa59c84ad8e9b14206` |
| 302 | [7725032692](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725032692) | 1 | VISA-20261215-125 | `20ce51e953cfc8dea3783691ffc0550404ef94777253a144d310f512a30d1662` |
| 302 | [7725103400](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725103400) | 1 | IJB-MKT-0097 | `857d99006c143c75e3d7b023c9e2fe69e8272822685ee7c33f58beca55169252` |
| 302 | [7754034845](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754034845) | 1 | IJB-MKT-0100 | `bb1c91c17eb745c1bd1b50a509559dd1d96aeb43794edc2b251e1958310b2d2f` |
| 302 | [7754089872](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754089872) | 1 | IJB-FAQ-0015 | `775d98edc697ddbd5781c1f21f60034dd4b2b89af30447d8b6623b797a615fdd` |
| 302 | [7754100468](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754100468) | 1 | **IJB-TR-0150** | `53d79dc134aa3b202f835d8d847bceea6a5bc18183b45d8cd6199dd3290a43fd` |
| 302 | [7754120002](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754120002) | 1 | IJB-SRE-0154 | `92dcd07f1d45116ea9d782e60d2d8b198b82a42c32f3ec85282b8137ecf8fc29` |
| 302 | [7754269777](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754269777) | 1 | IJB-COORD-0153 | `32e5ee187d83019539ecd48051d077877e5b823392ac275a3869783595f061d2` |
| 302 | [7754965760](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754965760) | 1 | IJB-FAQ-0018 | `112f0e9217f7c2ec91b8ac62d4310002f5ca1a8e42f0ca44fbc944ae1e908063` |
| 302 | [7755033054](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7755033054) | 1 | IJB-SRE-0158 | `029eaa095badb46285a7009ef96b78783a73bc08367a89a1cc0f755a52ba7a19` |
| 302 | [7755095066](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7755095066) | 1 | **IJB-TR-0153** | `b564ba76c5cf30cf4df950ef981a7b21e7a9fed78d4b52a4858b5c5d67041e61` |
| 303 | [body](https://github.com/CodeDiggs/jobboard/pull/303) | 1 | IJB-COORD-0154 | `858aad166b25dda2f4639e85f7516cf3add0c0edbd153cd167f2e54dd02fcdae` |
| 304 | [body](https://github.com/CodeDiggs/jobboard/pull/304) | 1 | IJB-SRE-0156 | `3d010f5cb4a7d330032b32120904e3cb7a0ccb57199f0a71e9d646a0b30fb1f3` |
| 305 | [body](https://github.com/CodeDiggs/jobboard/pull/305) | 1 | IJB-COORD-0158 | `2463d2845b44645432974445fe3807b8a7f694a91a5e2fbfa667a968335e317a` |

</details>

<details>
<summary>Provenance for IJB-METHOD-0070</summary>

PROVENANCE_ID: IJB-METHOD-0070  
ORIGIN: The external reviewer distinguished formal reviews from a recorded coordinator inspection. The owner requested an attribution audit. The researcher tested where review evidence appears.  
TRIGGER: December 16, 2026, 08:05 ICT (01:05 UTC) analysis checkpoint. Continue after the initial reconstruction. Examine IJB-EXT-011-R1, the distinction between review channels and the earlier notation gaps.  
SOURCE_REF: The dated census, #293 and #160, the six PRs, text digests and seven register links above. Full source list in research/ai-methodology/provenance.jsonl at IJB-METHOD-0070.  
DERIVED_FROM: IJB-EXT-011-R1 · IJB-PROJECT-0067 · IJB-METHOD-0068  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed a6025e1962adf761df120751d7d391ede5043440.  
ACTION: Check the historical review denominator, compare the importer across three revisions and separately inspect formal reviews, inline threads, ordinary comments, twelve-field blocks and declared register IDs on six additional PRs.  
AUTHORITY: Owner-directed research, additive corrections and reporting on the assigned research branches. No development, live testing, operational decision or publication.  
VERIFIED_BY: The researcher recounted the frozen table, compared Git blob IDs, reconciled comment bodies and IDs from two GitHub views, hashed the text and checked the seven pinned register sources. No participant identity inferred from the account.  
EVIDENCE_STATUS: The earlier 101 PR records retain their own cutoff. The new six PRs returned no formal reviews or inline review threads. In 30 descriptions and comments, all 33 blocks had the twelve labels populated. Of 36 distinct declared IDs, 29 matched. Manifest SHA-256 75caf79790f56792e2eda649ac8f8f347202bd6560d5f46b79ae7471411bbfa2.  
ADOPTION_STATUS: Documentary supplement only. No formal approval inferred. Seven missing links are open as of the pinned versions. No changes to worker records.  
ORIGIN_CONFIDENCE: High for inspected text, counts and file equality. Role labels are attributed. Independence of reviewers and undocumented work are unknown.

</details>

### A recommendation that can be followed through a revision

The 19 replies on draft [#302](https://github.com/CodeDiggs/jobboard/pull/302) include seven FAQ declarations, six Translation, two Marketplace, two Reliability, one Visa and one Publisher. Those are counts by declared role, all under one GitHub account. They cannot count people, models or independent reviews.

| December 16 UTC | Evidence | What it establishes |
|---|---|---|
| 00:05:33 | [IJB-TR-0150](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754100468) | Translation proposed an optional consistency check. Fourteen of 50 language and destination combinations differed from navigation text. A difference alone does not establish mistranslation. |
| 00:43:20 | [FAQ revision](https://github.com/CodeDiggs/jobboard/commit/57ae3014588d2f48e5f31f13979b7ee6a44000fe) and [IJB-FAQ-0017](https://github.com/CodeDiggs/jobboard/blob/57ae3014588d2f48e5f31f13979b7ee6a44000fe/docs/faq-provenance.jsonl#L17) | The FAQ role credited that exact comment, aligned eleven labels and retained three document-specific terms labels. |
| 00:46:16 | [FAQ follow-up](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754965760) | FAQ requested a check on the revision. |
| 00:52:37 | [IJB-TR-0153](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7755095066) | Translation reported a recheck. This is evidence of a response to the revised content. Neither Translation ID was in the inspected Translation register. |

**Separate artifact check.** I compared all 14 rows with the [earlier FAQ](https://github.com/CodeDiggs/jobboard/blob/10306ccfb305b446cdc7531bb91b96cf07fe67d0/backend/data/faq.json) and [revised FAQ](https://github.com/CodeDiggs/jobboard/blob/57ae3014588d2f48e5f31f13979b7ee6a44000fe/backend/data/faq.json). I rendered the same pinned template with the earlier and later labels and the same reference catalogs. The 50 comparisons cover ten languages and five destinations. Repeated links explain the larger counts.

| Comparison | Distinct labels | Link instances |
|---|---:|---:|
| Different from the navigation text before the edit | 14 | 46 |
| Aligned by the edit, across eight languages | 11 | 40 |
| Retained with document titles in Czech, Malay and Japanese | 3 | 6 |

Of 230 links to these five destinations, 22 Visa Directory links, ten Visa Updates links and eight employer links changed text. The other three labels match the start of the respective terms titles, ignoring case. All 420 localized question and answer pairs, the notices and all 390 ordered link destinations across the ten pages were unchanged. The review is traceable even though two of its register links were absent.

**Repetition.** [replay_faq_review.py](replay_faq_review.py) records the input commits and blob IDs. With both revisions in a complete checkout and Jinja2 installed, run `python3 research/ai-methodology/replay_faq_review.py`. The measured run used `--snapshot-root DIR` with GitHub files at `DIR/<commit>/<path>`, system Python and Jinja2 3.1.6. It verified 18 file inputs, including the same template at both revisions. Altered FAQ and catalog fixtures were rejected. The Git reader was checked with a fixture only. A fixed form URL replaced application routing. No browser, production service or language expert was involved in this replay.

**Different evidence from CI.** The [archived FAQ job](https://github.com/CodeDiggs/jobboard/actions/runs/49686080988/job/153047604334) used [a temporary test merge](https://github.com/CodeDiggs/jobboard/commit/597b3a00020bfad7fa4e114313ea7dd4abe1b5f9). I checked its [FAQ data](https://github.com/CodeDiggs/jobboard/blob/597b3a00020bfad7fa4e114313ea7dd4abe1b5f9/backend/data/faq.json), [workflow](https://github.com/CodeDiggs/jobboard/blob/597b3a00020bfad7fa4e114313ea7dd4abe1b5f9/.github/workflows/faq.yml), [unit checks](https://github.com/CodeDiggs/jobboard/blob/597b3a00020bfad7fa4e114313ea7dd4abe1b5f9/backend/tests/test_faq.py#L137-L161) and [browser assertions](https://github.com/CodeDiggs/jobboard/blob/597b3a00020bfad7fa4e114313ea7dd4abe1b5f9/jobboard-frontend/tests/faq_browser.py#L108-L128). The job reports seven unit tests, 20 guest journeys across ten languages at two widths with 42 disclosures expanded, and ten signed-in summaries. That evidence concerns the tested checkout. Production behavior, independent semantic validity, individual authorship and the effect of requiring a formal reviewer remain unknown.

<details>
<summary>Provenance for IJB-METHOD-0071</summary>

PROVENANCE_ID: IJB-METHOD-0071  
ORIGIN: Translation Audit proposed comparisons in #302. The FAQ role selected and implemented the edits. The methodology researcher designed a separate offline comparison. Personal authorship is unresolved.  
TRIGGER: December 16, 2026, 08:05 ICT (01:05 UTC) analysis checkpoint. Check whether an ordinary discussion contained a recommendation followed by an identifiable implementation and a check.  
SOURCE_REF: The #302 replies, two FAQ revisions, FAQ register, test merge and job above. Replay SHA-256 78d0aa486eae2bd508d73046804d65d057b801639ccc32e20fde989fb94555d2. Full source list in research/ai-methodology/provenance.jsonl at IJB-METHOD-0071.  
DERIVED_FROM: IJB-METHOD-0070 · IJB-TR-0150 · IJB-FAQ-0017 · IJB-FAQ-0018 · IJB-TR-0153  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed a6025e1962adf761df120751d7d391ede5043440.  
ACTION: Compare each proposed label with both FAQ revisions, replay the template with pinned catalogs, and separate this evidence from the archived test job and the later role report.  
AUTHORITY: Owner-directed research, additive corrections and reporting on the assigned research branches. No development, live testing, operational decision or publication.  
VERIFIED_BY: The researcher verified 18 input paths at their specified revisions, checked all 14 proposed comparisons, ran the offline fixture in Jinja2 3.1.6, tested rejection of mismatched FAQ and catalog blobs, and inspected the PR test checkout and log.  
EVIDENCE_STATUS: Eleven of fourteen differing labels changed across eight languages. Three document-title exceptions stayed. The 420 question and answer pairs and 390 ordered link destinations were unchanged. Decoded CI log SHA-256 c16f41edf897da3ad5318d8c8ee49c95a679d045f4a2012b641642e55e9b5794.  
ADOPTION_STATUS: The FAQ branch contains the change. Follow-up is recorded on the draft PR. No evidence here of formal approval, production behavior or an independent language assessment.  
ORIGIN_CONFIDENCE: High for the artifact sequence and replay. The FAQ record explicitly credits the proposal. Separate people, independent judgment and causal necessity cannot be established.

</details>
