# Pass 3 — Visa verification and human-authorized organizational initiative

Date: 2026-12-10. Stream: jobboard-methodology. Research owner: John Giles. Read-only investigation of project operations. Prior project research HEAD f58015b64c9a98216ebf0d8021ada182a8707432; shared report 07c5737281859e01c72db179727eb9c226e92891. Main observed 88ab22ef635cd341c1e5e924ab9d78b9b335cdd4; visa permanent branch observed 679b408ef236991bd8042e1ffb94e2c4ef51b5ad (pinned source below). Times UTC unless otherwise specified. C06/C07 extend the existing case sequence; stable project-prefixed IDs IJB-C06/IJB-C07 are aliases, not new research streams. Earlier C01–C05 remain unchanged.

## Receipt and authority

The Methodology Director's [receipt and assignment, METHOD-COORD-20261210-002](https://github.com/CodeDiggs/human-ai-research-methodology/blob/77561de874578d0d513b709792af1fdf44785f0f/coordination/2026-12-10-first-receipts.md) explicitly identifies the first five-case document and exact blob b14602727eb4d280292a66a295ddab29c2a47333. It confirms intake and directs the planned visa audit, not exhaustive verification or manuscript adoption. The [organizational initiative instruction, METHOD-COORD-20261210-003](https://github.com/CodeDiggs/human-ai-research-methodology/blob/77561de874578d0d513b709792af1fdf44785f0f/coordination/2026-12-10-organizational-initiative.md) requests distinction between AI-proposed roles and human authorization, creation, registration, acknowledgment and actual contribution. The detailed register stays in this project. This public project record identifies the director's instruction by stable ID, without reproducing private repository materials.

The project coordinator's [handoff log merged through #178](https://github.com/CodeDiggs/jobboard/blob/04d3b3c74f4aa8832ee0a3ecbfac2f6395b95ebf/docs/project-coordination.md) and [#160 handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7573270706) were read. Acknowledge IJB-PROJECT-0006–0009: publisher-to-translation handoff (#176), unresolved reliability incident (#177), new research reporting channel, and restored shared access. This acknowledgment is not a claim to have resolved those defects or taken their implementation assignments. See C07 for role proposal evidence. The subsequent market-visibility directive and report (#183–184, comment 7574541667) are queued for next investigation, not adopted as independently verified findings in this pass.

## IJB-C06 (C06) — Monitoring versus confirmed changes

**Question:** Does evidence of scheduled source checks or a green deployment establish actual regulatory-change detection, verified legal guidance or successful publication? **Window:** Dec 9–10, 2026, initial pilot through merged #162 and two pinned production checkpoints. **Origin/authority:** owner instructed worldwide public visa directory, official evidence and conservative monitoring; later explicitly requested no account/login. Visa AI chose implementation, sources and testing; official publishers supply regulatory facts; schedule triggers execution. No inference of independent AI organizational agency. [Visa provenance records 001–007](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/docs/visa-provenance.jsonl#L1-L7) record participant attribution and the distinction. The exact complete original prompt and immutable chat message ID are unavailable; quoted prompt fragments in that register are not independently authenticated here.

### Implementation evidence and decision gates

[Initial #123](https://github.com/CodeDiggs/jobboard/pull/123) merged 2515d904148dcd7c876821bfddc193d5344b4c77; [#158](https://github.com/CodeDiggs/jobboard/pull/158) merged e578c493db083b585ca20088cc14dc1cf54409ef; [#162](https://github.com/CodeDiggs/jobboard/pull/162) merged 6436e268ae33dce73c998f62f3b049deba71bbf4. The source and tests inspected are at the later retained visa branch commit 679b408ef236991bd8042e1ffb94e2c4ef51b5ad. [Operational notes](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/docs/visa-directory.md) specify separate guest directory, EN/VI guide content, ten-language interface and public Atom. Remaining languages fall back to labeled English; 250 destinations does not mean 250 substantive guides.

| Stage | Verified mechanism from source | What it does not establish |
|---|---|---|
| Editorial guide | Guide content, claim-linked official sources, editorial date separate from fetch date | Human legal review, exhaustive individual eligibility |
| Retrieval | [visa_monitor.py L101–170](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/backend/utils/visa_monitor.py#L101-L170) uses approved HTTPS URLs, robots, crawl limits, bounded sizes, content checks, no unreviewed redirect; failures back off | Correct legal interpretation or every future amendment |
| First baseline | [L285–305](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/backend/utils/visa_monitor.py#L285-L305) records fingerprint and timestamps; conflicting first UK fee flags review | Historical change event |
| Different fingerprint | [L306–329](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/backend/utils/visa_monitor.py#L306-L329) defers ambiguous change to review | Actual regulatory change or permission to publish |
| Confirmation | [L196–264](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/backend/utils/visa_monitor.py#L196-L264) requires matching country/source/digests, claims, source URL and editorial fields; recurrence requires occurrence-linked predecessor. Narrow UK fee classifier can auto-confirm an isolated matching price change in all available language texts; leaves unknown dates null. | Human approval of every automated fee event; general-purpose regulatory interpretation |
| Publish and persist | [L330–397](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/backend/utils/visa_monitor.py#L330-L397) writes distinct event and claim overrides, persists state atomically; failed checks retain baseline and prior guidance; manually excluded sources skipped | Freshness of all retained guidance or successful public delivery of real changes |

The checked-in [transition file](https://github.com/CodeDiggs/jobboard/blob/88ab22ef635cd341c1e5e924ab9d78b9b335cdd4/backend/data/visa_transitions.json) is exactly an empty array at both the observed main and visa branch (blob fe51488c7066f6687ef680d6bfaa4f7768ef205c). This is evidence about editorial records in code, not a complete read of persistent live automatic events. Archived public API counts below are the evidence for actual notices at those times. Static instruments may miss new legislation at new URLs. No new legal advice or official-source queries performed in this research pass.

### Synthetic tests versus actual events

[Test definitions L15–129](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/backend/tests/test_visa_directory.py#L15-L129) explicitly construct synthetic digests, fee changes and fixture approval text, including repeated forward/back transitions and restart retention. They check no notice at baseline, ambiguity held, exact approval publishes once, duplicate unchanged, repeated automatic events receive distinct IDs and repeated editorial changes require fresh occurrence approval. Example amounts in fixtures are test data, not observed legal fee changes. Do not reproduce them as public notices. The researcher directly read the integrated candidate [CI job 148806213487](https://github.com/CodeDiggs/jobboard/actions/runs/48445005766/job/148806213487): 18 visa backend tests, 5 visitor-agreement tests and 7 readiness tests all reported OK; actual isolated browser applicant journey passed. Readiness HTTP 502s in that CI suite are simulations, not real outages. This is archived test execution evidence, not new independent test execution.

The visa ledger also records a negative history: initial anonymous-route regression, runner setup/selector faults, two early test-only changes on main before the later branch-first directive, and failed source coverage despite browser success. [Records 003–006](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/docs/visa-provenance.jsonl#L3-L6) are participant records here, not separately inspected initial test logs. Preserve that departure from the later process without retroactively treating it as a breach of a then-unissued rule.

### Actual recorded production outcomes (independently parsed retained log payloads)

| Measure | Dec 9 17:15:59 (#158) | Dec 10 01:07:51 (#162) |
|---|---:|---:|
| Reviewed guides / all destinations | 11/250 | 12/250 |
| Fully monitored / all destinations | 6/250 | 7/250 |
| Successful active source status | 83 | 100 |
| Manual only | 29 | 29 |
| Failed | 7 | 3 |
| Total source rows for reviewed guides | 119 | 132 |
| Successful / all rows | 69.75% | 75.76% |
| Published notices | 0 | 0 |

[Dec 9 log](https://github.com/CodeDiggs/jobboard/actions/runs/48359078283/job/148500299507) and [Dec 10 log](https://github.com/CodeDiggs/jobboard/actions/runs/48445420425/job/148807637849) were independently read and their PRODUCTION VISA COVERAGE JSON parsed by source row, not inferred from workflow conclusion. All 132 rows accounted for. Comparison: 13 new Sweden source rows OK and Netherlands 8/13 to 12/13 (four repaired extraction profiles, one still fails); 2 US redirects remain failed. Nine AU, two DE, eight JP and ten US sources are manual only. Sweden has 13/13, Vietnam 11/11. The seven fully monitored destinations are CA, GB, HK, IE, NZ, SE, VN. The two snapshots have changed denominators, so neither difference is a longitudinal success probability. Successful status is retrieval/validation; source rows represent latest persisted status, not 100 independently verified legal claims or 100 fresh checks during that exact run. 12/250 is 4.8%; 7/250 is 2.8%. No real confirmed regulatory-change publication observed at either checkpoint. Zero notices is neither proof no rules changed nor a monitor defect by itself.

The #158 release waited through three actual HTTP 502 probes and the #162 release through five. The latter reached two consecutive exact edition probes at 01:07:21.555906 UTC (80cae9d4fac1f7e386e5d7a4c578f7ce7b86ebfea2cc24db5d3f93bc8e79ecd4), guest applicant path passed at 01:07:30.366669 UTC. [Workflow metadata](https://github.com/CodeDiggs/jobboard/actions/runs/48445420425) verifies completed success on the #162 merge SHA. The release smoke's [report_monitoring L216–272](https://github.com/CodeDiggs/jobboard/blob/679b408ef236991bd8042e1ffb94e2c4ef51b5ad/jobboard-frontend/tests/live_visa_directory.py#L216-L272) asserts attempts/status consistency and reports incomplete upstream coverage separately. This explains how a green workflow can coexist with 29 manual and 3 failed sources. Actual five failed readiness probes are not five independent outages or a measured downtime interval. Root cause remains unknown.

**Adoption and evidence boundary:** source code and archived tests show implemented safeguards, operational applicant-path verification at specified revisions and partial monitoring recovery. No actual confirmed regulatory event in the inspected checkpoints, no independent legal review, no fresh source-monitor execution, no claim of complete worldwide coverage or general automation accuracy. Eligible as bounded descriptive research with limitations; no release authorization.

## IJB-C07 (C07) — Organizational initiative under human authority

**Question:** Who originates specialist roles, who authorizes them, and how does an organizational proposal become a working role? **Window:** Dec 8–10, 2026; existing case C01 is the predecessor. Director requested this attribution distinction (METHOD-COORD-20261210-003). Use proposal -> authority -> conversation/branch registration -> acknowledgment -> contribution as separate fields. No new role creation in this research pass.

| Example and origin | Capability gap / proposal and human authority | Registration, acknowledgment and actual contribution | Uncertainty or negative outcome |
|---|---|---|---|
| Human-origin Visa Directory | Owner specified separate worldwide visa guidance and monitoring; AI selected design and sources. See visa records 001–002/007 and #123. | Permanent feature/visa-directory verified; worker ledger through 068 and merged #162, archived source status and guest journey independently inspected in C06. | Initial conversation identity from reported history; complete original prompt not recovered. Worldwide completion and real change publication unverified. |
| Human-origin permanent branches, mixed-origin coordinator separation | Accessible owner directives: per-chat branches and separate oversight from implementation; coordinator chose issue format and branch name under authority. [AGENTS introduction](https://github.com/CodeDiggs/jobboard/commit/7b8b01c148be39c21aaa4d56ba055c9343db7735), [#160](https://github.com/CodeDiggs/jobboard/issues/160), prior C01. | Publisher pickup, Translation check-in and coordinator successor recorded on #160; verified branch refs and multiple operational reports. Human retains contract/expense authority. | Shared issue not proof each worker read each instruction; no estimate of duplication cost. |
| AI-recommended Marketplace, Accounts & Billing | Coordinator observed applicant/employer accounts, résumés, ads and payments lacked named ongoing owner; recommended a worker, first assignment, possible existing branch. [#160 comment 7572477488](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488), IJB-PROJECT-0004. | Prior feature branch feat/paid-placements-and-applicant-accounts exists at d896cf34fd45e5ea379075af07688dd775e30837; that is not a new role assignment. No subsequent acknowledgment identified in reviewed #160/comments or coordination log. | Proposal documented; human designation, conversation activation and worker contribution unverified. Do not call rejected or established. |
| AI-recommended Site Reliability & Releases | Coordinator identified cross-feature 502s, then tracked separate 503 and snapshot lock observations; recommended named worker and first assignment under John's authority. [#160 comment 7572562932](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572562932), [#177](https://github.com/CodeDiggs/jobboard/issues/177), IJB-PROJECT-0005/0007. | #177 remains open with zero comments at inspection. Proposed branch operations/site-reliability not observed among retrieved branch results; absence of branch from that listing not proof none exists. Coordinator tracking incident, not demonstrated reliability worker execution. | No verified authorization, worker pickup, root-cause result or contribution. Proposal not rejection, and no claim that a new chat would fix the issue. |
| Human-origin reporting requirement, AI-designed repository handoff | John asked coordinator to keep methodology researcher informed through repo; coordinator chose log and link mechanism, #178. | Verified merge 04d3b3c74f4aa8832ee0a3ecbfac2f6395b95ebf, two file changes described in PR; log and #160 handoff directly read; project researcher acknowledges evidence receipt this pass. Shared director first receipt independently retrieved. | Posting, receiving, reviewing, verifying and adopting distinct. No guarantee every future update reaches researcher. |

### Ownership overlap as a concrete boundary

Accessible owner message reported visa/translation overlap (prior H06). [Coordinator comment 7572477488](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488) assigns visa destination guidance and its translations to Visa; shared language controls and vacancy wording (including sponsorship) to Translation; permitted source use and Apply to Publisher Operations. One stream edits shared files, another reviews affected behavior.

A bounded integration example: #159 changed five translation-only paths (workflow, qualification tests/rules, ledger, exact live script); #162 changed four visa-only paths (guide data, visa tests, visa notes, visa ledger). Direct PR file-list comparison found zero shared paths between these two PRs. Visa records 064–066 describe waiting on changed main, comparing disjoint paths, rerunning checks and preserving merge tree. Actual candidate CI job verified in C06. This supports separation in those specific changes, not proof that overlap never recurred or all conflicts were solved. User reported overlap; exact duplicated work, cost and original causal mechanism not reconstructed.

### Cross-stream defect handoff (continuation of C03, not a new independent incident)

[Project coordinator #178 log](https://github.com/CodeDiggs/jobboard/blob/04d3b3c74f4aa8832ee0a3ecbfac2f6395b95ebf/docs/project-coordination.md) records publisher observations of a misleading Vietnamese recruitment title and initially login-gated Apply for board job 166851. Worker reported separate verified signed-out Apply fix via #174; translation correction routed to #176, verification still awaited at handoff. #177 tracks release-time 502s and later 503; no common cause proven. Distinct assignments rather than duplicate fixes. This pass confirms the handoff record, not fresh production reruns or final closure. Later Dutch embassy internship reports (comment 7573791191) illustrate another publisher-to-translation referral, with meaning of paid placement flagged; adoption unverified. Do not count repeated reports of same incident as independent evidence.

**Synthesis:** AI organizational recommendations are traceable contributions under human authority. Document proposal without assuming activation; actual adoption requires stronger evidence. Human-origin role assignments and mixed-origin implementation are distinguishable in this case. No claim of autonomous role creation, comparative efficiency or causal benefit. Public-release eligibility: provisional descriptive cases, sensitive details excluded, owner/director review required.

## Next work and limitations

Investigate the newly reported human directive to populate or hide empty job markets (#183/#184; #160 comment 7574541667): distinguish actual new vacancy acquisition from changes in visibility, test evidence from worker reports, and denominator of 250 versus visible 124. Follow up role authorization/pickup only if new artifacts establish it. No application changes, schedules, correspondence, legal review or public research publication performed. Keep research on permanent project branch; share only concise findings and evidence links on assigned shared branch. Director acknowledgment of this new pass remains separate from confirmed prior receipt.

## Visa monitoring and role proposals · C06–C07 — attribution supplement

jobboard-methodology · research/ai-methodology · 2026-12-16 ICT (UTC+07) · Observed research HEAD `03fba43c6de73f4339ee912952ddedc84fd2c16c`

In C06, parsing a saved workflow result means examining the existing output again. No separate monitor ran for this check. For C07, distinguish a proposal from authorization and pickup. Action 0055 qualifies the trigger in 0017. The record supports direct continuation and supplies no evidence of scheduled execution.

PROVENANCE_ID: IJB-METHOD-0061  
ORIGIN: The original research report is recorded under IJB-METHOD-0021. The researcher identified missing inline attribution during the owner-directed GitHub audit.  
TRIGGER: 2026-12-16 ICT (UTC+07) direct continuation. The historical triggers stay with the original records.  
SOURCE_REF: [Original report](https://github.com/CodeDiggs/jobboard/blob/5efbb56278e423e772ead509758de63fb2cb3fb2/research/ai-methodology/visa-monitoring-and-role-initiation.md) · [IJB-METHOD-0017](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L17) · [IJB-METHOD-0021](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L21) · [IJB-METHOD-0022](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L22) · [IJB-METHOD-0037](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L37) · [IJB-METHOD-0055](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L55)  
DERIVED_FROM: IJB-METHOD-0017 · IJB-METHOD-0021 · IJB-METHOD-0022 · IJB-METHOD-0037 · IJB-METHOD-0055  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology, research/ai-methodology. Observed 03fba43c6de73f4339ee912952ddedc84fd2c16c.  
ACTION: Add the provenance for the Visa and organizational report and qualify the historical wording about parsing and the trigger.  
AUTHORITY: Standing documentary research remit and owner-directed additive notation repair on this research branch.  
VERIFIED_BY: The researcher checked the first report at 5efbb56278e423e772ead509758de63fb2cb3fb2 (blob f2b6c5db30c475ccaebbd14e06a25d5aae1c8205), the pre-supplement file at 03fba43c6de73f4339ee912952ddedc84fd2c16c and the linked project records. No source operation repeated.  
EVIDENCE_STATUS: Pinned primary report and register checked. No new monitoring result, immigration judgment or confirmation of additional role activation.  
ADOPTION_STATUS: Retrospective notation added to research/ai-methodology/visa-monitoring-and-role-initiation.md. Original conclusions remain subject to the dated qualifications. No new case, publication or release decision.  
ORIGIN_CONFIDENCE: High for retrieved versions and the current correction. Historical authorship and execution retain their source qualifications.

## C06 follow-up · What changed beneath six successful release checks?

December 16, 2026 at 10:52 ICT (03:52 UTC) · `jobboard-methodology` on `research/ai-methodology` · [Research parent](https://github.com/CodeDiggs/jobboard/commit/ef2fbf772382dca99a46534b6cf63714a349246d)

**From December 10 to 14 the number of guides rose from 12 to 15, but the number with all source profiles passing fell from seven to four.** The count of passing profiles changed only from 100 to 99. Following the same sources across releases reveals why.

### IJB-METHOD-0080 · Recount of retained production checks

I revisited the two C06 jobs and four later jobs cited by the Visa workstream. This selection follows documented releases and does not establish an exhaustive run history. Each checkout matched its PR merge. I recalculated the [eight-file edition](https://github.com/CodeDiggs/jobboard/blob/af9a8575715e27ba8466d59928d3a6fd436806f9/backend/utils/visa_release.py) from the pinned sources and matched the recorded readiness value for every job. Each check ended successfully, each encountered HTTP 502 during readiness, and each coverage snapshot reported zero published notices.

| Release | Dec 2026 UTC | Guides | All profiles OK | Profiles | OK | Manual | Review | Failed | 502 probe lines |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [#158](https://github.com/CodeDiggs/jobboard/pull/158) | 09 · 17:15:59 | 11 | 6 | 119 | 83 | 29 | 0 | 7 | 3 |
| [#162](https://github.com/CodeDiggs/jobboard/pull/162) | 10 · 01:07:51 | 12 | 7 | 132 | 100 | 29 | 0 | 3 | 5 |
| [#237](https://github.com/CodeDiggs/jobboard/pull/237) | 12 · 00:10:28 | 13 | 5 | 151 | 101 | 42 | 6 | 2 | 3 |
| [#262](https://github.com/CodeDiggs/jobboard/pull/262) | 12 · 21:16:43 | 14 | 4 | 169 | 101 | 61 | 5 | 2 | 4 |
| [#280](https://github.com/CodeDiggs/jobboard/pull/280) | 12 · 21:48:18 | 14 | 4 | 172 | 101 | 64 | 5 | 2 | 4 |
| [#287](https://github.com/CodeDiggs/jobboard/pull/287) | 14 · 03:59:47 | 15 | 4 | 191 | 99 | 82 | 8 | 2 | 4 |

“All profiles OK” counts destinations. The four status columns count individual profiles. All snapshots list 250 destinations. The 934 rows across them are repeated observations. A profile is a configured source record. It can be manual, require review, return an error, or retain an earlier successful check. Each job’s coverage output is a state snapshot.

**The matched comparison.** I used country code, source ID and exact source URL to link #162 to #287. Of 132 starting profiles, 131 matched, one failed profile dropped out and 60 joined. Among the 131 matches only three source definitions changed, in their manual-monitoring fields. The underlying guide set also changed.

| Starting status or membership | Ended OK | Manual | Review | Failed | No match at end |
|---|---:|---:|---:|---:|---:|
| 100 OK | 89 | 3 | 8 | 0 | 0 |
| 29 manual | 0 | 29 | 0 | 0 | 0 |
| 3 failed | 0 | 0 | 0 | 2 | 1 |
| 60 added | 10 | 50 | 0 | 0 | 0 |
| Total | 99 | 82 | 8 | 2 | 1 |

The 53 additional manual profiles break down into 50 additions and three reclassifications. Canada, New Zealand and Vietnam ceased to have every profile OK. The [#262 change](https://github.com/CodeDiggs/jobboard/pull/262) put three Canadian profiles in manual mode. An existing New Zealand profile and an existing Vietnamese profile ended in review. These are changes in coverage and checking decisions. They do not establish a change in immigration policy or a decline in translation quality.

**Repeated observations.** The #262 and #280 snapshots were taken about 32 minutes apart. All 169 profiles common to both had identical emitted fields, including timestamps, statuses and errors. Three manual profiles were added. Both reported 101 successful profiles. Counting those reports as 202 fresh successes would overstate the evidence. This comparison cannot exclude unlogged activity.

**What the workflow checks.** The [readiness check](https://github.com/CodeDiggs/jobboard/blob/af9a8575715e27ba8466d59928d3a6fd436806f9/jobboard-frontend/tests/live_visa_directory.py#L93-L132) waits for two consecutive edition matches. The [coverage check](https://github.com/CodeDiggs/jobboard/blob/af9a8575715e27ba8466d59928d3a6fd436806f9/jobboard-frontend/tests/live_visa_directory.py#L215-L270) separately validates monitoring modes and recorded attempts. It permits failed and review statuses. A passing job provides evidence about the checked release and user journey. It cannot establish that all upstream sources were accessible or that no change occurred.

<details>
<summary>Reproduction and checksums for the six jobs</summary>

Use [replay_visa_coverage.py](replay_visa_coverage.py) with Python 3.10+ and a local archive. Store each job’s decoded log as `ARCHIVE/logs/<job ID>` without changing its UTF-8 bytes, initial byte order mark or line endings. Supply the eight original files per merge as `ARCHIVE/<full commit>/<path>`. The script lists paths and revisions. Run `python3 replay_visa_coverage.py ARCHIVE`. The same browser-check blob `81ee2307396e567fdc701512aaf1a51ecfe70935` was present at all six merges.

| Guide source at merge | Job | Recomputed edition | Decoded log SHA-256 |
|---|---|---|---|
| [#158](https://github.com/CodeDiggs/jobboard/blob/e578c493db083b585ca20088cc14dc1cf54409ef/backend/data/visa_guides.json) | [148500299507](https://github.com/CodeDiggs/jobboard/actions/runs/48359078283/job/148500299507) | `5f25fc0ffe067ca96a118f980e3b02d771476620e269ac60a6ff76a3594d3561` | `976c7a9121defbe4be66f27b7fcbf04992d2f5d3314d55c5ad010213a3e43ea2` |
| [#162](https://github.com/CodeDiggs/jobboard/blob/6436e268ae33dce73c998f62f3b049deba71bbf4/backend/data/visa_guides.json) | [148807637849](https://github.com/CodeDiggs/jobboard/actions/runs/48445420425/job/148807637849) | `80cae9d4fac1f7e386e5d7a4c578f7ce7b86ebfea2cc24db5d3f93bc8e79ecd4` | `e562934eb8eeca84b4db170c8e34ce48f92b3c7d4d481c39a2d35e0cbf3f78cf` |
| [#237](https://github.com/CodeDiggs/jobboard/blob/d6e39facfc8bcd26463a1867801a63f41dfe5803/backend/data/visa_guides.json) | [150400360429](https://github.com/CodeDiggs/jobboard/actions/runs/48903513751/job/150400360429) | `dc34470dbbc11f9b761d4afeb753578ebce758726435f706a2e585f98aa7d88c` | `a921e101700b68c3847144e3c84bdbc46f574af46918b074cb00e9067d9fbeaf` |
| [#262](https://github.com/CodeDiggs/jobboard/blob/78a917adfa824d9872758f3cea375d970ec8c984/backend/data/visa_guides.json) | [150802115402](https://github.com/CodeDiggs/jobboard/actions/runs/49027102789/job/150802115402) | `1b33fee4cc5a1068e149975ae124f5cbf7fbeee779f735814bed1340f22e2399` | `4f4958bfc78394a4afdb55df434516e091c89febaa3c045519ab4fd60a2e627d` |
| [#280](https://github.com/CodeDiggs/jobboard/blob/d67ad30f934de59d63a5edef57e4385f52643c4e/backend/data/visa_guides.json) | [150812441229](https://github.com/CodeDiggs/jobboard/actions/runs/49030300419/job/150812441229) | `e7cef3c8292347e63726eac2886dc564f4dd6457111e63ba9009d2d0fecef172` | `58d5733ba00452214c2504298ab95654b008ce3602466940bc663779d8a13fa8` |
| [#287](https://github.com/CodeDiggs/jobboard/blob/af9a8575715e27ba8466d59928d3a6fd436806f9/backend/data/visa_guides.json) | [151383779774](https://github.com/CodeDiggs/jobboard/actions/runs/49208927548/job/151383779774) | `a464e31030094451a71d52e11b226d707c6ee9e8c6eaa9b1be77425ae30fccd0` | `e252eeaa64380d081a70eb6492a67b855aeb853c3efe48cf2876a808d62f5f97` |

For each payload, match configured and emitted country–ID keys, require unique rows, compare manual status to configuration, check attempt and success timestamps where applicable and compare the aggregate values to counts from individual rows. The script rejected a modified edition file and an altered job log. No raw operational log is included.

</details>

<details>
<summary>Provenance for IJB-METHOD-0080</summary>

PROVENANCE_ID: IJB-METHOD-0080  
ORIGIN: The Visa and Reliability roles described release verification. The researcher selected six historical production checks to distinguish guide expansion, automatic checking and persisted observations.  
TRIGGER: December 16, 2026, 10:52 ICT (03:52 UTC) research checkpoint. Extend C06 after the successor cited #287 as evidence of a completed release.  
SOURCE_REF: The six release jobs, pinned configurations, check definitions and comparison above. Script SHA-256 82d4c19acb40bb7c5df1141b0c6e292a230ed8c45529d4de4d21af3fb76bd054. See research/ai-methodology/provenance.jsonl at IJB-METHOD-0080 for full references.  
DERIVED_FROM: IJB-C06 · IJB-METHOD-0079 · VISA-20261214-113 · VISA-20261216-132  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed ef2fbf772382dca99a46534b6cf63714a349246d.  
ACTION: Verify each checkout and eight-file edition, reconcile the six reported inventories, then match source profiles by country, ID and URL across releases.  
AUTHORITY: Owner-directed documentary research on the assigned branches and offline evidence checks. Application, release, coordination and publication decisions remain outside this role.  
VERIFIED_BY: The researcher inspected six completed jobs and decoded logs, recalculated six edition fingerprints, matched 934 profile observations to configuration, checked status counts and tested rejection of changed editions and logs.  
EVIDENCE_STATUS: From #162 to #287, 131 source profiles matched. Of 100 initially OK, 89 remained OK, eight moved to review and three to manual. Ten added profiles were OK. All 169 shared rows in #262 and #280 matched in every emitted field.  
ADOPTION_STATUS: Dated C06 extension. The later December 16 report remains attributed. No fresh source or production action, policy interpretation or notice verification.  
ORIGIN_CONFIDENCE: High for recorded values and snapshot comparisons. Status rows do not identify distinct network calls, policy changes, live accuracy or incident duration.

</details>

### IJB-METHOD-0081 · How a successor used an uncommitted change

The [December 16 handoff](initial-inventory.md#L449) supplies an opportunity to distinguish intent, acknowledgment and follow-through. The [earlier proposal](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7754165463) was separate from #300. The [coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7754199197) asked for continued isolated testing. The [successor](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758320016) acknowledged the request and linked the prior proposal. The [coordination register](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/docs/project-coordination.md#L949-L979) cites this receipt. A subsequent [test addition](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7758483857) refers to the earlier patch and reports 47 offline tests and a mobile check. The tests are worker-reported. I checked whether the saved changes depend on one another.

| Action | Exact proposal SHA-256 | Result on the pinned #300 base |
|---|---|---|
| [130](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7754165463) | `de2491d87e488a9937d580667efe0eb97604e3e6a25ca609f9b46f1b31b17ffd` | Applies alone. Changes the monitor and its tests. |
| [133](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7758483857) | `42943ef09619f62b224c9d46688f4f437deb04d9c9b17bc83460cf2fcb4aa5d6` | Fails alone in the test file at line 68. Applies after 130. |
| [134](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7758489556) | `715450254f64a4db1487e6f09658393209a3e6d1b66c5e5f213f013334de3876` | Applies alone. Keeps all keys and URLs. Ten Irish profiles move to manual in this proposal. |

All six orders were tested on temporary copies. The three with 130 before 133 produced the same files. The other three failed at 133. This differs from the [Translation example](git-notation-audit-2026-12-15.md#L379), where the later proposal applied on the original base and failed over its predecessor. A subsequent proposal can either depend on or replace earlier work. These observations describe the tested versions, without evidence that a worker caused an integration failure.

**Separate baselines.** The [main snapshot](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/backend/data/visa_guides.json) reproduced the #287 edition with 191 profiles. The [#300 candidate](https://github.com/CodeDiggs/jobboard/blob/3aeb301895255c6b59d00c1053a8f919c473b597/backend/data/visa_guides.json) had 210 profiles, 109 automatic and 101 manual. Applying 134 to that candidate alone yields 99 automatic and 111 manual. The [successor’s separate report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758418442) for December 16 describes 191 profiles with 91 OK, 82 manual, 11 in review and seven failed. It is excluded from the six archived jobs. The four Irish failures in that report cannot be equated to ten proposed holds or four distinct network requests. The [monitor](https://github.com/CodeDiggs/jobboard/blob/65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d/backend/utils/visa_monitor.py#L143-L176) can retain errors for a shared origin within a cycle. I did not independently access that day’s service logs or retry any source.

To repeat the proposal comparison, add `--proposals`, provide the three base files listed in the script under the #300 head and save the three original GitHub body strings as `ARCHIVE/comments/<numeric comment ID>.txt`. The script checks diff hashes with LF endings, then uses Git on disposable files. An altered diff failed verification. The comparison did not run proposed application code, contact external authorities or change the workers’ branches.

<details>
<summary>Provenance for IJB-METHOD-0081</summary>

PROVENANCE_ID: IJB-METHOD-0081  
ORIGIN: Visa 130 recorded the earlier proposal. Project coordination separated it from the queued candidate. Visa 131 and 133–134 attributed pickup and further work. The researcher tested dependency order.  
TRIGGER: December 16, 2026, 10:52 ICT (03:52 UTC) research checkpoint. Check whether dated successor evidence distinguishes a dependent addition from the alternative versions in the earlier Translation trace.  
SOURCE_REF: The three PR proposal comments, #160 receipts, pinned base and linked method above. Full hashes appear in the table. See research/ai-methodology/provenance.jsonl at IJB-METHOD-0081 for full references.  
DERIVED_FROM: IJB-METHOD-0075 · IJB-METHOD-0079 · IJB-PROJECT-0085 · IJB-PROJECT-0094 · VISA-20261216-129–134  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed ef2fbf772382dca99a46534b6cf63714a349246d.  
ACTION: Reconstruct three public proposal texts and test all six orders on isolated copies of the exact #300 inputs. Compare their relationship to the previous Translation handoff.  
AUTHORITY: Owner-directed documentary research on the assigned branches and offline evidence checks. Application, release, coordination and publication decisions remain outside this role.  
VERIFIED_BY: The researcher matched three diff digests and three Git input blobs, checked standalone and pairwise application, compared six orders, verified retained source keys and URLs, and rejected an altered patch. No proposed code ran.  
EVIDENCE_STATUS: Three orders produced the same files. All three require 130 before 133. Proposal 134 alone changes ten source profiles to manual. A separately reported four-row failure is not a ten-row failure count.  
ADOPTION_STATUS: The coordinator acknowledges the pickup. Textual dependency verified. The separate proposals were outside the tested #300 head. No integration or live adoption inferred.  
ORIGIN_CONFIDENCE: High for the archived patch dependency. The worker’s test reports remain attributed. Exact request count, effects of adoption and behavior under live use are unresolved.

</details>

### IJB-METHOD-0083 · Follow-up on the monitoring request

At 03:52:45 UTC on December 16, the [coordinator’s reply](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758572018) explicitly accepted the [03:44:11 request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758418442). The [decision](https://github.com/CodeDiggs/jobboard/blob/da710f80e9d27949b7dd89233aee3bd2707f6ff3/docs/project-coordination.md#L1010-L1037) assigns a monitoring-only change to the next integration of #300 if it can be isolated and tested. Otherwise it carries forward. The UK proposal remains separate.

I compared the Irish configuration at [#287](https://github.com/CodeDiggs/jobboard/blob/af9a8575715e27ba8466d59928d3a6fd436806f9/backend/data/visa_guides.json), [#300](https://github.com/CodeDiggs/jobboard/blob/3aeb301895255c6b59d00c1053a8f919c473b597/backend/data/visa_guides.json) and [the main snapshot](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/backend/data/visa_guides.json). The Irish guide objects match. Ten of the thirteen automatic profiles use the affected origin. The other three use separate employment origins. The selected scope therefore matches the [proposed ten-profile change](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7758489556). The decision names action 132, the request. It does not establish acceptance of every line of action 134, the proposal. The observed #300 head still contains all 13 automatic profiles. Implementation and post-change verification remain open.

<details>
<summary>Provenance for IJB-METHOD-0083</summary>

PROVENANCE_ID: IJB-METHOD-0083  
ORIGIN: Visa raised a monitoring problem. The project coordinator recorded a scope decision. The researcher checked whether the decision applied to the same profiles in the observed source files.  
TRIGGER: December 16, 2026, 10:56 ICT (03:56 UTC) research checkpoint. A coordinator response appeared after the first observation cutoff. Reconcile the decision before the Director handoff.  
SOURCE_REF: The linked request, decision, three historical configuration snapshots and proposal above. See research/ai-methodology/provenance.jsonl at IJB-METHOD-0083 for full references.  
DERIVED_FROM: IJB-METHOD-0081 · VISA-20261216-132 · VISA-20261216-134 · IJB-PROJECT-0096  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed 0dd5015d457e657478ce6402915b34e4d14160b4.  
ACTION: Link an explicit coordinator response to the original request and distinguish routing from later implementation.  
AUTHORITY: Owner-directed documentary research on the assigned branches and offline evidence checks. Application, release, coordination and publication decisions remain outside this role.  
VERIFIED_BY: The researcher verified both sides of the reply, compared the Irish guide object across three snapshots, grouped 13 profiles by origin and compared the selected ten with the staged patch result.  
EVIDENCE_STATUS: The request was accepted with integration conditions. Ten of the thirteen profiles share the affected origin. All 13 remain automatic in the observed candidate.  
ADOPTION_STATUS: Conditional routing verified. The decision cites 132. Acceptance of every line of 134, implementation and rollout remain unverified.  
ORIGIN_CONFIDENCE: High for message links, dates and configuration. Exact service request volume, cause and live effect are unknown.

</details>

### IJB-METHOD-0089 · From the monitoring decision to the tested candidate

**December 16, 2026 · C06 · UTC.** The [request at 03:44:11](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758418442) and [patch at 03:48:08](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7758489556) preceded the [coordinator decision at 03:52:45](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758572018). Visa committed [1d087c05](https://github.com/CodeDiggs/jobboard/commit/1d087c0519724c995d121c7649ea6be5ae9f1c6f) at 04:01:42 and [acknowledged the decision](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758789474) at 04:04:36. This updates the earlier observation without changing its cutoff.

I checked the proposal’s UTF-8 diff with final LF against SHA-256 `715450254f64a4db1487e6f09658393209a3e6d1b66c5e5f213f013334de3876` and applied it to temporary copies at [ce177f37](https://github.com/CodeDiggs/jobboard/commit/ce177f370b32c9abaa032e71683be127c41ff12a). The two files have different histories.

| File | Proposal compared with the implemented branch and PR test merge |
|---|---|
| [Guide configuration](https://github.com/CodeDiggs/jobboard/blob/1d087c0519724c995d121c7649ea6be5ae9f1c6f/backend/data/visa_guides.json#L1752-L1891) | Identical Git blob `8b380f6df97c3e466b78e4ccabca9994ec6f130a`. Removing only the manual flag and reason from ten profiles recovered the entire prior parsed dataset. All thirteen references remain. The three employment profiles retain automatic checks. |
| [Directory regression test](https://github.com/CodeDiggs/jobboard/blob/1cf59629c3035c524358c37991128c5dd2ca1646/backend/tests/test_visa_directory.py#L540-L608) | The proposed blob `cf652f3e70a8078834683b7807b28c0a5333010a` became `dbb772ea6c7ba929a963900bc458398a4bb5b1d3`. The branch added 30 lines and removed seven relative to the proposal. It checks the active set, repeated starts, retained history and visible source labels. |

The [hosted job](https://github.com/CodeDiggs/jobboard/actions/runs/49714849700/job/153143962461) checked out [1cf59629](https://github.com/CodeDiggs/jobboard/commit/1cf59629c3035c524358c37991128c5dd2ca1646), the test merge of the candidate into [3b60d7c0](https://github.com/CodeDiggs/jobboard/commit/3b60d7c0f89d4d53e97e04a838610876055839ab). The directory suite reported 24 tests and OK. The added test expects three simulated employment checks, zero on immediate restart, then three later. The log does not enumerate those calls. The [branch register](https://github.com/CodeDiggs/jobboard/blob/1d087c0519724c995d121c7649ea6be5ae9f1c6f/docs/visa-provenance.jsonl#L138-L139) describes local checks. At inspection #300 was open. The main Irish object matched the older candidate. No service behavior, publisher access or new guidance was verified here.

<details>
<summary>Provenance for IJB-METHOD-0089</summary>

PROVENANCE_ID: IJB-METHOD-0089  
ORIGIN: The Visa stream proposed a monitoring change. Oversight approved its scope. Visa implemented the change and expanded the test. The researcher compared the proposal with the later files.  
TRIGGER: December 16, 2026, 21:14–21:19 ICT (UTC+07). Resolve the open implementation question in the prior Visa follow-up.  
SOURCE_REF: The proposal, coordinator response, candidate, test merge, register and archived job above. Full references in research/ai-methodology/provenance.jsonl at IJB-METHOD-0089.  
DERIVED_FROM: IJB-METHOD-0083 · IJB-METHOD-0085 · VISA-20261216-134 · IJB-PROJECT-0096 · VISA-20261216-139 · VISA-20261216-140  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed def10e9291217a4342238d61e77696c3ec09e834.  
ACTION: Verify the posted patch hash. Apply its two files to the predecessor in scratch space. Compare the full configuration and test to branch, test merge and main.  
AUTHORITY: Owner-authorized documentary research, offline checks and reporting on the assigned research branches only. No authority to operate or release the application.  
VERIFIED_BY: Researcher verified proposal bytes, checked the two target blobs, reversed the field additions in memory and read the hosted command, checkout and terminal result. Decoded job SHA-256 9304e77396b8de8eb1aa295fd878a0a83bdc97867938ef0b7e657f7aac5ce18a.  
EVIDENCE_STATUS: Proposed guide data matches the later branch exactly. Test coverage changed. The 24-test directory suite passed on the PR test merge. The main snapshot still has the earlier Irish configuration.  
ADOPTION_STATUS: Implemented on the candidate and acknowledged by Visa. No evidence of a release or of reduced blocking in service.  
ORIGIN_CONFIDENCE: High for the branch transition, suite result and response link. Individual simulated call counts are expectations in the test and attributed worker observations.

</details>

### IJB-METHOD-0092 · The six reasons changed after the combined run

The [Visa report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7773623473) preceded the [coordinator’s follow-up](https://github.com/CodeDiggs/jobboard/blob/4a57b9a736afd0c22461e15e18f576c80900a98b/docs/project-coordination.md#L1115-L1117) and [14:20:11 UTC Visa commit](https://github.com/CodeDiggs/jobboard/commit/ef28fded4454250513bbecbc2b6195721809ae3d) on December 16. This resolves the branch wording question in [0091](https://github.com/CodeDiggs/jobboard/blob/f7d025a5ebc4461e07e2ca1d063b86c4d2c506bf/research/ai-methodology/initial-inventory.md#L602-L615). The sequence cannot establish who prompted whom.

Only six monitoring reasons changed in the full parsed guide dataset. Restoring the prior values for border, business, atypical, transit, study and stamps recovered the earlier data exactly. All ten manual flags and all three automatic Irish checks were retained. The four prior reasons remained unchanged.

The [later #300 job](https://github.com/CodeDiggs/jobboard/actions/runs/49818284757/job/153493392281) checked out [764bf050](https://github.com/CodeDiggs/jobboard/commit/764bf050d958a5ac35ccf6c6b1cba752adc4ec14). Its [test](https://github.com/CodeDiggs/jobboard/blob/764bf050d958a5ac35ccf6c6b1cba752adc4ec14/backend/tests/test_visa_directory.py#L540-L620) and [data](https://github.com/CodeDiggs/jobboard/blob/764bf050d958a5ac35ccf6c6b1cba752adc4ec14/backend/data/visa_guides.json#L1752-L1891) match the new head. The directory suite again reported 24 passing tests. One method now covers zero, four and ten saved failures in subtests, each with the repeated-start checks. The total alone hides this change. The earlier 415-test queue exercised the previous version. No deployment observed.

<details>
<summary>Provenance for IJB-METHOD-0092</summary>

PROVENANCE_ID: IJB-METHOD-0092  
ORIGIN: Visa identified six later denials and changed its reasons and test. Oversight recorded a matching request. The researcher rechecked the fixed primary-ID sample at the new Visa revision.  
TRIGGER: December 16, 2026, 21:22–21:23 ICT (UTC+07). Observe the next Visa commit after the earlier branch snapshot. Distinguish the new job from the coordinator’s pinned candidate.  
SOURCE_REF: The two Visa revisions, oversight decision, later test merge and job, and the matching notation addendum. Full references in research/ai-methodology/provenance.jsonl at IJB-METHOD-0092.  
DERIVED_FROM: IJB-METHOD-0089 · IJB-METHOD-0090 · IJB-METHOD-0091 · VISA-20261216-140 · VISA-20261216-141 · VISA-20261216-144 · IJB-PROJECT-0099  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed f7d025a5ebc4461e07e2ca1d063b86c4d2c506bf.  
ACTION: Compare the new data, tests and role register with the earlier head. Reconcile the fixed sample without extending its comment interval.  
AUTHORITY: Owner-authorized documentary research, offline checks and reporting on the assigned research branches only. No authority to operate or release the application.  
VERIFIED_BY: Researcher restored the six prior strings in memory and recovered the entire earlier parsed dataset. Both test-merge blobs match the branch. Verified the job total, the 139-row register prefix, the five new populated rows, the direct pointer for 140 and the unchanged Translation register. Decoded job SHA-256 0047e616d6fcc01e79d18fa0ba9d08c75b620c7c2d882f8e342a5f2a08b46355.  
EVIDENCE_STATUS: Six explanations changed, all ten manual flags retained. The same 24-test directory total now covers three simulated history states within one method. 16 of 18 fixed primary IDs matched at follow-up.  
ADOPTION_STATUS: Wording correction and Visa 140 recorded on the candidate. Translation 0157 and 0158 remain unmatched in the named register. No later deployment or full queue retest verified here.  
ORIGIN_CONFIDENCE: High for revisions, job, file equality and linkage. External access events remain attributed reports.

</details>
