# Pass 2 — Publisher authorization and automated vacancy acquisition

Stream: jobboard-methodology. Research owner: John Giles. 2026-12-10. Project evidence only; no application changes or publisher communications. Historical snapshot selected deliberately: PR #157 merge e5df547687095bb93e851ffdbfc66927a09aa860, rather than changing current production. Prior inventory: af3a5378b27788468448aa271c9e1ccc997962d8. Main observed at start of this pass: 7558195ba5ea32b4c03bb3d38a623c32e76f4c2f. All runtime times UTC.

## C04 — Human policy as a software operating constraint

### Evidence and attribution

The accessible historical conversation summaries report John's direction to decline publisher charges and withhold sources with unacceptable liability, and to keep publisher permissions, decisions and live status separately recorded. These are paraphrases, not recovered exact prompts. The public policy at [permission-contacts.md, lines 12–16](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/docs/permission-contacts.md#L12-L16) records these rules; [AGENTS.md](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/AGENTS.md) and [#160](https://github.com/CodeDiggs/jobboard/issues/160) delimit the publisher worker's scope and human contract authority. The recorded policy is not a guarantee against litigation or a legal assessment of every publisher's terms.

[PR #3](https://github.com/CodeDiggs/jobboard/pull/3), merged at f1240699d83a35e47a22cc6b45f1f3a407a7f0ed on November 30, is early evidence of permission-aware international feeds and disabled commercial sources. Its report describes twenty backend tests, lint/build and browser navigation; those historical checks were not independently rerun here. Do not attribute this early mechanism to a later directive merely because they align.

Direct code inspection at the historical snapshot:

| Artifact | Mechanism observed | Evidence boundary |
|---|---|---|
| [listing_sources.json](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/data/listing_sources.json) | Catalogue distinguishes open, agreement, review, declined, website, restricted and partner entries. | Configuration state, not proof of legal rights or availability. |
| [source_policy.py, lines 14–56, 81–89](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/source_policy.py#L14-L56) | Unknown/nonapproved modes denied for indexed grants; agreement mode requires a reference, all four public scopes, supported fields, markets and method, and rejects expired or malformed validity dates. Missing/unreadable grants default empty. | Open entries are trusted by configuration; agreement reference is not a signature verification. No independent legal review or private grant inspection. |
| [import_jobs.py, lines 69–90](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/import_jobs.py#L69-L90) | Permission and digest checks; non-open rows filtered to granted fields and workplaces. | Code mechanism, not a fresh execution proof. |
| [import_jobs.py, lines 166–204](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/import_jobs.py#L166-L204) | Complete snapshot transaction checks authority/version, deactivates previously active missing records and rejects inconsistent editions or changed agreements. | Early withdrawal detection depends on publisher completeness, successful refresh and cadence. |
| [import_jobs.py, lines 255–294](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/import_jobs.py#L255-L294) | Stage network data before final publication; unexpected empty inventory fails unless explicitly allowed; failed collection retains previous publication; writes rolled back on publish failure. | A preserved prior snapshot may still be stale. |
| [hosted_refresh.py, lines 20–94](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/hosted_refresh.py#L20-L94) | Scheduled open feeds exclude paused entries; file lock limits overlapping workers, due time controls attempts, durable per-source cooldown handles typed rate-limit failures. Get on Board website collection is a separate frequent-group path. | Automatic scheduler scope only; manual all-open CLI in import_jobs.py does not use the same pause filter. No claim every access path is covered or every deadline met. |

The following counts were independently extracted from the pinned catalogue (132 distinct source keys): 48 open, 39 review, 33 agreement, 4 declined, 4 website, 2 restricted, 2 partner. Three open Peace Corps keys (Cameroon, Senegal, Tanzania) have publisher_check_paused set, leaving 45 enabled open indexed keys under the common scheduler. TopCV, Expertini Vietnam, Hong Kong Civil Service and BA Jobsuche were marked declined; Himalayas review; NAV website; GaijinPot and Indeed agreement. These are historical classification counts, not counts of publishers with actual listings. Other registers use different populations and must not be conflated.

### Contrasting adoption paths

- **Refused or held:** TopCV catalogue access is declined, and Himalayas remains review. The policy/ledger reports fee or liability restrictions and notices delivered; delivery alone is not consent, a waiver or commercial rights. No private emails accessed and no publisher contacted by this research stream.
- **Approved use but technical failure:** NAV was classified website-only. The public register reports acceptance of commercial website display and synchronized storage terms, with translation and API rights separate. It also reports an access failure after deployment. Direct archived Render observation at 2026-12-09 13:36:24Z records NAV HTTP 401. A key or consent does not prove an operational source. We did not inspect credentials, attempt requests, or verify current access.
- **Constrained alternative route:** [#156](https://github.com/CodeDiggs/jobboard/pull/156) merged c5311729c78f58543fb950321bb883155223ce7c; [#157](https://github.com/CodeDiggs/jobboard/pull/157) documented the verification. Worker reports Georgia and Guinea country widgets returned other countries' jobs, while the credited country referrals preserved the intended markets. Each market went from one to two directory links, zero indexed jobs; one employer application entry point was checked per market. UNOPS direct intake was withheld under its standard terms, and early-withdrawal delay remained unknown. These are recorded participant observations, not fresh browser tests or proof of successful applications. Bhutan's nine advertised positions were not independently validated through a populated application form; no new indexed source activated.

The conceptual contribution is a distinction between rights determination, operational authorization, technically successful acquisition and applicant-visible publication. These states can diverge. Human policy origin is supported by the prior excerpts and explicit coordinator records; the exact intellectual origin of individual implementations and legal assessments remains uncertain.

## C05 — Independent reproduction of an archived refresh audit

### Reproducible method

Original source: [#157](https://github.com/CodeDiggs/jobboard/pull/157), [coverage notes](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/docs/source-coverage.md#L5-L13) and [IJB-COORD-0049](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/docs/coordination-provenance.jsonl). These previously reported 728 publications, 183 failed attempts and all 45 indexed feeds represented in a day.

The methodology researcher independently queried the retained application log archive for the same Jobboard service, in twelve contiguous two-hour UTC windows spanning 2026-12-08 14:25 to 2026-12-09 14:25, direction forward, 100 records/page, text filters matching publication and refresh failure/delay messages. Two windows required a second page; all twelve reported no remaining pages. Deduplicate by log ID. Match published-count and source key from `Published N listings from SOURCE.`; recognize failure by `Could not refresh SOURCE`, `Publisher delayed SOURCE`, or `Unexpected error refreshing SOURCE`. Keep only the 45 eligible source keys derived from pinned catalogue above, count zero snapshots separately. This is a retrospective independent reanalysis of the same archive, not independent generation of new production events. The archive's completeness beyond returned pages, historical catalogue changes within the window, and logging coverage of every attempt are unverified. No raw log payload, private correspondence or credential copied into this public branch.

### Same-method re-execution result

| Quantity | Previous worker report | Research reanalysis |
|---|---:|---:|
| Enabled indexed feeds | 45 | 45 |
| Feeds with at least one publication | 45 | 45 |
| Publications | 728 | 728 |
| Failed attempts | 183 | 183 |
| Distinct feeds with failure | 13 | 13 |
| Empty successful snapshots | Not separately stated in previous summary | 102 |
| Nonempty successful snapshots | Not separately stated in previous summary | 626 |

911 matched event records. Publications were 79.91% of these recognized events and failures 20.09%; this is not an uptime measure, success per scheduled interval or job-count rate. 102/728 (14.01%) of publications were empty. All 13 failed sources also published during the window. Singapore, Euskadi and Queensland accounted for 149/183 (81.42%) failures. A successful publication may be an unchanged snapshot. No new vacancy total, jobseeker impact, early-withdrawal SLA or end-to-end completeness follows from these numbers.

Per-source reproduction (source key, publications, failures, empty publications):

| Source | Publications | Failures | Empty |
|---|---:|---:|---:|
| carieremd | 47 | 0 | 0 |
| eucareers | 86 | 9 | 0 |
| helsinkicity | 47 | 1 | 0 |
| usajobs | 21 | 3 | 0 |
| dfatke | 20 | 5 | 1 |
| dfatvn | 22 | 3 | 22 |
| eeasungeneva | 4 | 0 | 0 |
| dfatbn | 22 | 3 | 0 |
| jinji | 94 | 0 | 0 |
| dfatto | 23 | 2 | 23 |
| dfatza | 23 | 2 | 23 |
| irishhea | 24 | 0 | 0 |
| jerseyjobs | 47 | 0 | 0 |
| edmonton | 12 | 0 | 0 |
| dfatsg | 1 | 51 | 1 |
| euskadiope | 1 | 50 | 0 |
| werkensx | 4 | 0 | 4 |
| icmr | 7 | 5 | 0 |
| qldeducation | 2 | 48 | 0 |
| eeasch | 23 | 0 | 0 |
| eeasjo | 23 | 0 | 0 |
| karrierenrw | 22 | 1 | 0 |
| werkennl | 23 | 0 | 0 |
| dfevacancies | 23 | 0 | 0 |
| eeascu | 4 | 0 | 0 |
| frdiplomatie | 4 | 0 | 0 |
| eeasbb | 23 | 0 | 23 |
| eeasis | 23 | 0 | 0 |
| rcnbq | 4 | 0 | 0 |
| eeaslk | 5 | 0 | 5 |
| eeasmy | 5 | 0 | 0 |
| eeasnz | 5 | 0 | 0 |
| taiwanjobs | 1 | 0 | 0 |
| uradprace | 1 | 0 | 0 |
| eeasmd | 4 | 0 | 0 |
| eeasmk | 4 | 0 | 0 |
| eeasno | 4 | 0 | 0 |
| werkencw | 4 | 0 | 0 |
| nva | 1 | 0 | 0 |
| eeasgy | 4 | 0 | 0 |
| platsbanken | 4 | 0 | 0 |
| eeaswto | 3 | 0 | 0 |
| eeasus | 2 | 0 | 0 |
| choisirpublic | 1 | 0 | 0 |
| nycjobs | 1 | 0 | 0 |

### Negative observations and corrective mechanism

Direct read of a narrower archived window 2026-12-09 12:45–14:25 UTC corroborates:
- EU Careers at 12:48:38 received 429 and logged a computed earliest request epoch 1796824118 (13:48:38 UTC). At 13:03:54, 77 records were published, 44m44s before that deadline. That is evidence of an earlier refresh completion inconsistent with the logged wait, not a direct capture of the publisher's Retry-After header. At 13:19:51 another 77 published. Three later attempts (13:35:41, 13:50:47, 14:05:38) failed inventory-change checks; at 14:20:46, 79 published. [Issue #45](https://github.com/CodeDiggs/jobboard/issues/45) remained open in this pass.
- Singapore at 13:18:00 failed HTTP 520 and retained prior listings; at 13:29:24 published zero. [#152](https://github.com/CodeDiggs/jobboard/pull/152) addressed complete-empty recognition and two other feed repairs; worker reports publisher comparisons. The log corroborates recovery of the recorded publication, not independent proof the source really had no openings.
- [#153](https://github.com/CodeDiggs/jobboard/pull/153), merged 23859e010a3e0f50111bfec4aab072dbc77cc279, changed the indexed worker to unwrap typed rate-limit exceptions and persist deadlines atomically on disk. [feed_common.py](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/utils/feed_common.py) accepts integer seconds or HTTP date; falls back to one hour if missing or invalid. [test_render_hosting.py lines 188–223](https://github.com/CodeDiggs/jobboard/blob/e5df547687095bb93e851ffdbfc66927a09aa860/backend/tests/test_render_hosting.py#L188-L223) simulates a 7200-second limit, verifies durable file and preserved data through worker recreation, allows a different feed to run, then expires the file and tests resumption. Test source inspected, not newly executed. The historical PR reports 302 tests with one skip. It does not establish live end-to-end response to a subsequent real 429. The later pagination failures are not evidence the rate-limit fix failed.

## Claim updates and director packet

- C04: verified artifacts show explicit technical gates for human-directed policy; reported legal decisions and operational outcomes are not equivalent to independently verified legal rights. Scope exclusions and intentionally unindexed applicant paths are essential evidence.
- C05: a separate same-method reanalysis of the retained production archive reproduces the publisher worker's 45/45, 728 and 183 counts, plus quantify 102 empty publications. This is a stronger evidence level than repeating a worker's summary. It demonstrates retrospective auditability of the recorded process, not comparative development superiority.
- A human instruction to verify automatic updates prompted a worker audit and bounded technical repairs. Distinguish this from independent evidence that the fix solved all publisher or service problems. The documented shared-account attribution issue remains.
- Limitations: archive retention and coverage, static catalogue trust, lack of fresh live publisher checks, lack of independent legal review, unknown withdrawal delays, no human effort or conventional-development comparator.

Shared methodology repository lookup and exact assigned branch lookup again returned HTTP 404. No shared framework or director handoff route available. No replacement created. This supplemental director packet remains undelivered on the assigned project branch.

Next justified investigation: visa directory's distinction between an automated source check, detected changes, editorially confirmed changes and public notices; evaluate visa/translation ownership overlap against versioned evidence and real versus simulated events. Do not make application changes.

## Linked terminology correction — 2026-12-15

IJB-EXT-005/016 and PMR-006: references in this historical report to independent analysis, reproduction or verification of the same worker archive mean a separate same-provider re-execution, re-query, re-parsing or documentary check, not methodological independence. Positive evidence remains bounded by shared data, classification choices and tool access. No new underlying event or test execution is claimed. Original immutable versions and observations remain preserved. See the current reviewer-response record for additional denominator qualifications.

## Publisher evidence · C04–C05 — attribution supplement

jobboard-methodology · research/ai-methodology · 2026-12-16 ICT (UTC+07) · Observed research HEAD `03fba43c6de73f4339ee912952ddedc84fd2c16c`

The C05 refresh count comes from another analysis of the same retained source. Of 45 feeds, 38 produced at least one nonempty publication and seven produced only empty publications. The 911 returned rows cover 728 publications and 183 failures. Repetition of that calculation cannot establish archive completeness.

PROVENANCE_ID: IJB-METHOD-0060  
ORIGIN: The original research report is recorded under IJB-METHOD-0014. The researcher identified missing inline attribution during the owner-directed GitHub audit.  
TRIGGER: 2026-12-16 ICT (UTC+07) direct continuation. The historical triggers stay with the original records.  
SOURCE_REF: [Original report](https://github.com/CodeDiggs/jobboard/blob/87bfbd9da36b903d9be80e8ecdbd33c245842a3b/research/ai-methodology/publisher-policy-and-refresh.md) · [Terminology correction](https://github.com/CodeDiggs/jobboard/blob/731810f55781c94978996d2bc56f438ee8a4708c/research/ai-methodology/publisher-policy-and-refresh.md) · [IJB-METHOD-0014](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L14) · [IJB-METHOD-0016](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L16) · [IJB-METHOD-0036](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L36) · [IJB-METHOD-0049](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L49)  
DERIVED_FROM: IJB-METHOD-0014 · IJB-METHOD-0016 · IJB-METHOD-0036 · IJB-METHOD-0049  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology, research/ai-methodology. Observed 03fba43c6de73f4339ee912952ddedc84fd2c16c.  
ACTION: Link the original publisher report, its terminology correction and later C05 response. Preserve the distinction between feed counts, publications and failures.  
AUTHORITY: Standing documentary research remit and owner-directed additive notation repair on this research branch.  
VERIFIED_BY: The researcher checked the first report at 87bfbd9da36b903d9be80e8ecdbd33c245842a3b (blob 3d54be35a8571619174d11a627c5dfc3da6f66c3), the pre-supplement file at 03fba43c6de73f4339ee912952ddedc84fd2c16c and the linked project records. No source operation repeated.  
EVIDENCE_STATUS: The same-source evidence supports the bounded arithmetic. Publisher rights and historical job availability remain outside this check.  
ADOPTION_STATUS: Retrospective notation added to research/ai-methodology/publisher-policy-and-refresh.md. Original conclusions remain subject to the dated qualifications. No new case, publication or release decision.  
ORIGIN_CONFIDENCE: High for retrieved versions and the current correction. Historical authorship and execution retain their source qualifications.
