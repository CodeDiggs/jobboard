# International Job Board: initial methodology inventory

**Stream:** jobboard-methodology  
**Research owner:** John Giles  
**Date:** 2026-12-10 (Vietnam local date); GitHub timestamps below in UTC.  
**Scope:** retrospective development-process research only. Project branch `research/ai-methodology`; assigned shared branch `streams/jobboard-methodology` in `CodeDiggs/human-ai-research-methodology`; director branch `streams/methodology-coordination`. This is a provisional project-scoped working inventory, not a publication or application-development change. Baseline main: [7eb4b57](https://github.com/CodeDiggs/jobboard/commit/7eb4b57cfda2caf44703aab27e3e851c84586038). This branch is in a public repository; no raw private chat transcripts, correspondence, contacts, credentials or nonpublic business details are copied.

## Evidence method

V = directly inspected repository artifact or recorded automated observation; P = participant report or accessible conversation excerpt/summary; I = inference from evidence; U = unknown. V for a test log means the specified check was recorded, not independent human replication, universal correctness, or proof of benefit. The GitHub account is shared: author/committer identity alone does not establish intellectual origin. Time-zone conversions and chat dates are approximate unless exact timestamps are supplied. No conventional-development control, labor-time baseline or counterfactual is available. Researcher inspected existing records and did not rerun application tests or alter production.

## 1. Organizational timeline

| Date | Observed event / origin | Evidence and limitation |
|---|---|---|
| 2025-11-04–05 | Human specified frontend-first Vite/React/TypeScript, Flask REST backend and a single repository; direct conversational assistance with local setup, debugging and commits. | P: historical chat summaries, dated Nov 4–5. V: [initial layout](https://github.com/CodeDiggs/jobboard/commit/9759abd579843a268855de4e92bfeacb633b225d), [registration/login integration](https://github.com/CodeDiggs/jobboard/commit/4c69c3ba280c4fcf2008d9e8a0edc416edb739b1), [backend stabilization](https://github.com/CodeDiggs/jobboard/commit/f7f762d6242793de2e41abbd347549b8e49045f3). No complete original transcript or proof of independent AI workers at this time. |
| 2025-11-06–26 | Human directed automatic source ingestion by country/region, with mock data restricted to tests; assistant proposed reusable provider pipeline (P). Japan feed/scraper, region drilldown and pagination developed. | [70e039a](https://github.com/CodeDiggs/jobboard/commit/70e039af109d416817c75e40ad58acbf1f0ef8be), [7484dfb](https://github.com/CodeDiggs/jobboard/commit/7484dfbbc9341ccdd0a7cb4721df9b80eb502204). Earlier participant reports describe API DNS/selector problems and mock fallback; not independently reproduced. |
| 2026-11-30 | Repository history resumes at scale: permission-aware feeds, country directory, accounts and placements, and national import work. | [#1](https://github.com/CodeDiggs/jobboard/pull/1), [#3](https://github.com/CodeDiggs/jobboard/pull/3), [#5](https://github.com/CodeDiggs/jobboard/pull/5), [#6](https://github.com/CodeDiggs/jobboard/pull/6), [#18 merge](https://github.com/CodeDiggs/jobboard/commit/db93de177afc687058f7cdbf159455a75d61e556). V for Git history, not assertion that every feature functioned in production. Repository history alone cannot establish absence of intervening work. |
| 2026-12-03–04 | Separate translation audit and publisher coordination identifiable in accessible project conversations (P). User directed language integrity, source accuracy and permission/liability boundaries. | [translation permanent branch](https://github.com/CodeDiggs/jobboard/tree/audit/mixed-language-title-salary-2026-12-04); [publisher stream record at baseline](https://github.com/CodeDiggs/jobboard/blob/7eb4b57cfda2caf44703aab27e3e851c84586038/docs/permission-contacts.md); [publisher provenance](https://github.com/CodeDiggs/jobboard/blob/7eb4b57cfda2caf44703aab27e3e851c84586038/docs/coordination-provenance.jsonl). Earliest chat creation exact time unknown. |
| 2026-12-08–09 | Owner mandated permanent per-chat branches and provenance. | P: Old - Jobboard Coordinator and Visa status page conversation excerpts. V: [AGENTS.md introduction, 2026-12-09 01:26:58Z](https://github.com/CodeDiggs/jobboard/commit/7b8b01c148be39c21aaa4d56ba055c9343db7735); [branch rules](https://github.com/CodeDiggs/jobboard/blob/e578c493db083b585ca20088cc14dc1cf54409ef/AGENTS.md). |
| 2026-12-09 | Visa directory becomes identifiable specialist branch with public guest guidance and change monitoring; translation successor instructed to preserve PR/branch and use exact IDs. | [#123 merged 00:17:59Z](https://github.com/CodeDiggs/jobboard/pull/123), [#158 merged 17:14:01Z](https://github.com/CodeDiggs/jobboard/pull/158), [#149 merged 15:51:46Z](https://github.com/CodeDiggs/jobboard/pull/149); P: Jobboard translation handoff excerpt. The recorded monitor checks are not proof of real rule changes. |
| 2026-12-09 17:15:37Z / Dec 10 local | Owner separates coordinator from hands-on work. Coordinator creates oversight branch and issue #160, preserving three specialist branches. | [#160, IJB-PROJECT-0001](https://github.com/CodeDiggs/jobboard/issues/160); owner instruction and coordinator record (P+V). Exact internal AI assignment/reception is not inferable from posting alone. |
| 2026-12-10 00:32–02:24Z | Workers report results on issue #160; oversight successor documents read-only handoff and ownership gaps. | [publisher pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7570621645), [translation check-in](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7570778166), [handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488), [release gap](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572562932), [cross-stream observation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572766042). |
| 2026-12-10 | Owner commissions this separate methodology stream. | Current instruction (P, direct authority). Research branch absent before creation; shared repo inaccessible (see handoff status). |

## 2. Responsibility map at snapshot

Branch refs directly retrieved on this pass (heads are snapshot observations, not deployment identifiers):

| Role | Branch and observed head | Responsibility |
|---|---|---|
| Human owner | Not a worker branch | Objectives, organizational changes, publisher policy, contract/expense decisions, authorization. |
| Coordinator | `coordination/project-oversight` @ e9d2980dcd2adcbe40deaf4d360a959750f60335 | Priorities, conflict resolution, evidence review, escalation. Not feature implementation. |
| Publisher operations | `coordination/publisher-coverage` @ fdfa4cda6a7f2854e84a59e59b24688ed23baf86 | Rights, sourcing, refresh/removal, workplace and original Apply route. |
| Translation audit | `audit/mixed-language-title-salary-2026-12-04` @ b6a5833c84429c54590878f6ef80b37d6365f66e | Shared language controls, vacancy wording, pay and sponsorship semantics; exact-ID tests. |
| Visa directory | `feature/visa-directory` @ 679b408ef236991bd8042e1ffb94e2c4ef51b5ad | Destination guidance, its translations, official source monitoring and verified change feed. |
| Methodology researcher | `research/ai-methodology` | Historical reconstruction and evidence, not operational work. |

[Scope boundary clarification](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488): one editing branch for shared files, other stream reviews affected behavior; visa owns guidance, translation owns listing wording and shared language controls, publisher owns permission and Apply. Proposed Marketplace, Accounts & Billing and Site Reliability & Releases workers had no confirmed assignment in the reviewed issue snapshot. Do not infer their later existence or absence.

## 3. Human intervention register / historical prompt library

Only short nonsensitive instruction excerpts or labeled paraphrases are recorded; no newly written prompts are represented as historical. Dates below are originating conversation dates/windows, not guaranteed exact message timestamps.

| ID | Historical source | Intervention | Documented consequence |
|---|---|---|---|
| H01 | Nov 4–26 2025 historical conversation summaries | Paraphrase: Vite/React/TS frontend first, Flask backend, automatic country data, mock only for tests. | Git history shows layout, REST integration and source ingestion; no causal efficiency estimate. |
| H02 | Old - Translation Audit Update (Dec 3 onwards) | Paraphrase: audit all languages, deepest Vietnamese; preserve salary, period, qualifications, sponsorship, exact posting/card/detail and persistence. | Translation branch, source-linked PRs, regression and live checks. |
| H03 | Old - Jobboard coordination update (Dec 3 onwards) | Paraphrase: exclude paid/insufficiently permitted sources, keep rights/decisions separate. | [#3](https://github.com/CodeDiggs/jobboard/pull/3) predates this directive; later ledger and issue #160 reflect continuing policy, not proof of legal sufficiency. |
| H04 | Old - Jobboard Coordinator (Dec 8–10) | Verbatim accessible excerpt: “Every chat needs their on GitHub branch that they work out of.” | AGENTS.md formalizes rule; branch heads above and subsequent handoff document adoption. |
| H05 | Old - Jobboard Coordinator (Dec 8–10) | Verbatim fragment: “henceforth, you just tell the other chats what to do please” | #160 assigns oversight-only coordinator and publisher worker, separate specialist branches. |
| H06 | Same coordinator conversation | Verbatim: “We had some overlap on visa and translation. Please continue” | #160 handoff clarifies ownership, shared-file edit/review rule. Duplicate work magnitude unknown. |
| H07 | Jobboard translation successor (Dec 9 onwards) | Paraphrase: retain permanent branch, verify specific jobs, improve shared translator rather than per-listing patches. | #149/#159/#164 and exact-ID evidence; origin of individual code changes not established by shared account. |
| H08 | Jobboard coordinator successor (Dec 10) | Paraphrase: take over read-only conversation, focus solely on coordination, surface unowned aspects. | IJB-PROJECT-0003–0005: recorded succession and two proposed ownership gaps. |
| H09 | Current methodology assignment (Dec 10) | Paraphrase: separate methodological research, preserve provenance, document negative cases, no application development or publishing. | Dedicated branch created from observed main; this inventory. |

No full historical prompt text is reconstructed where only summary evidence exists. AI proposals (P): the 2025 assistant proposed a reusable normalized provider pipeline; coordinator proposed branch naming, issue format and two additional workers in #160. These suggestions are distinct from owner direction and their actual adoption.

## 4. Three selected cases

### C01 — Role separation and read-only succession (organizational recovery)
Trigger: owner-requested separation and reported conversation loss. Intervention: permanent branches, external shared issue and handoff. Evidence: AGENTS.md introduction; issue #160 body; publisher acknowledgment 7570621645; translation check-in 7570778166; successor comment 7572477488 at 02:08:52Z. The same oversight branch and workboard are visible after succession; named worker outputs refer to continuing assignments. This supports documented continuity of assignments, not a measurement of recovered chat state or proof every worker received every message. The prior read-only state is a participant report, not independently diagnosed. Visa/translation overlap was explicitly recognized, but duplication cost is unknown.

### C02 — Bounded success of specialized translation verification
Owner required source-fidelity and reusable corrections. [#164](https://github.com/CodeDiggs/jobboard/pull/164) records the prior 367 residual Chinese code points and terminology problems, shared-rule candidate 7db199a5bb1b9aa791a014e4716dc9d6f996236f, merged 2026-12-10 01:18:06Z at 8162ee34e4901f964e6ba9f48571a68e58dfa5a9. [Run 48447223031 / job 148813940546](https://github.com/CodeDiggs/jobboard/actions/runs/48447223031/job/148813940546) was directly inspected: 20 EEAS journey records, CNC 162566 first reads complete with empty missing lists in all ten languages on revision ab94612f1012619bbaa96d064c081d21eff83b84d16af1cef5f7ed9891b8ce83, no reported workflow errors. The log itself says independent semantic review of captured clauses is still required. [Run 48450463734 / job 148825051378](https://github.com/CodeDiggs/jobboard/actions/runs/48450463734/job/148825051378) directly inspected: 32 pay + 20 work-authorization records, seven source IDs matched, zero failures. [#171](https://github.com/CodeDiggs/jobboard/issues/171) preserves unrelated missing-title/description observations from that audit, so 52/52 is field-specific, not universal translation quality. Inference: specialist workflow permits a reproducible, bounded success claim. No independent language-expert assessment or counterfactual speed comparison.

### C03 — Release interruptions, cross-stream defect and missing operational owner (failure/limitation)
[Run 48453515018 / job 148835453530](https://github.com/CodeDiggs/jobboard/actions/runs/48453515018/job/148835453530) on merge ea165aef2402eeb35fd75c0c69193b594ce82f65: directly inspected logs contain 22 pay and 15 authorization exact records; 32+20 attempted, 7 unexpected deployed revision/language assertions and 8 HTTP 502 errors. 37/52 checks verified; 15 not verified. A failed workflow is not proof of 15 semantic defects. [#172](https://github.com/CodeDiggs/jobboard/pull/172) merged 02:08:30Z at baseline main; the earlier failure overlaps this deployment window. [Coordinator gap record](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572562932) proposes site-reliability ownership; identifies timing, not cause. [Publisher observation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572766042) reports the UAE searchable vacancy ID 166851 and Lithuania referral, but also an erroneous Vietnamese recruitment title, login-gated Apply and transient 503/SQLite lock around snapshot publication. The worker requested translation handoff and kept Apply correction in publisher scope. These production observations are participant reports, not fresh independent measurements here. Earlier 502 root cause remains unknown; lock coincidence does not prove it. Adoption of reliability worker and defect resolution not confirmed. Inference: specialization creates explicit interdepartmental dependencies and can expose unowned operational responsibilities; it does not prevent release failures.

## 5. Claim-to-evidence and operational measurements

| Claim | Evidence | Status/limit |
|---|---|---|
| Human-origin branch ownership and scope separation | H04–H06; AGENTS.md; #160 IJB-PROJECT-0001/0003 | P+V for directive and documented adoption; individual implementation authorship U. |
| Permanent branch continuity across read-only succession | #160 comments 7570621645, 7570778166, 7572477488; observed branch refs | V for external record; underlying chat failure and actual state recovery P/U. |
| Translation verification on specified release | C02 job logs | V for 20 EEAS records, 10/10 complete CNC first reads, 52/52 targeted fields; broad correctness U. |
| Subsequent incomplete verification | C03 log | V: 37/52, 7 revision/language and 8 gateway failures; cause U. |
| Cross-worker handoff and ownership gap | #160 comment 7572766042 and coordinator comment 7572562932 | V for posted reports, P for live observations, U for receipt/adoption/closure. |
| Automated acquisition and maintenance | #157 and #172; publisher reports | V for PR artifacts, P for 45-feed audit and 41,063-ad snapshot, no independently repeated import/expiry checks. |
| Efficiency advantage over conventional development | No comparative experiment or person-hours | U; no superiority claim. |

The #164 production workflow metadata spans 01:18:09Z to 01:22:09Z (4 minutes), and #170's spans 02:04:13Z to 02:13:08Z (8m55s). These are workflow record intervals, not labor time, development cycle duration or service downtime.

## 6. Unresolved investigations

- Recover complete dated historical prompts and identify first assignments, without copying private transcripts into this public repository.
- Audit early source ingestion and publisher permission/expiry evidence, including denied or failed paths and actual outcomes, without accessing or reproducing private correspondence unnecessarily.
- Trace visa monitor test versus actual rule-change publication, and cross-stream conflict resolution before/after role clarification.
- Verify later response to #160 cross-stream handoff and newly proposed departments; do not count posting as receipt.
- Measure comparable lead time, rework, failure/recovery and human intervention effort where actual data exist. No invented labor statistics.
- Independently inspect test assertion coverage and repeatability in subsequent read-only research; current inspection is of retained logs, not a fresh production test.

## 7. Director handoff packet — not delivered

Provisional cross-project findings: (1) project history and #160 support human-directed decomposition and persistent coordination artifacts; (2) bounded verification supports limited specialist success, with the log explicitly requiring independent semantic review; (3) subsequent release interruptions and an identified scope gap show that durable branch ownership is not sufficient for operational reliability. Compare these mechanisms against other project case studies without assuming performance superiority.

Shared repository lookup and branch search returned 404/action failure and issue search returned 422. A 404 may mean absent repository or insufficient connection access; existence cannot be determined. No shared branch or replacement repository created; no director framework retrieved, no shared handoff delivered. This packet is retained here for eventual authorized reporting. No application branches changed or merged, no publisher contact, production operation, schedule or formal publication performed. See separate provenance register for actions and evidence classification.

## Initial inventory · C01–C03 — attribution supplement

jobboard-methodology · research/ai-methodology · 2026-12-16 ICT (UTC+07) · Observed research HEAD `03fba43c6de73f4339ee912952ddedc84fd2c16c`

The opening inventory recorded a handoff that had yet to reach the shared repository. Action 0016 records the later submission of C01–C05 and 0017 records director receipt. Action 0055 clarifies the trigger for 0017. The early inventory still describes the earlier observation.

PROVENANCE_ID: IJB-METHOD-0059  
ORIGIN: The original research report is recorded under IJB-METHOD-0007. The researcher identified missing inline attribution during the owner-directed GitHub audit.  
TRIGGER: 2026-12-16 ICT (UTC+07) direct continuation. The historical triggers stay with the original records.  
SOURCE_REF: [Original report](https://github.com/CodeDiggs/jobboard/blob/3bda93f843b9521bb02a76a28989d922ab0709e5/research/ai-methodology/initial-inventory.md) · [IJB-METHOD-0007](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L7) · [IJB-METHOD-0016](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L16) · [IJB-METHOD-0017](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L17) · [IJB-METHOD-0055](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L55)  
DERIVED_FROM: IJB-METHOD-0007 · IJB-METHOD-0016 · IJB-METHOD-0017 · IJB-METHOD-0055  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology, research/ai-methodology. Observed 03fba43c6de73f4339ee912952ddedc84fd2c16c.  
ACTION: Separate the original inventory from later submission and receipt. Retain the initial three cases and the limits on inferring authorship from a shared account.  
AUTHORITY: Standing documentary research remit and owner-directed additive notation repair on this research branch.  
VERIFIED_BY: The researcher checked the first report at 3bda93f843b9521bb02a76a28989d922ab0709e5 (blob fb01ffe51f6ca09a8c8ef3a5e97506de99cb8c8f), the pre-supplement file at 03fba43c6de73f4339ee912952ddedc84fd2c16c and the linked project records. No source operation repeated.  
EVIDENCE_STATUS: Original inventory and later delivery records located. No new historical attribution or causal finding.  
ADOPTION_STATUS: Retrospective notation added to research/ai-methodology/initial-inventory.md. Original conclusions remain subject to the dated qualifications. No new case, publication or release decision.  
ORIGIN_CONFIDENCE: High for retrieved versions and the current correction. Historical authorship and execution retain their source qualifications.

## Evidence update for C01–C03 · December 16, 2026

**The translation handoff preceded the permanent branch rule and dedicated oversight.** By December 1, 2026, the owner described a separate translation conversation, and one workstream was already using code introduced by the other. The December 9 rule and assignment board formalized an existing practice. A later exception allowed two roles to share one branch.

This updates the December 10 snapshot above. The [project acknowledgment](https://github.com/CodeDiggs/jobboard/blob/c71523e814a76ca91e9c4a5b38241a1693bb934d/docs/project-coordination.md#L57-L65) records later Director receipt of the first five cases. This pass retains the original three cases within the ten-case series. The provisional findings stay subject to review.

**Scope.** `jobboard-methodology` on `research/ai-methodology`. Reviewed December 16 at 07:45 ICT (00:45 UTC). Research parent [826e60b5](https://github.com/CodeDiggs/jobboard/commit/826e60b5f8b0104f03669f68d5b049ee1d4460d5), project main [fcf4693d](https://github.com/CodeDiggs/jobboard/commit/fcf4693d809ae2b95cd099688971fb184d5e11eb), oversight [c71523e8](https://github.com/CodeDiggs/jobboard/commit/c71523e814a76ca91e9c4a5b38241a1693bb934d). Event times below use UTC. V identifies a retrieved artifact, P an attributed statement, I an interpretation and U an unresolved question. A shared GitHub identity does not establish individual authorship.

### C01 · How specialization and succession became visible

#### Additions to the historical prompt and intervention register

These are paraphrases of accessible message summaries or attributed project records. None is a reconstructed quotation or a suggested prompt. Dates indicate the available record, which can postdate the decision.

| ID and UTC date | Human instruction or report (P) | AI proposal or response (P) and artifact check (V) | Limit |
|---|---|---|---|
| H10 · Nov 4–6, 2025 | The owner approved a frontend-first React, TypeScript and Vite setup, chose Flask and asked for one repository. He reported running local commands and later proposed moving data work to a new conversation. | The assistant suggested a Flask design and helped troubleshoot local setup. The [layout](https://github.com/CodeDiggs/jobboard/commit/9759abd579843a268855de4e92bfeacb633b225d) preceded [registration and login integration](https://github.com/CodeDiggs/jobboard/commit/4c69c3ba280c4fcf2008d9e8a0edc416edb739b1) and the [backend reorganization](https://github.com/CodeDiggs/jobboard/commit/f7f762d6242793de2e41abbd347549b8e49045f3). | The proposal to move a topic is evidence of intent. Concurrent specialist ownership in 2025 remains U. |
| H11 · Nov 6–26, 2025 | After a reported lookup failure, the owner accepted a browser-based retrieval proposal. He wanted country selection to choose the source, with dummy data confined to testing. He later reported an apparent return to mock results during regional navigation. | The assistant proposed Playwright and later a reusable provider design. [Browser code](https://github.com/CodeDiggs/jobboard/blob/70e039af109d416817c75e40ad58acbf1f0ef8be/backend/utils/scrape_gaijinpot_playwright.py) and [pagination changes](https://github.com/CodeDiggs/jobboard/commit/7484dfbbc9341ccdd0a7cb4721df9b80eb502204) exist. | The Nov 10 commit at 17:27:06 predates the retrieved 17:32 discussion of generalizing the approach. That discussion cannot establish the earlier code’s origin. The regional symptom was not re-tested. |
| H12 · Nov 30–Dec 1, 2026 | On restart, the owner distinguished sources usable now from those needing permission. On Dec 1 at 15:42:42 he requested accurate interface and separately selectable card translation on its own branch. | [Source controls](https://github.com/CodeDiggs/jobboard/commit/f1240699d83a35e47a22cc6b45f1f3a407a7f0ed) precede the Dec 1 translation work. The [#33](https://github.com/CodeDiggs/jobboard/pull/33) response distinguished interface language from translation of listing text. | The choice of a technical provider and actual runtime availability are separate questions. No legal assessment. |
| H13 · Dec 1, 2026 | At 17:13:44 the owner told the original workstream that a separate translation chat had started. | The original assistant acknowledged at 17:13:52, retained publisher work and proposed checking for overlapping edits. The next publisher PR explicitly cites [#33](https://github.com/CodeDiggs/jobboard/pull/33). | This is the earliest explicit split located in the reviewed material. It supplies no creation timestamp, conflict count or exhaustive list of earlier chats. |
| H14 · Dec 9–10, 2026 | At 17:12:40 on Dec 9 the owner assigned oversight and separate objectives. On Dec 10 he requested coordination only, flagged overlap and reported that a predecessor had become read-only. | [The board](https://github.com/CodeDiggs/jobboard/issues/160) opened Dec 9 at 17:15:37, or Dec 10 at 00:15:37 ICT. The [first direction check](https://github.com/CodeDiggs/jobboard/commit/1a1b5c0181de612bf51aec0df9b10ba45b1bd1e7) and [successor record](https://github.com/CodeDiggs/jobboard/commit/1128958a2ef3ff36ab9bb7db50475b924f8fb413) preserve the same coordinator stream and branch. | Posting time is observable. The conversation failure, individual receipt of each instruction and recovery of private context are not independently observable. |

#### What crossed the boundary on December 1

| Merge time | Pinned evidence | What it establishes |
|---|---|---|
| 17:14:48 · [#33](https://github.com/CodeDiggs/jobboard/commit/ecdb2fbd12139f6e5751cdffeca40516a2480232) | [Language helper](https://github.com/CodeDiggs/jobboard/blob/ecdb2fbd12139f6e5751cdffeca40516a2480232/backend/utils/site_language.py) and [provider condition](https://github.com/CodeDiggs/jobboard/blob/ecdb2fbd12139f6e5751cdffeca40516a2480232/backend/utils/listing_translation.py#L121-L124) | The `feat/site-and-listing-translation` change added a common helper. Its server path could return no translations when unconfigured. This branch is distinct from the subsequent audit branch. |
| 17:36:44 · [#34](https://github.com/CodeDiggs/jobboard/commit/027478e12f38631a002ccadc64f8d5d217d5bec1) | [Publisher route](https://github.com/CodeDiggs/jobboard/blob/027478e12f38631a002ccadc64f8d5d217d5bec1/backend/routes/getonboard_website.py#L1-L35) and [page template](https://github.com/CodeDiggs/jobboard/blob/027478e12f38631a002ccadc64f8d5d217d5bec1/backend/app/templates/getonboard.html) | Get on Board used that helper to render localized labels and preserved language in page links. The page did not contain its own language selector. The helper at both merges has Git blob `3b2b9f9b0d0d19d5ccf8cebfc85c8deacb6ee05a`. |
| 19:39:08 · [#35](https://github.com/CodeDiggs/jobboard/commit/cff452da909c1c8602c7c4243a2c4146c5038d36) | [Control](https://github.com/CodeDiggs/jobboard/blob/cff452da909c1c8602c7c4243a2c4146c5038d36/backend/app/templates/publisher_controls.html#L1-L9) and [regression test](https://github.com/CodeDiggs/jobboard/blob/cff452da909c1c8602c7c4243a2c4146c5038d36/backend/tests/test_getonboard.py#L74-L98) | The publisher change added a selector and tests for retaining the city, page, chosen language and original notice. |
| 19:51:45 · [#37](https://github.com/CodeDiggs/jobboard/commit/ac4deabd5475b694b862ccae07f0403394bb87d0) | [Local fallback](https://github.com/CodeDiggs/jobboard/blob/ac4deabd5475b694b862ccae07f0403394bb87d0/backend/utils/listing_translation.py#L247-L261) and [publisher notice](https://github.com/CodeDiggs/jobboard/blob/ac4deabd5475b694b862ccae07f0403394bb87d0/backend/app/templates/getonboard.html#L21-L30) | The general service added local translation for outstanding fields. This particular publisher page still identified its text as supplied by the publisher. |

The three adjacent merge comparisons all show the earlier revision in the later history. The original [#34](https://github.com/CodeDiggs/jobboard/pull/34) description explicitly credits the merged translation work. This supports reuse with an incomplete first integration. PR test counts remain participant reports here. The head-specific pull-request workflow queries for these four PRs returned no runs. Local tests and other triggers remain possible.

#### Responsibility map and evidence of pickup

The original #160 board distinguished three implementation assignments from oversight. The December 16 board section headed 07:05 ICT listed **11 worker roles across 10 distinct project branches**, excluding the coordinator from both counts and counting research once. The two marketing roles shared a branch by owner direction. This is a count of assignments, with no inference about simultaneous activity or personnel.

| Role and scope | Permanent branch | Dated evidence and limit |
|---|---|---|
| Project coordinator · priorities, review and escalation | `coordination/project-oversight` | [Dec 10 oversight](https://github.com/CodeDiggs/jobboard/commit/1a1b5c0181de612bf51aec0df9b10ba45b1bd1e7) → [succession](https://github.com/CodeDiggs/jobboard/commit/1128958a2ef3ff36ab9bb7db50475b924f8fb413) → [methodology handoff log](https://github.com/CodeDiggs/jobboard/commit/04d3b3c74f4aa8832ee0a3ecbfac2f6395b95ebf). The owner retained scope and spending decisions. |
| Publisher Operations · source permissions, refresh and original Apply route | `coordination/publisher-coverage` | [IJB-COORD-0022](https://github.com/CodeDiggs/jobboard/blob/7b8b01c148be39c21aaa4d56ba055c9343db7735/docs/coordination-provenance.jsonl#L22) attributes the branch rule to the owner and its repository implementation to the coordinator. [Rule merged](https://github.com/CodeDiggs/jobboard/commit/2f37419ef133ae4d601f231e20fb231383ead294) Dec 9, [worker pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7570621645) Dec 10. |
| Translation · shared controls and vacancy wording | `audit/mixed-language-title-salary-2026-12-04` | [#95](https://github.com/CodeDiggs/jobboard/pull/95) opened Dec 4. [IJB-TR-0001](https://github.com/CodeDiggs/jobboard/blob/623613f4836057051e9607e01d9956976b5e2abc/docs/translation-provenance.jsonl#L1) reports branch reuse. The [#95 head is an ancestor of #140](https://github.com/CodeDiggs/jobboard/compare/c6e6a763b692d530e28abc4c8e658ee8c34a39bd...a9b2d1deaf6852114a9128718f949102832ff3c2). [Dec 10 check-in](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7570778166). |
| Visa · official sources, guidance text and change notices | `feature/visa-directory` | [Owner mandate as recorded by the worker](https://github.com/CodeDiggs/jobboard/blob/3aeb301895255c6b59d00c1053a8f919c473b597/docs/visa-provenance.jsonl#L1), [Dec 9 merge](https://github.com/CodeDiggs/jobboard/commit/2515d904148dcd7c876821bfddc193d5344b4c77) and [Dec 11 successor acknowledgment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7608247651). Guidance ownership includes its own translations. |
| Site Reliability · release and service incidents | `operations/site-reliability` | [Dec 10 coordinator proposal](https://github.com/CodeDiggs/jobboard/commit/e9d2980dcd2adcbe40deaf4d360a959750f60335) and [Dec 11 pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604883369). See [incident #177](https://github.com/CodeDiggs/jobboard/issues/177) for residual gaps. |
| Marketplace · accounts, applications and billing | `feat/paid-placements-and-applicant-accounts` | [Nov 30 feature work](https://github.com/CodeDiggs/jobboard/commit/cb49e718628b78367d2b8382dd830bdbe72553ba) predates the [Dec 10 proposal](https://github.com/CodeDiggs/jobboard/commit/6b35159b87fe5df4cf2fb346b013b069568530c7) and [Dec 11 pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604978833). An existing branch alone cannot date role activation. |
| Employer Sales · prospect assessment | `growth/employer-acquisition` | [Dec 11 pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620592480) and [#247](https://github.com/CodeDiggs/jobboard/pull/247). No inference of contact, sale or payment. |
| Job-Seeker Growth · distribution and measurement | `growth/jobseeker-acquisition` | [Dec 11 pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7622317868) and [#251](https://github.com/CodeDiggs/jobboard/pull/251). A candidate URL is insufficient evidence of a campaign or application. |
| Marketing Strategy · messaging and planning | `marketing/brand-campaign` | [Dec 14 assignment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687567790) designates `docs/marketing/`. |
| Creative Production · assets | `marketing/brand-campaign` | [IJB-PROJECT-0066](https://github.com/CodeDiggs/jobboard/blob/c71523e814a76ca91e9c4a5b38241a1693bb934d/docs/project-coordination.md#L380-L388) records the exception and separate `marketing/creative/` path. Sharing a branch does not demonstrate receipt by both roles. |
| FAQ · applicant guidance and navigation | `feature/faq-page` | [Dec 15 pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7721149407) and [IJB-PROJECT-0080](https://github.com/CodeDiggs/jobboard/blob/c71523e814a76ca91e9c4a5b38241a1693bb934d/docs/project-coordination.md#L563-L575) assign page work to FAQ and continuing language checks to Translation. |
| Methodology · documentary research | `research/ai-methodology` | [Dec 10 acknowledgment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7577774918) and the [prior research register](https://github.com/CodeDiggs/jobboard/blob/826e60b5f8b0104f03669f68d5b049ee1d4460d5/research/ai-methodology/provenance.jsonl). The Director separately tracks receipt. |

**From proposal to pickup.** The December 10 record left Marketplace and Reliability unassigned. On December 11 the owner reported missing both recommendations until a reviewer surfaced them. [IJB-PROJECT-0019](https://github.com/CodeDiggs/jobboard/blob/c71523e814a76ca91e9c4a5b38241a1693bb934d/docs/project-coordination.md#L93-L102) attributes that step to the owner. The worker acknowledgments record Reliability pickup at 00:06:36 and Marketplace pickup at 00:11:10 UTC. Their later technical work has its own [C07 follow-up](https://github.com/CodeDiggs/jobboard/blob/826e60b5f8b0104f03669f68d5b049ee1d4460d5/research/ai-methodology/role-adoption-and-operational-recovery.md). The reviewer's causal influence cannot be measured from these records.

**Coordination finding.** The [Dec 10 handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488) assigned one editor for a shared file and a reviewer from the other stream. The explicit division was guidance to Visa, shared controls and employer text to Translation, and permission and Apply to Publisher Operations. The later FAQ assignment reuses that separation. Duplicate work avoided and labor saved remain unknown.

**Snapshot check.** For the mutable board, SHA-256 of the UTF-8 body before the first literal `<details>` was `ad2bcbfac05085a39a5561eba9f6fe68fb91011dba2b29bda484c46142b0954b`. The Dec 10 handoff comment body hash was `82931a331f3c2e14bd767ff71e9424e94537c33485e18d4df3a2098a4400afc9`. The linked commits above preserve the underlying decisions if the board changes.

### C02 and C03 · What the release checks actually measured

**C02 · Bounded success.** The [multilingual job](https://github.com/CodeDiggs/jobboard/actions/runs/48447223031/job/148813940546) ran on the [#164 merge](https://github.com/CodeDiggs/jobboard/commit/8162ee34e4901f964e6ba9f48571a68e58dfa5a9). It recorded 20 complete EEAS listing/language pairs and 10 complete first reads of CNC job 162566 across ten languages. The job explicitly calls for independent semantic review. The separate 52-check success was a **pull-request check for [#169](https://github.com/CodeDiggs/jobboard/pull/169)** against the live service before #169 merged. Both sets of readings reported translator revision `ab94612f…`. They do not establish that a new #169 production release passed all 52 checks.

**C03 · Interrupted verification.** The [#170 push](https://github.com/CodeDiggs/jobboard/commit/ea165aef2402eeb35fd75c0c69193b594ce82f65) ran the same pay and authorization script as the #169 check. Both script versions have Git blob `1c7f72ba2e02b4c3e7cafdc5496c5c5cdc4dc075`. For each run, I matched the distinct language and job ID combinations in the exact records and failure array. All four runs below covered the same set of 52 target pairs. The scripts and served revisions changed later. These are repeated observations of a selected set.

| Trigger and retained job | Pay / 32 | Work authorization / 20 | Interpretation |
|---|---:|---:|---|
| [#169 PR](https://github.com/CodeDiggs/jobboard/actions/runs/48450463734/job/148825051378) | 32 | 20 | Seven source IDs matched. No reported failures. Two guest tests expected a login control under the earlier rules. |
| [#170 push](https://github.com/CodeDiggs/jobboard/actions/runs/48453515018/job/148835453530) | 22 | 15 | 37 exact pairs. Seven Vietnamese checks stopped at the combined revision/language assertion and eight requests returned HTTP 502. No pair occurred in both sets. |
| [#173 push](https://github.com/CodeDiggs/jobboard/actions/runs/48490494608/job/148959919236) | 32 | 20 | All 52 field records appeared, yet two of those pairs then failed the guest login-button expectation. The workflow failed. |
| [#187 push](https://github.com/CodeDiggs/jobboard/actions/runs/48701761717/job/149702839407) | 31 | 19 | The two revised guest journeys passed. Two different Simplified Chinese reads returned HTTP 502. The workflow remained incomplete. |

The two numeric columns count distinct pairs with `PAY EXACT` or `AUTH EXACT` output. The [pay script](https://github.com/CodeDiggs/jobboard/blob/ea165aef2402eeb35fd75c0c69193b594ce82f65/jobboard-frontend/tests/live_pay_authorization.py#L99-L155) emits these lines before completing its assertions. I checked per-pair failures against each final result and inspected the [caller](https://github.com/CodeDiggs/jobboard/blob/ea165aef2402eeb35fd75c0c69193b594ce82f65/jobboard-frontend/tests/live_pay_authorization.py#L225-L248) for later browser failures. The [identity test](https://github.com/CodeDiggs/jobboard/blob/ea165aef2402eeb35fd75c0c69193b594ce82f65/jobboard-frontend/tests/live_pay_authorization.py#L81-L87) combines two conditions. It cannot tell us which condition failed. [Issue #171](https://github.com/CodeDiggs/jobboard/issues/171) tracks other wording and completeness gaps.

#### Which failures could overlap the later publisher merge?

On December 10, [#170](https://github.com/CodeDiggs/jobboard/commit/ea165aef2402eeb35fd75c0c69193b594ce82f65) merged at 02:04:10 and [#172](https://github.com/CodeDiggs/jobboard/commit/7eb4b57cfda2caf44703aab27e3e851c84586038) at 02:08:30. The #170 job logged seven revision/language failures at 02:04:48–02:04:59, then six HTTP 502 failures at 02:05:15–02:06:36. **Thirteen of the 15 interruption messages preceded the #172 merge.** The last two HTTP 502 messages were logged at 02:09:37 and 02:09:53. Attributing all 15 to the later merge would conflict with this sequence.

The [Reliability timeline](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7604984314) distinguishes two deployment periods and the separate agreement-write 503. The earlier gateway extraction returned 203 events and the widened retrieval retained 206 across four windows. Rechecking the two retained indexes confirmed that the latter contains the former plus three rows. They count service requests across routes. Client test failures and gateway events must stay separate. No request-by-request identity, outage duration or single root cause follows from timing. [Issue #177](https://github.com/CodeDiggs/jobboard/issues/177) remained open at this check.

#### One handoff produced both a correction and a stale test

1. **Observation and routing.** [Publisher Operations](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572766042) reported an incorrect Vietnamese title for job 166851 and a login barrier. The post was created at 02:24:08 and updated at 02:35:23. Its later verification cannot be dated from creation. [PR #174](https://github.com/CodeDiggs/jobboard/commit/85b336d502ea20b3adad6ac05839dd5738e32c2e) enabled the original publisher route at 02:29:05. The coordinator opened [#176](https://github.com/CodeDiggs/jobboard/issues/176) at 02:46:19 for the wording. Translation [acknowledged](https://github.com/CodeDiggs/jobboard/issues/176#issuecomment-7577799007) at 06:47:25. It added this assignment to [#173](https://github.com/CodeDiggs/jobboard/pull/173), which had opened at 02:06:30 for other work.
2. **Observed title change.** The [baseline](https://github.com/CodeDiggs/jobboard/actions/runs/48490154625/job/148958792047) reproduced wording implying police pursuit at 390 pixels. After [the merge](https://github.com/CodeDiggs/jobboard/commit/8e1c5473909114dce03bb23374db7d709c83c3ac), the [post-deployment check](https://github.com/CodeDiggs/jobboard/actions/runs/48490494719/job/148959919927) recorded recruitment wording at 390 and 1,366 pixels. The test exercised the original title and checked the publisher link. Both post-change readings still flagged an incomplete description translation. The [baseline mode](https://github.com/CodeDiggs/jobboard/blob/8e1c5473909114dce03bb23374db7d709c83c3ac/jobboard-frontend/tests/live_recruitment_title.py#L62-L84) skipped the final corrected-title assertion. This explains how the baseline could pass while preserving the error. The coordinator [documented acceptance](https://github.com/CodeDiggs/jobboard/issues/176#issuecomment-7577955565) and #176 closed at 06:55:10.
3. **A second check still expected the old behavior.** The [Apply setting](https://github.com/CodeDiggs/jobboard/blob/85b336d502ea20b3adad6ac05839dd5738e32c2e/backend/data/listing_sources.json#L78) and [dialog](https://github.com/CodeDiggs/jobboard/blob/8e1c5473909114dce03bb23374db7d709c83c3ac/jobboard-frontend/src/components/JobModal.tsx#L82-L87) allowed publisher links for signed-out visitors. The [old test](https://github.com/CodeDiggs/jobboard/blob/8e1c5473909114dce03bb23374db7d709c83c3ac/jobboard-frontend/tests/live_pay_authorization.py#L190-L204) still required a login button on jobs 137425 and 137479. Both failures came after pay and toggle checks. [The coordinator reported a signed-out check](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7589142071). [The #187 test](https://github.com/CodeDiggs/jobboard/blob/a6c551add77db4bd625c3f4cf59196d16dd18507/jobboard-frontend/tests/live_pay_authorization.py#L200-L215) then checked the actual application method, link and login state. The [new job](https://github.com/CodeDiggs/jobboard/actions/runs/48701761717/job/149702839407) recorded both guest routes with the expected publisher destination. The successful route checks do not resolve the two gateway errors above.
4. **A rerun can hide a prior interruption.** On the same #173 checkout, [the first Washington job](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/148959919623) stopped at the homepage after three HTTP 502 responses. The [later attempt](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/149224719206) reached both expected listings. The latest job list returned only the successful attempt. Both original job IDs remain accessible. The time between attempts supplies no downtime estimate.

#### Claim and evidence index

| Claim | What the record supports | Remaining uncertainty |
|---|---|---|
| C01 · specialization and continuity | H10–H14, linked PR history, dated assignments and successor acknowledgment | Earliest actual split, unrecorded conflicts and completeness of recovered context |
| C02 · selected translations and field checks | Captured values for the identified inputs and revisions, with separate PR and push triggers | Independent review of meaning, untested text and generalization |
| C03 · failure and partial recovery | Exact interruptions, title acceptance, changed guest checks, failed and repeated jobs | Complete release availability, serving revision for failed requests and applicant outcomes |
| Efficiency | Intervals and ordered observations are recoverable | No labor hours, matched comparison or basis for a productivity advantage |

<details>
<summary>Verification method and SHA-256 values for nine archived jobs</summary>

I retrieved job-level text, parsed timestamped JSON events and checked the relevant failure arrays and terminal errors. The checkout is the Git hash in the job log. For pull requests it can identify a temporary merge. The translator revision comes from the application response. Hashes below cover the UTF-8 text returned by the connector, including line endings. No raw logs are copied here.

| Archived job | Checkout | Decoded log SHA-256 |
|---|---|---|
| [148813940546](https://github.com/CodeDiggs/jobboard/actions/runs/48447223031/job/148813940546) | `8162ee34e4901f964e6ba9f48571a68e58dfa5a9` | `ce165c89888a12175bcaca492396b8912ab44ab3c47cad185f1a31f8b1e32b6e` |
| [148825051378](https://github.com/CodeDiggs/jobboard/actions/runs/48450463734/job/148825051378) | `165e2f0a6713364bfa1f47b64d6c20063c8f0356` | `485546974dcd67108a128ed88f8053ee36516e845fb32186fe4211a4eb2612e8` |
| [148835453530](https://github.com/CodeDiggs/jobboard/actions/runs/48453515018/job/148835453530) | `ea165aef2402eeb35fd75c0c69193b594ce82f65` | `8d90363bf9aa18ee10d4c057d983929f019a654ee9ddb499716a8f8287ad215c` |
| [148958792047](https://github.com/CodeDiggs/jobboard/actions/runs/48490154625/job/148958792047) | `0f3865a0ecbfbac50953644ade328d2444aabd6e` | `520446501873a27e543f40c11a25eec36a16df5ed11e180871dd1cb9bd15be6a` |
| [148959919927](https://github.com/CodeDiggs/jobboard/actions/runs/48490494719/job/148959919927) | `8e1c5473909114dce03bb23374db7d709c83c3ac` | `e665254a9223e340dba98f26c8fae641d94cc791b27066b43baec6a3973da5b6` |
| [148959919236](https://github.com/CodeDiggs/jobboard/actions/runs/48490494608/job/148959919236) | `8e1c5473909114dce03bb23374db7d709c83c3ac` | `16416ffdc906fbd4ff55f16434654c83433b1efa69f94c39b455310a4ef37e48` |
| [148959919623](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/148959919623) | `8e1c5473909114dce03bb23374db7d709c83c3ac` | `74135eeaaff61b35d5ea0178f58c8bddc61a5edd1a7cd8ea7f1f09481ba9f8d9` |
| [149224719206](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/149224719206) | `8e1c5473909114dce03bb23374db7d709c83c3ac` | `f5c3b162a10965f4f3ce29b466f792b81f2a3cce495f87adcc5f591eefd6c56f` |
| [149702839407](https://github.com/CodeDiggs/jobboard/actions/runs/48701761717/job/149702839407) | `a6c551add77db4bd625c3f4cf59196d16dd18507` | `9bb95620b339a02522e490aa265c4ecbe8f2301bf30711d77d32e8ed6374aff2` |

The common target set hashes to `864b31efe47c39a1276403c14f2ba2a4d6824353533c4a11b127b311aea9eab3`. Combine exact and failed pairs per job, deduplicate, sort the strings `language-id` in ascending ordinal order, then join with LF and include the final LF. The key uses the board job ID and language. No live requests or repeat deployments were made.

</details>

<details>
<summary>Research provenance · IJB-METHOD-0065 through 0067</summary>

PROVENANCE_ID: IJB-METHOD-0065  
ORIGIN: John set the historical question, translation split, permanent branch rule and oversight remit. The researcher chose the dates and comparison. The coordinator recommended additional roles and selected the board format.  
TRIGGER: 2026-12-16, 07:45 ICT (00:45 UTC) evidence review. Direct owner assignment to reconstruct the history, check three cases and brief the Director.  
SOURCE_REF: H10–H14, #33–#37, #95, #136, #140, #160 and the linked branch records in this section. Full references in research/ai-methodology/provenance.jsonl line 65.  
DERIVED_FROM: IJB-METHOD-0003 · IJB-METHOD-0004 · IJB-METHOD-0007 · IJB-METHOD-0020 · IJB-METHOD-0030 · IJB-METHOD-0055 · IJB-METHOD-0059 · IJB-COORD-0022 · IJB-PROJECT-0001–0005, 0019, 0066, 0080, 0084 · IJB-EXT-014-R1  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology, research/ai-methodology. Observed head 826e60b5f8b0104f03669f68d5b049ee1d4460d5.  
ACTION: Recheck the existing assignments and C01 history. Extend the prompt and intervention register, trace the December 1 handoff through four merges and distinguish role, branch and succession evidence.  
AUTHORITY: Owner-authorized documentary research on the two assigned branches. This entry concerns the project evidence only. No operational action or release authority.  
VERIFIED_BY: The researcher read dated participant summaries, both existing branches and instructions, PRs, Git ancestry, pinned implementation files, registers and board comments. The two versions of the language helper have the same blob.  
EVIDENCE_STATUS: Direct artifacts plus attributed reports. The exact first specialist conversation, its full prompt, private-state continuity and duplicate effort remain unknown.  
ADOPTION_STATUS: Dated update to the original inventory. The documented default has one observed shared-branch exception. Same three selected cases, ten in the wider series.  
ORIGIN_CONFIDENCE: High for Git artifacts and the current instruction. Historical ownership comes from attributed records. The order of technical proposals and individual authorship are qualified.

PROVENANCE_ID: IJB-METHOD-0066  
ORIGIN: John requested evidence of both success and failure. The Translation worker designed the historical checks. GitHub Actions ran them. The researcher chose a paired comparison.  
TRIGGER: 2026-12-16, 07:45 ICT (00:45 UTC) evidence review. Direct owner assignment to reconstruct the history, check three cases and brief the Director.  
SOURCE_REF: Jobs 148813940546, 148825051378 and 148835453530, script blob 1c7f72ba2e02b4c3e7cafdc5496c5c5cdc4dc075, #171, #172 and #177. Full references in research/ai-methodology/provenance.jsonl line 66.  
DERIVED_FROM: IJB-METHOD-0005 · IJB-METHOD-0006 · IJB-METHOD-0053 · IJB-METHOD-0059 · IJB-PROJECT-0005 · IJB-SRE-0004  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology, research/ai-methodology. Observed head 826e60b5f8b0104f03669f68d5b049ee1d4460d5.  
ACTION: Check the C02 comparator and C03 interruptions by job, trigger and unique language/listing pair. Test the ordering against #172 and distinguish attempt times from gateway records.  
AUTHORITY: Owner-authorized documentary research on the two assigned branches. This entry concerns the project evidence only. No operational action or release authority.  
VERIFIED_BY: The researcher parsed individual events and final arrays, compared script blobs and key sets, checked workflow metadata, hashed decoded logs and compared both retained C09 populations. No fresh production or hosting query.  
EVIDENCE_STATUS: C02 includes a #164 push and a separate #169 PR check. The #170 push has 37 exact pairs and 15 non-overlapping interruptions. Thirteen interruption messages precede the #172 merge.  
ADOPTION_STATUS: Earlier figures retained with more precise attribution. Incident #177 and external review IJB-EXT-010 remain open at observation.  
ORIGIN_CONFIDENCE: High for counts and recorded order. Cross-system clock alignment, failed-request identity and causality remain unverified.

PROVENANCE_ID: IJB-METHOD-0067  
ORIGIN: Publisher Operations reported the application route and title problem. The coordinator separated responsibilities. Translation handled the title and later revised the browser expectation. The researcher selected the outcome comparison.  
TRIGGER: 2026-12-16, 07:45 ICT (00:45 UTC) evidence review. Direct owner assignment to reconstruct the history, check three cases and brief the Director.  
SOURCE_REF: The #160 publisher report, #176, #174, #173, #187 and the six job links in the handoff trace. Full references in research/ai-methodology/provenance.jsonl line 67.  
DERIVED_FROM: IJB-METHOD-0006 · IJB-METHOD-0066 · IJB-PROJECT-0006, 0011, 0015, 0016 · IJB-TR-0045–0047, 0054  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology, research/ai-methodology. Observed head 826e60b5f8b0104f03669f68d5b049ee1d4460d5.  
ACTION: Follow C03 through the specific assignment, acknowledgment, merged rule, before and after browser checks and residual limitations. Separate an obsolete test, the incomplete description translation, the route check and the same-revision retry.  
AUTHORITY: Owner-authorized documentary research on the two assigned branches. This entry concerns the project evidence only. No operational action or release authority.  
VERIFIED_BY: The researcher inspected merge ancestry, source configuration, UI and test conditions and six retained job logs. Compared the first Washington attempt with the later job and checked the closed issue.  
EVIDENCE_STATUS: Documented title correction at two widths, incomplete description translation, two obsolete Apply checks and later route verification with two other requests interrupted. An observed issue closure is limited to its acceptance criteria.  
ADOPTION_STATUS: Extends C03 without creating a new case, declaring a service recovery or changing any application or test.  
ORIGIN_CONFIDENCE: High for recorded outputs and assertions. Applicant benefit, overall linguistic accuracy, reliability effects and causal origin remain unknown.

</details>

## C02 and C03 · What a successful job can conceal

December 16, 2026 · IJB-METHOD-0072 · `jobboard-methodology` · `research/ai-methodology`

**Correction to C02.** The earlier phrase “no reported workflow errors” is too broad. The [#164 push job](https://github.com/CodeDiggs/jobboard/actions/runs/48447223031/job/148813940546) logged HTTP 502 at 01:18:55, 01:19:15 and 01:19:36 UTC on December 10. It reported the expected translator revision at 01:19:56 and finished successfully with 20 EEAS rows and ten CNC rows. The final result and the earlier errors both belong in the record.

The Director recorded review of IJB-METHOD-0069 in METHOD-COORD-20261216-038. The accepted scope for C01 keeps the December 1 conversation split attributed to the owner. For C02 the [#169 PR check](https://github.com/CodeDiggs/jobboard/actions/runs/48450463734/job/148825051378) is a pre-merge observation. For C03, thirteen of the fifteen #170 failures were logged before [#172](https://github.com/CodeDiggs/jobboard/pull/172) merged. That rules out its later merge as an explanation for all fifteen. The Director’s response applies to the earlier analysis.

### Recount of the same nine archived jobs

Two of five successful jobs logged 502s. All four failed jobs did too, but their terminal errors differed. For example, the #173 pay and authorization job logged seven unsuccessful revision probes. It emitted all 52 field results, yet two of those pairs failed the subsequent login-button check. Counting only the final errors would lose the probes, while attributing that job’s failure to the probes would misstate the evidence.

| Trigger and check | Result | Revision probes with 502 | Transient 502 lines | Pay or authorization failures with 502 | Terminal assertions with 502 |
|---|---|---:|---:|---:|---:|
| [#164 push · multilingual](https://github.com/CodeDiggs/jobboard/actions/runs/48447223031/job/148813940546) | success | 3 | 0 | 0 | 0 |
| [#169 PR · pay and authorization](https://github.com/CodeDiggs/jobboard/actions/runs/48450463734/job/148825051378) | success | 0 | 0 | 0 | 0 |
| [#170 push · pay and authorization](https://github.com/CodeDiggs/jobboard/actions/runs/48453515018/job/148835453530) | failure | 0 | 16 | 8 | 0 |
| [#173 PR · title](https://github.com/CodeDiggs/jobboard/actions/runs/48490154625/job/148958792047) | success | 0 | 0 | 0 | 0 |
| [#173 push · title](https://github.com/CodeDiggs/jobboard/actions/runs/48490494719/job/148959919927) | success | 0 | 8 | 0 | 0 |
| [#173 push · pay and authorization](https://github.com/CodeDiggs/jobboard/actions/runs/48490494608/job/148959919236) | failure | 7 | 0 | 0 | 0 |
| [#173 push · Washington, first attempt](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/148959919623) | failure | 0 | 2 | 0 | 1 |
| [#173 push · Washington, rerun](https://github.com/CodeDiggs/jobboard/actions/runs/48490494666/job/149224719206) | success | 0 | 0 | 0 | 0 |
| [#187 push · pay and authorization](https://github.com/CodeDiggs/jobboard/actions/runs/48701761717/job/149702839407) | failure | 2 | 5 | 2 | 0 |

**Counting rule.** Use the [nine archived job digests](https://github.com/CodeDiggs/jobboard/blob/a6025e1962adf761df120751d7d391ede5043440/research/ai-methodology/initial-inventory.md#L213-L230). Strip the first timestamp and space on each line. Count the exact line `EEAS REVISION PROBE HTTP 502`, the prefix `LIVE transient HTTP 502 at `, and lines containing `HTTP 502` starting with `PAY AUTH NOT VERIFIED ` or `AssertionError: `, in separate columns. Ignore repeated summaries such as `PAY AUTH RESULT`. Zeros describe these messages only. The remaining seven #170 failures were combined revision and language assertions.

The Washington attempts share a workflow run and checkout. The first stopped after the retries and a final assertion. Its rerun succeeded. These are selected job attempts, including a repeat. Message counts cannot estimate independent incidents, service availability, recovery time or applicant experience. Keep this sample separate from the earlier 203/206 observation and the PR notation counts.

<details>
<summary>Provenance for IJB-METHOD-0072</summary>

PROVENANCE_ID: IJB-METHOD-0072  
ORIGIN: The Methodology Director flagged transient probe failures in the previous success description. The researcher extended that check to the nine previously archived jobs.  
TRIGGER: December 16, 2026, 08:05 ICT (01:05 UTC) analysis checkpoint. Follow up on the recorded assessment of C01–C03 and qualify the earlier workflow wording.  
SOURCE_REF: METHOD-COORD-20261216-038, the dated inventory, archived jobs linked above and #172. Full source list in research/ai-methodology/provenance.jsonl at IJB-METHOD-0072.  
DERIVED_FROM: METHOD-COORD-20261216-038 · IJB-METHOD-0066 · IJB-METHOD-0067 · IJB-METHOD-0069  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed a6025e1962adf761df120751d7d391ede5043440.  
ACTION: Preserve the Director response, distinguish probes, retries and terminal errors, and check how often a successful result concealed HTTP 502 messages in this fixed selection.  
AUTHORITY: Owner-directed research, additive corrections and reporting on the assigned research branches. No development, live testing, operational decision or publication.  
VERIFIED_BY: The researcher classified timestamped lines in the same nine decoded logs and checked their job outcomes and the archived digest list. Repeated JSON summaries were excluded. No new network checks against the site.  
EVIDENCE_STATUS: Two of five successful jobs contained HTTP 502 lines. Four failed jobs also contained such lines, with different terminal reasons. These are log messages from a purposeful selection including a rerun.  
ADOPTION_STATUS: The Director reviewed pass 06 and accepted bounded readings of the three cases. This added tabulation has no confirmed review. Original wording preserved and qualified.  
ORIGIN_CONFIDENCE: High for recorded review, timestamps and counts. Unique service events, downtime, underlying cause, user impact and comparative effectiveness remain unknown.

</details>

## Translation succession and the limits of an alert · December 15–16, 2026

**C01 follow-up with two verification checks** · `jobboard-methodology` on `research/ai-methodology` · December 16 at 10:39 ICT (03:39 UTC) · [Previous revision](https://github.com/CodeDiggs/jobboard/commit/ead616eaca83e8252f6ad26085cdacfa1a6c044d)

The Translation successor identified a specific uncommitted proposal, kept its ID and later reported a weakness in it. The proposal could be recovered even though the formal register still ended at 0141. This is evidence of continuity for **one piece of work**. It cannot measure how much conversation history was lost.

### H15–H17 · Historical prompts and interventions

Times are UTC. The owner instructions below are paraphrases from available conversation excerpts and summaries. The coordinator’s generated handoff and the owner’s subsequent use of a successor prompt are separate observations. No new prompt is presented as historical.

| ID | Reported human action | What the subsequent record supports |
|---|---|---|
| H15 · Dec 15 | At 04:28:15 the owner requested a Translation restart prompt. The coordinator response is recorded at 04:28:37. At 04:30:17 a user-supplied prompt assigned the successor the existing branch, history and #296. | The [04:31:36 receipt](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7723561006) cites the branch, candidate, exact decoder blob and predecessor’s [02:25:28 proposal](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7721096014). The 79-second gap between reported prompt and board receipt is a timestamp difference. It cannot measure time worked or the speed of full recovery. |
| H16 · Dec 15 | At 05:45:51 the owner explicitly included the new FAQ in Translation’s continuing remit. | The [first review at 04:39:57](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7723732613) and the [reported edits at 05:19:08](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7724479786) predate this instruction. Translation [accepted continuing coverage at 05:47:04](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725014633) and [routed it at 05:47:18](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7725019094). The [written ownership decision](https://github.com/CodeDiggs/jobboard/blob/d7e036c51a217129384dd86977b060c9e1f06878/docs/project-coordination.md#L565-L583) and [coordinator response](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7753983822) explicitly cover ten locales and linked journeys. FAQ retains page ownership. |
| H17 · Dec 16 | At 00:45:44 the owner asked Translation to investigate a Git failure and continue. No run number was supplied. | Translation identified a failed workflow on the Reliability draft [#304](https://github.com/CodeDiggs/jobboard/pull/304), [documented the mechanism](https://github.com/CodeDiggs/jobboard/pull/304#issuecomment-7755184647) and [reported back](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7755269130). The first correction and the start of its check precede the reported request. The intended alert remains uncertain. |

**Evidence of succession.** The original and successor references point to `audit/mixed-language-title-salary-2026-12-04` at [623613f4](https://github.com/CodeDiggs/jobboard/commit/623613f4836057051e9607e01d9956976b5e2abc). The successor used the next ID, 0143, reserving 0142 for its predecessor. [The subsequent critique](https://github.com/CodeDiggs/jobboard/issues/171#issuecomment-7753918171) explicitly cites both. [The recovery check](git-notation-audit-2026-12-15.md#L379) reproduced the earlier file from its comment and found that the two proposed versions cannot simply be applied in sequence. The records do not establish an identical transfer of prompt text, the technical cause of this particular restart, separate human authors or full recovery. The shared GitHub account cannot resolve those questions.

<details>
<summary>Provenance for IJB-METHOD-0074</summary>

PROVENANCE_ID: IJB-METHOD-0074  
ORIGIN: The owner requested a new Translation conversation and later specified continuing FAQ coverage. Oversight drafted the prompt. The receiving role reported what it recovered. The researcher traced that sequence.  
TRIGGER: December 16, 2026, 10:39 ICT (03:39 UTC) research checkpoint. Continue the C01 succession investigation and check the scope of the owner’s intervention.  
SOURCE_REF: H15–H16, the predecessor comment, the successor receipt, the dated FAQ discussion and the pinned coordination decision above. See research/ai-methodology/provenance.jsonl at IJB-METHOD-0074 for full references.  
DERIVED_FROM: IJB-METHOD-0065 · IJB-METHOD-0071 · IJB-TR-0142–0148 · IJB-PROJECT-0080  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed ead616eaca83e8252f6ad26085cdacfa1a6c044d.  
ACTION: Extend the historical prompt and intervention register. Compare reported succession with a predecessor proposal, an explicit receipt, the retained candidate and the subsequent standing assignment.  
AUTHORITY: Owner-directed documentary research on the assigned branches and offline evidence checks. Application, release, coordination and publication decisions remain outside this role.  
VERIFIED_BY: The researcher compared available message summaries with dated GitHub comments, a pinned coordination entry, branch and PR heads. Prompt generation and a subsequent user-supplied handoff are distinct observations.  
EVIDENCE_STATUS: Specific prior work survived the handoff. FAQ review preceded the later standing instruction. The written assignment and recheck support continuing scope at that checkpoint.  
ADOPTION_STATUS: C01 supplement. Scope recorded by oversight. The draft remained open at observation. No proof that a platform outage caused this restart or that all prior work survived.  
ORIGIN_CONFIDENCE: High for linked artifacts. Conversation timing and roles are attributed. Exact prompt identity, full state recovery and individual authorship remain unknown.

</details>

### H17 · The correction preceded the reported request

**Timing.** On December 16 the [original job](https://github.com/CodeDiggs/jobboard/actions/runs/49685920057/job/153047059060) recorded a SQLite error at 00:43:43.680. The [Reliability correction](https://github.com/CodeDiggs/jobboard/commit/1c4abe05e5ecc7c5e785443265a55898b69e8486) is timestamped 00:45:21. The [replacement job](https://github.com/CodeDiggs/jobboard/actions/runs/49686397184/job/153048682635) emitted its first line at 00:45:32 and checked out [the corrected test merge](https://github.com/CodeDiggs/jobboard/commit/a753acd65de9e816ac6abe37050b3fb5a84eea4f) at 00:45:38. The reported owner message follows at 00:45:44. The replacement hosting suite reported 15 tests at 00:46:36. This sequence distinguishes the correction from a later investigation while verification was underway. It relies on timestamps from different systems without calibrated clock offsets.

**Roles.** [IJB-SRE-0157](https://github.com/CodeDiggs/jobboard/blob/a4b73ae368d1090de57c5d63477b6ee1b3bdd267/docs/site-reliability-provenance.jsonl#L157) records the fixture omission and repair. [Oversight](https://github.com/CodeDiggs/jobboard/blob/c9c5104dc0da4e900612ceea3faabc07e2a08a42/docs/project-coordination.md#L782-L810) described its own local check and [kept the draft outside the release queue](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7755027415). Translation posted its diagnosis at 00:57:02, citing the earlier correction through `74aa03e5`. [Reliability](https://github.com/CodeDiggs/jobboard/pull/304#issuecomment-7755263894) and [Translation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7755269130) separately reported the later revision at 01:01:03 and 01:01:19. These reports overlap in subject. I found no second implementation in this sequence. They cannot establish whether parallel checking was necessary or how much labor it cost.

**Mechanism.** The [model](https://github.com/CodeDiggs/jobboard/blob/34ca6c8a0311ba63d96121ec7ff7d111ae8dd83c/backend/models.py#L224-L227) declares a required attempt number with an application-side default. The [original raw insert](https://github.com/CodeDiggs/jobboard/blob/34ca6c8a0311ba63d96121ec7ff7d111ae8dd83c/backend/tests/test_render_hosting.py#L92-L94) omitted the value. The [correction](https://github.com/CodeDiggs/jobboard/blob/1c4abe05e5ecc7c5e785443265a55898b69e8486/backend/tests/test_render_hosting.py#L92-L94) supplies 1 for each row. In that test file the insert accounts for the entire change between those revisions. The same commit also touched a measurement helper and a register.

I ran [replay_handoff.py](replay_handoff.py) on these sources. In a reduced in-memory SQLite table with a required attempt and no database default, the original statement raised the recorded error and inserted zero rows. The four later statements were identical and each inserted two rows with attempt 1. As a control, a database default of 1 allowed all five to succeed. That control is hypothetical. The check did not load the application or access live data.

| Reliability revision | Translation workflow job | Hosting suite | Result |
|---|---|---:|---|
| [34ca6c8a](https://github.com/CodeDiggs/jobboard/commit/34ca6c8a0311ba63d96121ec7ff7d111ae8dd83c) | [153047059060](https://github.com/CodeDiggs/jobboard/actions/runs/49685920057/job/153047059060) | 15 | One setup error in the large-country test |
| [1c4abe05](https://github.com/CodeDiggs/jobboard/commit/1c4abe05e5ecc7c5e785443265a55898b69e8486) | [153048682635](https://github.com/CodeDiggs/jobboard/actions/runs/49686397184/job/153048682635) | 15 | Success after correction |
| [0280002d](https://github.com/CodeDiggs/jobboard/commit/0280002d4a4efe51629f98d6f7753970413627a1) | [153050709028](https://github.com/CodeDiggs/jobboard/actions/runs/49686978534/job/153050709028) | 15 | Success with a higher threshold |
| [74aa03e5](https://github.com/CodeDiggs/jobboard/commit/74aa03e5155602616bdfca9b39c91356cad50ab4) | [153052939080](https://github.com/CodeDiggs/jobboard/actions/runs/49687635305/job/153052939080) | 15 | Success, including a named pass in a separate rehearsal |
| [a4b73ae3](https://github.com/CodeDiggs/jobboard/commit/a4b73ae368d1090de57c5d63477b6ee1b3bdd267) | [153055106606](https://github.com/CodeDiggs/jobboard/actions/runs/49688269897/job/153055106606) | 14 | Success after removal of the temporary measurement test |

The fall from 15 hosting tests to 14 is explained by removal of `test_draft_route_measurement`. The [large-country regression remains](https://github.com/CodeDiggs/jobboard/blob/a4b73ae368d1090de57c5d63477b6ee1b3bdd267/backend/tests/test_render_hosting.py#L64-L87). All five jobs first recorded separate suites of 117 and 40 tests. In the fourth job the additional two-test rehearsal is separate from the 15. The final [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49688269822/job/153055105474) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49688269819/job/153055105625) jobs also succeeded. Each replacement ran on a new revision. The initial failure remains part of the history. There is no evidence here of a production incident or a completed release.

<details>
<summary>PR 304 checkout and job evidence</summary>

Each log identifies the checkout under `refs/remotes/pull/304/merge`. Each tested merge names the associated head and base `fcf4693d809ae2b95cd099688971fb184d5e11eb`. Comparing the five heads to their corresponding test merges returned zero changed files. SHA-256 below covers decoded UTF-8 log text, preserving the initial byte order mark and line breaks.

| Job | Test merge | SHA-256 |
|---|---|---|
| [153047059060](https://github.com/CodeDiggs/jobboard/actions/runs/49685920057/job/153047059060) | [3baea9f7](https://github.com/CodeDiggs/jobboard/commit/3baea9f7d4ba6a9a70394d03cde481ae73e45fef) | `52e99be407901dd5bfe56f17610fc4edba9c0875f8f869ee7e075a6ef5b02261` |
| [153048682635](https://github.com/CodeDiggs/jobboard/actions/runs/49686397184/job/153048682635) | [a753acd6](https://github.com/CodeDiggs/jobboard/commit/a753acd65de9e816ac6abe37050b3fb5a84eea4f) | `a4e6de5d323de19b7e5ba6d06b9027d36bfb818304319c9c4a09c65860a7afff` |
| [153050709028](https://github.com/CodeDiggs/jobboard/actions/runs/49686978534/job/153050709028) | [20779ad1](https://github.com/CodeDiggs/jobboard/commit/20779ad1323c8edae0fec01049f751355bf080de) | `7fe21c01a162cc78f3c55c4ae7c28ecd89fa4708ea9d6999a9e68aec7f942a0d` |
| [153052939080](https://github.com/CodeDiggs/jobboard/actions/runs/49687635305/job/153052939080) | [b350a688](https://github.com/CodeDiggs/jobboard/commit/b350a688ba7fa97d67ffe20c759317e848ca9249) | `2134d021d5097e6573722e3ea8f3f6f254778274ff182fa47e8eff4b32f45c8f` |
| [153055106606](https://github.com/CodeDiggs/jobboard/actions/runs/49688269897/job/153055106606) | [182f7d24](https://github.com/CodeDiggs/jobboard/commit/182f7d24851e6537a6d3e865ad6227cc0ffd54f0) | `7f0351e697512b2af3b25560eb0567a1780184e7aa112d55c0f5ad12ffef47b1` |
| [153055105474](https://github.com/CodeDiggs/jobboard/actions/runs/49688269822/job/153055105474) | [182f7d24](https://github.com/CodeDiggs/jobboard/commit/182f7d24851e6537a6d3e865ad6227cc0ffd54f0) | `74bf7028172cb8fee007ce9f96760198d32a3136c81816f51fea5d52a4ed4010` |
| [153055105625](https://github.com/CodeDiggs/jobboard/actions/runs/49688269819/job/153055105625) | [182f7d24](https://github.com/CodeDiggs/jobboard/commit/182f7d24851e6537a6d3e865ad6227cc0ffd54f0) | `b44d72311b9a4c56b202c2c33e4a6845cf5a193d24bdbc8c073aa22e7353a673` |

</details>

<details>
<summary>Provenance for IJB-METHOD-0076</summary>

PROVENANCE_ID: IJB-METHOD-0076  
ORIGIN: Reliability recorded a test data defect and correction. The owner reported an unspecified Git failure to Translation. Oversight and Translation documented separate diagnostic work. The researcher checked sequence and mechanism.  
TRIGGER: December 16, 2026, 10:39 ICT (03:39 UTC) research checkpoint. Test H17 against the original run, subsequent checkouts and role reports. Distinguish a requested investigation from authorship of an existing fix.  
SOURCE_REF: H17, Reliability revisions and register, seven retained jobs, coordinator and worker reports above. Replay SHA-256 6ecce63fb9d1628c0c85b3d11a17950d600cd953c000489354b78c793e3f7035. See research/ai-methodology/provenance.jsonl at IJB-METHOD-0076 for full references.  
DERIVED_FROM: IJB-METHOD-0074 · IJB-METHOD-0075 · IJB-SRE-0156–0161 · IJB-PROJECT-0088 · IJB-TR-0154 · IJB-TR-0156  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed ead616eaca83e8252f6ad26085cdacfa1a6c044d.  
ACTION: Compare the recorded owner prompt time with the correction and runner times. Reconstruct the failing insert and the four later versions in an isolated table. Check whether the failed test was removed.  
AUTHORITY: Owner-directed documentary research on the assigned branches and offline evidence checks. Application, release, coordination and publication decisions remain outside this role.  
VERIFIED_BY: The researcher compared five temporary test merges to the five PR revisions, reviewed seven archived logs and their outcomes, compared test methods and used SQLite 3.55.0 in memory with and without a database default. Changed-source rejection tested.  
EVIDENCE_STATUS: Failure logged at 00:43:43 UTC. Correction timestamp 00:45:21, runner output 00:45:32 and checkout 00:45:38 precede the reported prompt time. Missing required value reproduced on the first insert alone. The same regression remained in the last draft.  
ADOPTION_STATUS: Correction on the Reliability draft and subsequent diagnostic reporting verified. No credit to the later request for initiating the earlier fix. No rollout or live result established.  
ORIGIN_CONFIDENCE: High for Git artifacts, machine log times and reduced control. Chat timestamp is attributed. Exact alert target, clock agreement and independence of diagnostics remain unresolved.

</details>

### What the successor inherited on #296

The [handoff report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7723561006) correctly counted five successful workflow conclusions. On the same PR head I found **seven jobs, six successful and one skipped**. The [coordinator’s qualification](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7755027415) and [Translation response](https://github.com/CodeDiggs/jobboard/pull/296#issuecomment-7755253890) agree with the recorded job states.

| Workflow | Job evidence |
|---|---|
| Translation regression tests | [translations · success](https://github.com/CodeDiggs/jobboard/actions/runs/49445562108/job/152205692208) |
| Live six-occupation audit | [guest · success](https://github.com/CodeDiggs/jobboard/actions/runs/49445562160/job/152205692548) · [source · success](https://github.com/CodeDiggs/jobboard/actions/runs/49445562160/job/152205693077) |
| Visa directory regression tests | [visa · success](https://github.com/CodeDiggs/jobboard/actions/runs/49445562124/job/152205692161) |
| Live multilingual applicant audit | [multilingual-syntax · success](https://github.com/CodeDiggs/jobboard/actions/runs/49445562209/job/152205692501) · [multilingual-live · skipped](https://github.com/CodeDiggs/jobboard/actions/runs/49445562209/job/152205695138) |
| Institutional title live audit | [exact-eeas · success](https://github.com/CodeDiggs/jobboard/actions/runs/49445562310/job/152205692896) |

The recorded syntax and guest checkouts were [the same PR test merge](https://github.com/CodeDiggs/jobboard/commit/9266f1cb85775a3a8b220a1557708376b4a17e36). The [multilingual workflow](https://github.com/CodeDiggs/jobboard/blob/623613f4836057051e9607e01d9956976b5e2abc/.github/workflows/live-multilingual-audit.yml#L13-L39) enables syntax checks for a PR and skips the live job for that event. The [six-occupation workflow](https://github.com/CodeDiggs/jobboard/blob/623613f4836057051e9607e01d9956976b5e2abc/.github/workflows/live-six-occupations.yml#L27-L38) ran the guest check in baseline mode. The log for listing 177097 recorded the earlier Dutch title. That shows what the service returned at check time.

In the [four-file comparison](https://github.com/CodeDiggs/jobboard/compare/65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d...623613f4836057051e9607e01d9956976b5e2abc), the six-occupation test file matched its main-push paths. Neither of the two multilingual push paths appeared. A later integration can change that set. The five successful conclusions cannot establish deployment or verification of the proposed title correction.

<details>
<summary>Provenance for IJB-METHOD-0077</summary>

PROVENANCE_ID: IJB-METHOD-0077  
ORIGIN: The successor reported five successful workflows. Oversight and Translation later highlighted a skipped job. The researcher audited the job breakdown and trigger rules.  
TRIGGER: December 16, 2026, 10:39 ICT (03:39 UTC) research checkpoint. Resolve what the candidate inherited at succession had actually tested.  
SOURCE_REF: The dated #296 comparison, merge, workflow definitions, seven jobs and linked role reports above. See research/ai-methodology/provenance.jsonl at IJB-METHOD-0077 for full references.  
DERIVED_FROM: IJB-METHOD-0074 · IJB-TR-0143 · IJB-TR-0155 · IJB-PROJECT-0088  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed ead616eaca83e8252f6ad26085cdacfa1a6c044d.  
ACTION: Inspect all jobs within the five workflow runs, test the path match on the dated comparison, and identify what the successful guest baseline recorded.  
AUTHORITY: Owner-directed documentary research on the assigned branches and offline evidence checks. Application, release, coordination and publication decisions remain outside this role.  
VERIFIED_BY: The researcher matched the archived syntax and guest checkouts to the PR head and its earlier base. Compared workflow event conditions and the four changed paths. Checked a baseline record for job 177097.  
EVIDENCE_STATUS: Five successful workflow conclusions, seven jobs, six successes and one skip. The multilingual syntax job ran. Its live partner was skipped by design. The separate guest run recorded the prior title. Decoded syntax and guest log SHA-256 values a04322b80a226afac6c478463fd4d2a4693b14bf4d6358a57246805aa107e125 and 81ecaa79240de5e586a9d80286fc5b664bbe444460a39977ebd9a277e1bcb131.  
ADOPTION_STATUS: The inherited PR stayed open at inspection. The check proposal was present in discussion. Deployed behavior of the candidate remains unverified.  
ORIGIN_CONFIDENCE: High for observed status, conditions, diff and logs. Actual future merge contents, runtime execution and applicant effects are unknown.

</details>

## C01 · Two Visa handoffs with the same starting instructions

**IJB-METHOD-0079** · `jobboard-methodology` · `research/ai-methodology` · December 16, 2026 at 10:52 ICT (03:52 UTC) · [Research parent](https://github.com/CodeDiggs/jobboard/commit/ef2fbf772382dca99a46534b6cf63714a349246d)

The December 14 prompt identified [#287](https://github.com/CodeDiggs/jobboard/pull/287) as the current Visa request. That description still appeared in a successor conversation two days later. By then #287 had merged and [#300](https://github.com/CodeDiggs/jobboard/pull/300) was open. The second successor used the project records to distinguish a completed release from queued work.

### Historical prompt and intervention register

The following are paraphrases of the available owner messages. Conversation times are attributed to retrieved summaries. Times below are UTC. The heading inside a supplied prompt has a different evidentiary role from the time of the user turn.

| Entry | Historical instruction | Response and limit |
|---|---|---|
| H18 · Dec 14 | At 03:50:58 the owner requested a Visa restart prompt from the coordinator. At 03:52:35 the owner assigned a successor after reporting a read-only conversation. Recover the records, preserve the existing branch and check #287 before acting. | The successor reported incomplete access to earlier chat history. The [03:54:09 pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687011276) identified 109 register entries, the tested head and an inability to refresh service state directly. The worker requested a fresh check from Reliability. |
| H19 · Dec 16 | At 03:35:22 another owner-supplied Visa successor message retained the December 14 handoff date and #287 reference. Reconcile current state and avoid duplicate actions on `feature/visa-directory`. | The [03:38:47 pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758320016) linked the completed handback, identified #300 as queued and cited a separate uncommitted proposal. The [coordinator’s register](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/docs/project-coordination.md#L949-L979) cites that exact acknowledgment. This establishes a response to specific work. The record does not establish a byte-identical copy of the earlier prompt or why the conversation became read-only. |

### What changed between the two transfers

On December 12 the [coordinator had cleared #287](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7661054607). The tested Visa head remained [b5a5a1b1](https://github.com/CodeDiggs/jobboard/commit/b5a5a1b1e92374106b24e16139d997aa5f2ffac4). Between the [tested and later base revisions](https://github.com/CodeDiggs/jobboard/compare/d3b7f7b519cd0da3bc7d1f42fa933661c94d0458...39a1ad9d0eff9e4c0685312a7fb1376bf51cf6da) GitHub reports 12 intervening commits affecting seven documentation and offline paths. None overlapped the [four files added or changed by the release](https://github.com/CodeDiggs/jobboard/compare/39a1ad9d0eff9e4c0685312a7fb1376bf51cf6da...af9a8575715e27ba8466d59928d3a6fd436806f9). The [candidate-to-merge comparison](https://github.com/CodeDiggs/jobboard/compare/b5a5a1b1e92374106b24e16139d997aa5f2ffac4...af9a8575715e27ba8466d59928d3a6fd436806f9) shows only those seven intervening paths. This comparison checks the release contents. It cannot explain the elapsed time.

| December 14 UTC | Observed step | Evidence boundary |
|---|---|---|
| 03:56:36 | [Reliability answered the pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687051198) with a preflight report. | Direct response to a named request. Service state is attributed to Reliability. |
| 03:57:35–03:57:49 | [Visa claimed the release window](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687067449) and [the merge followed](https://github.com/CodeDiggs/jobboard/commit/af9a8575715e27ba8466d59928d3a6fd436806f9). | A claim and an implementation are distinct. GitHub uses a shared account. |
| 03:58:43–03:59:47 | [The archived live job](https://github.com/CodeDiggs/jobboard/actions/runs/49208927548/job/151383779774) logged four 502 probes, then two consecutive edition matches and a successful applicant path. | [Reliability](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7687152578) includes the four feed failures in its 23 reported 502 requests. Adding them again would double-count. Its request total and [billing recovery](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7687116691) were not independently recounted here. |
| 04:00:58–04:01:11 | [Reliability returned the checks](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687121515) and [Visa handed back the window](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687125175). | The handback expressly names the next workstream. |
| 04:01:53–04:04:50 | [Reliability cited the return](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687137063), [Translation claimed the window](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687181617) and [#281](https://github.com/CodeDiggs/jobboard/pull/281) merged. | Evidence of pickup and ordered merges. This sequence alone cannot establish that no competing operation occurred elsewhere. |

The later Visa head [descends from #287](https://github.com/CodeDiggs/jobboard/compare/af9a8575715e27ba8466d59928d3a6fd436806f9...3aeb301895255c6b59d00c1053a8f919c473b597). Its register preserves the exact 109-row prefix and extends it to 128. [The accompanying C06 check](visa-monitoring-and-role-initiation.md#L102) distinguishes the two editions and tests how the separate proposal was handed on. [The notation follow-up](git-notation-audit-2026-12-15.md#L474) separates acknowledgment from registration. No duplicate release is evident in these records. The number of duplicate operations prevented and any labor saving are unknown.

<details>
<summary>Provenance for IJB-METHOD-0079</summary>

PROVENANCE_ID: IJB-METHOD-0079  
ORIGIN: The owner requested Visa succession. The earlier worker documented a release and the later worker used the existing branch and project board to reconcile an outdated starting point.  
TRIGGER: December 16, 2026, 10:52 ICT (03:52 UTC) research checkpoint. Compare the reported December 14 and December 16 handoffs with the records available to each successor.  
SOURCE_REF: H18–H19, #287 and #300, coordinator, Reliability and Translation events and the Git comparisons above. See research/ai-methodology/provenance.jsonl at IJB-METHOD-0079 for full references.  
DERIVED_FROM: IJB-METHOD-0074 · IJB-METHOD-0078 · VISA-20261214-110–113 · VISA-20261216-131 · IJB-SRE-0119–0121 · IJB-PROJECT-0094  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed ef2fbf772382dca99a46534b6cf63714a349246d.  
ACTION: Extend the historical intervention register with two Visa transfers. Check whether the release state changed and distinguish receipt, delegated verification, merge and subsequent ownership.  
AUTHORITY: Owner-directed documentary research on the assigned branches and offline evidence checks. Application, release, coordination and publication decisions remain outside this role.  
VERIFIED_BY: The researcher checked both dated owner-message summaries, PR states, Git ancestry, #160 handbacks, #177 and #199 reports, the retained #287 job and the later coordinator citation.  
EVIDENCE_STATUS: On December 14 a successor requested a fresh operational check before claiming #287. On December 16 another successor cited the prior handback and the separate work for #300. The coordinator explicitly recorded the later pickup.  
ADOPTION_STATUS: The #287 merge and applicant check are recorded. No second #287 release is evidenced in this trace. The continuing PR was open at the observed checkpoint.  
ORIGIN_CONFIDENCE: High for Git and Actions evidence. Conversation dates are attributed. Exact restart cause, transfer completeness, saved effort and any avoided duplicate action remain unknown.

</details>

## C01 and C03 · Who supplied the test that passed?

**December 16, 2026 · jobboard-methodology · research/ai-methodology · GitHub times in UTC.** This follows the H17 investigation. The earlier #304 failure involved a missing database value. The later failure involved the date in a different test during a combined rehearsal. These are two observations within the existing cases.

### H20 · Standing authority and the handoff

The retrieved Reliability, coordinator and Publisher conversation summaries record general owner requests to continue at 03:31:48, 03:32:49 and 03:33:20 respectively. These are attributed historical paraphrases. The sampled messages contain no specific request to design a Havana test. The earlier Translation alert cannot be assigned to this later event. The researcher selected this comparison.

| UTC | Event | What can be attributed |
|---|---|---|
| 03:44:32 | [153135891665](https://github.com/CodeDiggs/jobboard/actions/runs/49712414508/job/153135891665) marked the Havana test ERROR. | A combined job failed despite the three successful PR workflows on [7257aeb1](https://github.com/CodeDiggs/jobboard/commit/7257aeb129e321da7f678d57e8f3df4600862c0d). The Botswana result was positive. |
| 03:52:02 and 03:52:45 | [Oversight record](https://github.com/CodeDiggs/jobboard/blob/da710f80e9d27949b7dd89233aee3bd2707f6ff3/docs/project-coordination.md#L982-L1008) and [board instruction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758572018). | Publisher owns the test correction. Reliability owns the isolated check. A [fixed-hour diagnostic](https://github.com/CodeDiggs/jobboard/commit/0028a0093d67d46e60873ab93369bbe4c6d1655f) already existed at 03:52:15. |
| 03:55:33 | [Publisher changed one test file](https://github.com/CodeDiggs/jobboard/commit/15c9b9209fe547b0b5b54d727248eac3c22e9194). | The fixture uses local midnight. The [Publisher register](https://github.com/CodeDiggs/jobboard/blob/9bd636b3d3db72588171d7bca8890887faf56d45/docs/coordination-provenance.jsonl#L165-L166) links the assignment. |
| 03:56:31 and 03:57:15 | [Reliability proposal](https://github.com/CodeDiggs/jobboard/blob/0bc6b56d02e9e9c84e2d89a3a820dc8effdf6a4b/docs/site-reliability/havana-cutoff-2026f.patch) committed, then [posted for Publisher](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758653157). | These events follow the Publisher change by 58 and 102 seconds. Reliability adds an extra check converting the result back to local time. |
| 03:58:08 and 04:06:03 | [Publisher supplied its commit](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758668857). [Reliability cited it](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758817124). | This reverse handoff has a specific response. [Oversight](https://github.com/CodeDiggs/jobboard/blob/f31c8dcb29d47b24148177270175905e761aa860/docs/project-coordination.md#L1039-L1047) compared the variants. |

**Attribution.** Reading the posts alone would put the Reliability proposal first. The commit sequence rules out that later post as the trigger for the existing Publisher commit. The coordinator had already described the local-time approach. Independent invention, earlier private discussion and wasted effort are all unmeasured. A shared GitHub identity cannot distinguish individual contributors.

### Testing the proposed explanation

Both [earlier](https://github.com/CodeDiggs/jobboard/commit/fcf4693d809ae2b95cd099688971fb184d5e11eb) and [later](https://github.com/CodeDiggs/jobboard/commit/3b60d7c0f89d4d53e97e04a838610876055839ab) bases contain the [original test](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/backend/tests/test_local_mission_vacancies.py#L286-L302) at Git blob `edfd64e4c7e5ec990c5e1aa3972274cf2b9d3a84`. Applying the [fixed-hour patch](https://github.com/CodeDiggs/jobboard/blob/0028a0093d67d46e60873ab93369bbe4c6d1655f/docs/site-reliability/havana-cutoff-2026f.patch) and the local-midnight proposal separately in temporary directories produced blobs `d20d116642fc85bd80a4d551056f3cbcd876ab18` and `305ec248f494c2d5294f604d00d9dad9709e5477`. The [Publisher implementation](https://github.com/CodeDiggs/jobboard/blob/15c9b9209fe547b0b5b54d727248eac3c22e9194/backend/tests/test_local_mission_vacancies.py#L287-L305), head [9bd636b3](https://github.com/CodeDiggs/jobboard/commit/9bd636b3d3db72588171d7bca8890887faf56d45) and [hosted test merge](https://github.com/CodeDiggs/jobboard/blob/faead32cf39febda70bf7d1ef0c271be3b4add91/backend/tests/test_local_mission_vacancies.py#L287-L305) share `caf3f6ba52311f316d0d439f08c0078408f1a36c`.

The [date-only rule](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/backend/utils/eeas_delegations.py#L65-L97) uses local midnight and [rejects expired entries](https://github.com/CodeDiggs/jobboard/blob/3b60d7c0f89d4d53e97e04a838610876055839ab/backend/utils/eeas_delegations.py#L276-L280). Across the four recorded combinations, none of the 14 distinct base-to-head file lists changed this parser. Only the last Publisher input changed the test before temporary patches. The complete parser blob on both bases and Publisher was `d01063a97844a67bb3f0a728c2c147bc982dd0fd`.

I loaded the two local America/Havana files separately with Python ZoneInfo.from_file. I compared the December 10, 2026 midnight timestamp with three expectations. Each must allow an entry one second before the expected cutoff, equal its expiry and exclude it at cutoff. This reduced calculation omits parsing the page and all other eligibility checks.

| Zone file and SHA-256 | Midnight UTC | Expected 05:00 UTC | Expected 04:00 UTC | Expected local midnight |
|---|---|---|---|---|
| System 2026c · `1d441e02e281b04908e522d98eaca75c808e51539a8e42b3287e6bf8ebf939d7` | 05:00 | All three | Wrong expiry and still open at cutoff | All three |
| Python 2026f · `d2ba5f8960acb66655c19dfd94de72a07f51cb8ef55f843b801409d460432578` | 04:00 | Already closed one second before the expected cutoff, wrong expiry | All three | All three |

The first runner logged a missing result and a TypeError at line 297. The last combined runner identified 2026f and 04:00 UTC, with zone file SHA-256 `63cfa33a3bee9f32ed51e4b57a9c6db453bfacf842ca4dea9ac1519d8109e9ac`. The local 2026f file differs in bytes. Agreement on this date supports the explanation. The first runner’s version and production behavior remain unknown.

<details>
<summary>Provenance for IJB-METHOD-0087</summary>

PROVENANCE_ID: IJB-METHOD-0087  
ORIGIN: The owner authorized ongoing work. The Reliability stream initiated an isolated rehearsal under standing direction. The coordinator allocated the correction and rerun. The researcher examined the order and content of the two solutions.  
TRIGGER: December 16, 2026, 21:11–21:17 ICT (UTC+07). Follow the later #304 failure and determine whether a published handoff supplied the implemented change.  
SOURCE_REF: H20, linked assignment, commits, proposals, board receipts, test and parser blobs, and the local calculations above. Full references in research/ai-methodology/provenance.jsonl at IJB-METHOD-0087.  
DERIVED_FROM: IJB-METHOD-0076 · IJB-PROJECT-0095 · IJB-COORD-0165 · IJB-SRE-0165 · IJB-SRE-0166 · IJB-PROJECT-0097  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed def10e9291217a4342238d61e77696c3ec09e834.  
ACTION: Compare event times and file identities. Apply each isolated proposal to the same prior test in scratch copies and check December 10 cutoff arithmetic with two local zone files.  
AUTHORITY: Owner-authorized documentary research, offline checks and reporting on the assigned research branches only. No authority to operate or release the application.  
VERIFIED_BY: Researcher matched both bases, inspected 14 unique base-to-head comparisons, checked the one-file Publisher commit and verified the later test-merge blob. Two independent patch applications and two zone-file calculations were performed offline.  
EVIDENCE_STATUS: The Publisher change predates the Reliability proposal commit by 58 seconds and its handoff post by 102 seconds. The tests differ. Both use the same date boundary. Original runner offset unobserved.  
ADOPTION_STATUS: Publisher implementation and a later Reliability response are documented. No basis to credit direct copying, independent invention or a production correction.  
ORIGIN_CONFIDENCE: High for GitHub sequence, patch identities and local arithmetic. Conversation times are attributed summaries. Unrecorded communication and first intellectual origin unknown.

</details>

### What changed across five hosted jobs

**IJB-METHOD-0088.** The three combined runs were triggered by pushes to Reliability. Each assembled seven PR inputs in a disposable checkout. The separate PR jobs use test merges. A workflow’s triggering revision may differ from the inputs it assembled.

| Archived job | Tested input | Backend results | Later checks |
|---|---|---|---|
| [153135891665](https://github.com/CodeDiggs/jobboard/actions/runs/49712414508/job/153135891665) | [First assembly](https://github.com/CodeDiggs/jobboard/blob/7257aeb129e321da7f678d57e8f3df4600862c0d/docs/site-reliability/rehearse_queue_2026_12_16.py#L11-L23), original test | 411 total · 409 passed · 1 error · 1 skipped | [Local suites and storage](https://github.com/CodeDiggs/jobboard/blob/7257aeb129e321da7f678d57e8f3df4600862c0d/.github/workflows/reliability-queue-rehearsal.yml#L37-L57) skipped after the error |
| [153139740952](https://github.com/CodeDiggs/jobboard/actions/runs/49713570833/job/153139740952) | [Revised inputs](https://github.com/CodeDiggs/jobboard/blob/0028a0093d67d46e60873ab93369bbe4c6d1655f/docs/site-reliability/rehearse_queue_2026_12_16.py#L11-L23), fixed 04:00 UTC | 413 total · 412 passed · 1 skipped | 12 synthetic comparisons, eight browser suites, local Visa and storage checks completed |
| [153141629964](https://github.com/CodeDiggs/jobboard/actions/runs/49714144113/job/153141629964) | [Revised inputs](https://github.com/CodeDiggs/jobboard/blob/0bc6b56d02e9e9c84e2d89a3a820dc8effdf6a4b/docs/site-reliability/rehearse_queue_2026_12_16.py#L11-L23), [temporary local-midnight patch](https://github.com/CodeDiggs/jobboard/blob/0bc6b56d02e9e9c84e2d89a3a820dc8effdf6a4b/.github/workflows/reliability-queue-rehearsal.yml#L55-L76) | 415 total · 414 passed · 1 skipped | Same later groups completed |
| [153140176546](https://github.com/CodeDiggs/jobboard/actions/runs/49713703045/job/153140176546) | Publisher [ad55ddfb](https://github.com/CodeDiggs/jobboard/commit/ad55ddfb71f11ec2ff138345281e385b6b286e9e) via [dd08e95a](https://github.com/CodeDiggs/jobboard/commit/dd08e95a7b0cf597573ff97dbe5562aea121d09d) | 9 availability and 7 directory tests passed | No mission tests in that job |
| [153141735386](https://github.com/CodeDiggs/jobboard/actions/runs/49714175299/job/153141735386) | Publisher [9bd636b3](https://github.com/CodeDiggs/jobboard/commit/9bd636b3d3db72588171d7bca8890887faf56d45) via [faead32c](https://github.com/CodeDiggs/jobboard/commit/faead32cf39febda70bf7d1ef0c271be3b4add91) | The same 16 names and 12 mission tests passed | [Publisher workflow](https://github.com/CodeDiggs/jobboard/blob/9bd636b3d3db72588171d7bca8890887faf56d45/.github/workflows/publisher-availability.yml) logged 2026f and 04:00 UTC |

**Recount.** [recount_rehearsal.py](recount_rehearsal.py) matched all 411 initial test names in both later combined jobs. Only Havana changed outcome. Two edit and checkout checks first appeared in the second job. A reporting-window check and a Botswana refresh check first appeared in the third. The five additional passes comprise one recovery and four additions. All 28 Publisher names occur among the 415, including the identically named but differently implemented Havana test. Adding 28 would double count names.

The same pinned-model case was skipped in all three combined jobs. The [separate Translation job](https://github.com/CodeDiggs/jobboard/actions/runs/49714973292/job/153144370272) on [e185592d](https://github.com/CodeDiggs/jobboard/commit/e185592dd71459978e6f2234d7b30a34cf1fd4bf) set the [model switch](https://github.com/CodeDiggs/jobboard/blob/e185592dd71459978e6f2234d7b30a34cf1fd4bf/backend/tests/test_neural_translation_constraints.py#L209-L211) and passed 117 translation tests with no skip reported. Discovery used the matching filename pattern without listing each name. That supports coverage on the PR test merge. It cannot fill the combined runs’ missing observation.

**A passing check can document a limitation.** In each later combined job a disposable backup from before withdrawal restored earlier access. A later backup kept the withdrawal in force. In the last job the 12 synthetic comparisons also included eight changed views with matching purchase records, one changed record with matching views, two changes to both and one unchanged control. These were constructed trials. [Oversight retained separate checks](https://github.com/CodeDiggs/jobboard/blob/f31c8dcb29d47b24148177270175905e761aa860/docs/project-coordination.md#L1045-L1047). No incident frequency or live exposure follows.

**Scope of closure.** The third hosted job explicitly applied Publisher [ad55ddfb](https://github.com/CodeDiggs/jobboard/commit/ad55ddfb71f11ec2ff138345281e385b6b286e9e) before adding Reliability’s proposal. The [retained recipe](https://github.com/CodeDiggs/jobboard/blob/2e1193f5013ff229f0d2f0afc28a6e9c94085fb6/docs/site-reliability/rehearse_queue_2026_12_16.py#L11-L23) instead selects [9bd636b3](https://github.com/CodeDiggs/jobboard/commit/9bd636b3d3db72588171d7bca8890887faf56d45) and newer Visa documentation. [Reliability reported](https://github.com/CodeDiggs/jobboard/blob/2e1193f5013ff229f0d2f0afc28a6e9c94085fb6/docs/site-reliability-2026-12-16.md#L183-L205) 414 passes and one skip in that later local combination. The later coordinator run below used Publisher’s actual test in a different combination, excluding the Reliability draft. [Cleanup](https://github.com/CodeDiggs/jobboard/commit/2e1193f5013ff229f0d2f0afc28a6e9c94085fb6) removed the temporary trigger and patch. Only the three ordinary PR workflows ran successfully on that head. [#304](https://github.com/CodeDiggs/jobboard/pull/304#issuecomment-7758808900) was still draft and [#177](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7758762220) remained under review. Release and live effects are unverified.

<details>
<summary>Reproduction and integrity</summary>

Use Python 3.10 or newer with all eight decoded job texts, including the three later jobs in IJB-METHOD-0091, named by numeric job ID and the .log extension. Run `python3 recount_rehearsal.py DIRECTORY`. The script pins SHA-256 of the returned UTF-8 bytes, retains each fully qualified test name and accounts for 11 delayed result lines per combined job. It rejects duplicate names, missing outcomes and totals that disagree. Tests of all three rejection paths passed. Script SHA-256 `6248d50dd1388d4a8fe0c33776cdf0a8641c8e0e0982ec22025a0d800cd8ee7e`.

| Job | Sorted name and outcome SHA-256 (tab between fields, LF including final line) |
|---|---|
| 153135891665 | `5c48b6646810dba8a9e44af5df98dbaf5f0f7f2f53c9a7beb2a0ff72e38a9e26` |
| 153139740952 | `e6681599e394a9ae9dedec9715d87f2bb6b944ad37aecf306268a2dccfbefaef` |
| 153141629964 | `dbd0b633cfaa783015ec6a13819937baa1c5f657176414abb2dde997fbf12c24` |
| 153140176546 | `bc772968af170122888d7073f8a88282ab08b4a02766cc93c525e27532413f4a` |
| 153141735386 | `5c03d4dfd65a2a4f009cd669776c8507c4afce2c4ee5f7a456af71e3e475ddb8` |

I matched 21 applied head lines to the three manifests. Their initial application digests matched the script constants. Both later post-patch values matched the workflow constants. These are comparisons to logged values. No full application rebuild or service request was made.

</details>

<details>
<summary>Provenance for IJB-METHOD-0088</summary>

PROVENANCE_ID: IJB-METHOD-0088  
ORIGIN: Reliability ran three isolated combinations. Publisher expanded its own workflow. The researcher designed an offline comparison of names, outcomes and exact inputs.  
TRIGGER: December 16, 2026, 21:12–21:18 ICT (UTC+07). Determine how the backend count changed, which code ran and which negative observations survived successful checks.  
SOURCE_REF: Five jobs and manifests, the separate Translation run, the cleanup, and the offline counter above. Full references in research/ai-methodology/provenance.jsonl at IJB-METHOD-0088.  
DERIVED_FROM: IJB-METHOD-0087 · IJB-SRE-0165 · IJB-SRE-0166 · IJB-SRE-0167 · IJB-SRE-0168 · IJB-COORD-0166  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed def10e9291217a4342238d61e77696c3ec09e834.  
ACTION: Recount five logs, compare test names with versions and step outcomes, then check recovery observations and later workflow removal.  
AUTHORITY: Owner-authorized documentary research, offline checks and reporting on the assigned research branches only. No authority to operate or release the application.  
VERIFIED_BY: Researcher matched all 21 applied head lines to the three manifests and checked emitted application hashes against recorded expectations. Parsed each named result and terminal count. Duplicate, incomplete and missing-total controls were rejected. Inspected the separate Translation discovery job and source.  
EVIDENCE_STATUS: 409, 412 and 414 passes across 411, 413 and 415 named tests. One error cleared and four names were added. The same model test was skipped throughout. Both later jobs reproduced the same synthetic access limitation.  
ADOPTION_STATUS: The final hosted rehearsal used the Reliability proposal. A separate 28-test Publisher job used the Publisher file. The later full combination with that file is worker-reported local evidence. Draft remained open at retrieval.  
ORIGIN_CONFIDENCE: High for the inspected artifacts, terminal statuses and counters. Matching names do not establish identical implementations. No estimate of live safety, elapsed development time, causal effect or comparative productivity.

</details>

### IJB-METHOD-0091 · Two runs with 415 tests covered different work

The [later coordinator record](https://github.com/CodeDiggs/jobboard/blob/4a57b9a736afd0c22461e15e18f576c80900a98b/docs/project-coordination.md#L1066-L1103) changed the verification picture. Its [workflow](https://github.com/CodeDiggs/jobboard/blob/2018bb452e6c9aec9c02166e4bd71f7e4a2f4e05/.github/workflows/coordination-release-sequence-20261216.yml#L30-L83) built three combinations from [3b60d7c0](https://github.com/CodeDiggs/jobboard/commit/3b60d7c0f89d4d53e97e04a838610876055839ab). Each job listed the expected inputs and a snapshot matching all three tree IDs in the register. The final job checked the exact Publisher test and Visa configuration blob IDs before testing. Draft #304 was outside this sequence.

| Hosted queue stage | Backend tests passed | Other suites passed | Sorted outcome SHA-256 under 0088 |
|---|---:|---:|---|
| [#251](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145/job/153487131496) | 105 | 5 | `ba3cf44ac8efca16a69efcf73a0dbde77abbdb3af64cc521fc4aeb2c7915b5fb` |
| [Plus #298](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145/job/153487132185) | 120 | 6 | `16fa1f93b387353c9be8f3f4978a284a2a626d4ff6964fdb21f1100229a2f32f` |
| [Plus #296, #300, #302 and #305](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145/job/153487132040) | 415 | 10 | `e7a7ea8aed12e1ddf83feaeaccff24b44ea6b1c850cdd2020a390dcb7d95bbe0` |

**Counting.** The 105 names recur in the 120 and all 120 recur in the 415. The three jobs report 640 backend executions over 415 distinct names, with zero skips. These overlapping stages measure different combinations. They give no estimate of effort saved.

**Identity.** Comparing the [153141629964](https://github.com/CodeDiggs/jobboard/actions/runs/49714144113/job/153141629964) and [153487132040](https://github.com/CodeDiggs/jobboard/actions/runs/49816512145/job/153487132040) logs gives 414 shared names. The large-country page test present only in the earlier run gave way to the Irish monitoring test present only in the later one. Of the shared names, 413 passed twice and the pinned-model case moved from skipped to passed. The Havana test passed in both jobs but the earlier one used the temporary proposal. The later job verified the Publisher file and logged the test passing. A pre-withdrawal backup again restored earlier access in the disposable exercise. The same headline total therefore conceals changes to scope, implementation and outcome.

**An open correction.** [Visa](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7773623473) and [oversight](https://github.com/CodeDiggs/jobboard/blob/4a57b9a736afd0c22461e15e18f576c80900a98b/docs/project-coordination.md#L1115-L1117) reported that all ten Irish immigration profiles had now recorded denials. The tested candidate still describes six using other checks as the reason. This leaves a wording question despite successful branch tests. These reports do not establish ten separate requests. I did not access the service or source sites.

<details>
<summary>Provenance for IJB-METHOD-0091</summary>

PROVENANCE_ID: IJB-METHOD-0091  
ORIGIN: Oversight assembled the worker revisions as a separate six-PR sequence. Visa and oversight reported a change to the observations underlying the manual reasons. The researcher selected the matched-name comparison.  
TRIGGER: December 16, 2026, 21:19–21:21 ICT (UTC+07). A new coordinator record appeared during review of the earlier runs. Check whether the later 415 tests cover the same inputs.  
SOURCE_REF: Subsequent coordinator record, dated workflow, three jobs and the eight-log counter above. Full references in research/ai-methodology/provenance.jsonl at IJB-METHOD-0091.  
DERIVED_FROM: IJB-METHOD-0088 · IJB-METHOD-0089 · IJB-PROJECT-0098 · IJB-PROJECT-0099 · VISA-20261216-141  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed def10e9291217a4342238d61e77696c3ec09e834.  
ACTION: Extend the counter to three subsequent jobs, compare test identities across the two 415-test runs and distinguish a hosted result from later source reports.  
AUTHORITY: Owner-authorized documentary research, offline checks and reporting on the assigned research branches only. No authority to operate or release the application.  
VERIFIED_BY: Researcher checked trigger, workflow, file hash guards, all nine applied revision entries, logged tree IDs against the register, suite markers and per-test results. Counted six candidate monitoring reasons referring to other checks.  
EVIDENCE_STATUS: 640 executions across three stages cover 415 distinct names. The two 415-test jobs share 414 names. The earlier skip passed in the later run. One draft-specific check left and one Visa check entered. The synthetic withdrawal observation recurred.  
ADOPTION_STATUS: The final Publisher test and Visa configuration have hosted evidence together in a different combination. Six manual reasons need follow-up per the two role records. No deployment established.  
ORIGIN_CONFIDENCE: High for archived jobs and tested inputs. Later external failures are attributed reports from the same project, not independent field observations.

</details>

## December 17, 2026 · What changed before specialization and during succession

**A listing correction preceded the documented division of work.** On identical saved data, the original Tokyo selector returned zero jobs and the first 2026 revision returned 39. Later, the coordinator’s successor preserved ownership while one merge status went out of date. These are different outcomes. Neither supplies a comparison of developer productivity.

`jobboard-methodology` · `research/ai-methodology` · [starting revision](https://github.com/CodeDiggs/jobboard/commit/bbb52fd0f5aa8cb74640b943002695d64c3a15ed) · December 17 ICT (UTC+07). Historical times below are UTC. **V** is an inspected artifact or a stated replay result, **P** an attributed account, **I** an inference and **U** an unresolved question. The [December 10 inventory](https://github.com/CodeDiggs/jobboard/blob/bbb52fd0f5aa8cb74640b943002695d64c3a15ed/research/ai-methodology/initial-inventory.md#L1-L97) and its [later handoff correction](https://github.com/CodeDiggs/jobboard/blob/bbb52fd0f5aa8cb74640b943002695d64c3a15ed/research/ai-methodology/initial-inventory.md#L99-L116) remain intact. This pass follows C01–C03 within the existing ten cases.

### C01 · Historical instructions, technical proposals and adoption

These entries extend H01 and H10–H14. They paraphrase retrieved conversation summaries. Exact wording, full transcripts and the identity of each code author remain unavailable.

| Intervention and source date | Human direction or report (P) | Assistant contribution (P) and artifact check (V) |
| --- | --- | --- |
| H21 · Nov 4–6, 2025 | Start with React, TypeScript and Vite, then Flask. Keep both parts in one repository. Selecting a country should show its jobs immediately. At 21:58:19 on Nov 6, the owner asked for the Japan source to follow regional selection. | The owner reported running commands locally. The assistant helped with setup and reported a working connection. [First layout](https://github.com/CodeDiggs/jobboard/commit/9759abd579843a268855de4e92bfeacb633b225d), [integration](https://github.com/CodeDiggs/jobboard/commit/4c69c3ba280c4fcf2008d9e8a0edc416edb739b1) and [regional code](https://github.com/CodeDiggs/jobboard/commit/70e039af109d416817c75e40ad58acbf1f0ef8be) survive. A successful request could coexist with sample data elsewhere. |
| H22 · Nov 30, 2026 | At 14:36:52 the owner asked to resume work and address existing problems. The recovered account also records acceptance of a common site design. | At 14:43:04 the assistant suggested database-backed browsing and separate imports. Its 15:08:10 report described [PR 1](https://github.com/CodeDiggs/jobboard/pull/1). The [merge](https://github.com/CodeDiggs/jobboard/commit/386657d0bc97cde635e123d32a35f4506d22c66a) followed at 15:10:40. The reported approval is separate from the Git event. |
| H23 · Dec 1–2, 2026 | On Dec 1 at 17:13:44 the owner reported moving translation into another conversation. On Dec 2 at 03:08:51 he proposed grouping publisher research by country, contacting sources, then integrating eligible ones. | The earlier workflow continued with publisher work. [PR 34](https://github.com/CodeDiggs/jobboard/pull/34) already credited [PR 33](https://github.com/CodeDiggs/jobboard/pull/33) on Dec 1 and [used the language helper](https://github.com/CodeDiggs/jobboard/blob/027478e12f38631a002ccadc64f8d5d217d5bec1/backend/routes/getonboard_website.py#L1-L10). The Dec 2 proposal cannot explain that earlier implementation. No outreach totals or rights conclusions follow. |

The ten commits in the inspected 2025 ancestry form one parent chain. [Nov 26](https://github.com/CodeDiggs/jobboard/commit/7484dfbbc9341ccdd0a7cb4721df9b80eb502204) is both the parent of the [PR 1 change](https://github.com/CodeDiggs/jobboard/commit/2b5aa34cfee1169d2b32b6a5128a03c1edbdae29) and the first parent of its merge. This locates a technical transition in the recorded history. Activity elsewhere during the gap is unknown.

**When ownership changed.** The Dec 1 translation PR used `feat/site-and-listing-translation`. Its [helper](https://github.com/CodeDiggs/jobboard/blob/ecdb2fbd12139f6e5751cdffeca40516a2480232/backend/utils/site_language.py) and the [publisher copy](https://github.com/CodeDiggs/jobboard/blob/027478e12f38631a002ccadc64f8d5d217d5bec1/backend/utils/site_language.py) share blob `3b2b9f9b0d0d19d5ccf8cebfc85c8deacb6ee05a`. The enduring audit branch appears on [Dec 4 in #95](https://github.com/CodeDiggs/jobboard/pull/95). [Visa work](https://github.com/CodeDiggs/jobboard/pull/123) merged on Dec 9 at 00:17:59, before the [branch rule was recorded](https://github.com/CodeDiggs/jobboard/blob/7b8b01c148be39c21aaa4d56ba055c9343db7735/docs/coordination-provenance.jsonl#L22) at 01:26:58. The record attributes the rule to the owner and the choice to document it in AGENTS.md to the coordinator.

The Dec 9 17:12:40 oversight instruction (P, H14) precedes [#160](https://github.com/CodeDiggs/jobboard/issues/160) at 17:15:37, or Dec 10 at 00:15:37 ICT. Its retained opening assigns decisions and review to `coordination/project-oversight`. Publisher owns sources and application routes on `coordination/publisher-coverage`, Translation owns vacancy wording and shared controls on `audit/mixed-language-title-salary-2026-12-04`, and Visa owns guidance, including its translations, on `feature/visa-directory`. [Publisher](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7570621645) and [Translation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7570778166) separately recorded pickup before the Dec 10 successor handoff.

The [expanded responsibility map](https://github.com/CodeDiggs/jobboard/blob/bbb52fd0f5aa8cb74640b943002695d64c3a15ed/research/ai-methodology/initial-inventory.md#L151-L172) still accounts for all 11 worker roles on 10 project branches in the board section dated Dec 16 at 21:23 ICT. Count Strategy and Creative separately on [their shared branch](https://github.com/CodeDiggs/jobboard/blob/c2bd684b0ab586184afe4a05f5882f09cc65be48/docs/project-coordination.md#L380-L388). Exclude oversight and the shared research branch. SHA-256 of the UTF-8 board body before the first literal `<details>` was `4ebf6a9d6a237ee264116a484cce11f888a6118d914c5181b1640defcd4dd881`. This counts assignments only.

<details>
<summary>Provenance for IJB-METHOD-0094</summary>

PROVENANCE_ID: IJB-METHOD-0094  
ORIGIN: The owner requested the history and the original role split. Earlier assistants proposed technical changes and the oversight mechanism. The researcher chose the ancestry and responsibility checks.  
TRIGGER: 2026-12-17 UTC (ICT is UTC+07) · 01:17–01:26. Resume the assigned work and check whether the original inventory already exists.  
SOURCE_REF: H21–H23, the linked commits, board snapshot and assignment map above. Exact references in research/ai-methodology/provenance.jsonl at IJB-METHOD-0094.  
DERIVED_FROM: IJB-METHOD-0003 · IJB-METHOD-0059 · IJB-METHOD-0065 · IJB-METHOD-0093 · IJB-COORD-0022 · IJB-PROJECT-0001 · IJB-PROJECT-0066 · IJB-PROJECT-0100  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed bbb52fd0f5aa8cb74640b943002695d64c3a15ed.  
ACTION: Resume the existing stream, check governance and earlier receipt, extend the intervention register and trace the change from direct development to assigned work.  
AUTHORITY: Direct owner assignment for documentary research, offline verification and reporting on the two existing research branches. No operational or release authority.  
VERIFIED_BY: Researcher read the pinned inventories, project rules, shared guidance, Director checkpoint and board. Checked parent links through PR 1, the helper blob at two merges, the branch rule and the marketing exception.  
EVIDENCE_STATUS: Ten commits form the examined 2025 chain. PR 1 was built directly on its tip. The December 1 owner report and shared helper precede the December 9 rule and board. Eleven worker assignments on ten project branches in the retained December 16 21:23 ICT section.  
ADOPTION_STATUS: Extends C01 in place. The existing initial handoff was received later. No new branch or inferred worker receipt.  
ORIGIN_CONFIDENCE: High for repository chronology and explicit assignments. The original conversational sequence is attributed. First-ever split and personal code authorship remain unknown.

</details>


### C01 baseline · The same 80 listings under two filters

**What was replayed.** The [November 2025 page](https://github.com/CodeDiggs/jobboard/blob/386657d0bc97cde635e123d32a35f4506d22c66a/backend/gaijinpot_dump.html) and [PR 1 page](https://github.com/CodeDiggs/jobboard/blob/386657d0bc97cde635e123d32a35f4506d22c66a/backend/gaijinpot_dump.html) have Git blob `4cb31c04e3b498396328a0c7113d7bd6ad495e6a`. The [offline script](replay_initial_workflow.py) reads the saved HTML without running it. It found 81 cards and 80 distinct IDs. The duplicate agreed on title and location. Both filters received the same 80 rows. This controls for the input and isolates the selection rule. The earlier application could combine additional results and did not necessarily deduplicate them.

| Test | [Nov 26, 2025 filter](https://github.com/CodeDiggs/jobboard/blob/7484dfbbc9341ccdd0a7cb4721df9b80eb502204/jobboard-frontend/src/App.tsx#L84-L103) | [Nov 30, 2026 filter](https://github.com/CodeDiggs/jobboard/blob/386657d0bc97cde635e123d32a35f4506d22c66a/jobboard-frontend/src/App.tsx#L39-L43) |
| --- | ---: | ---: |
| Tokyo using the corresponding menu input | 0 of 80 IDs | 39 of 80 IDs |
| At least one of the 47 prefectures | 0 of 80 IDs | 74 of 80 IDs |
| Synthetic row with matching location name only, one per prefecture | 0 of 47 | 47 of 47 |
| Matching location code only | 47 of 47 | 47 of 47 |
| Code in title only, unrelated location | 47 of 47 | 0 of 47 |

The [earlier menu](https://github.com/CodeDiggs/jobboard/blob/7484dfbbc9341ccdd0a7cb4721df9b80eb502204/jobboard-frontend/src/components/LeftNav.tsx#L96-L103) sent `JP-13` for [Tokyo](https://github.com/CodeDiggs/jobboard/blob/7484dfbbc9341ccdd0a7cb4721df9b80eb502204/jobboard-frontend/src/data/japanRegions.ts#L28). The filter searched the raw location and title for that code. The [later menu](https://github.com/CodeDiggs/jobboard/blob/386657d0bc97cde635e123d32a35f4506d22c66a/jobboard-frontend/src/components/LeftNav.tsx#L16-L18) passed both name and code, and the new filter searched location alone. As a diagnostic, substituting the name in the old predicate gave **41** hits. Two came from titles alone. This substitution was a researcher control. It is not a historical fix.

Of 80 IDs, 73 matched one prefecture, one matched two and six matched none. Four of the six said nationwide and two named only the country. Thus 75 row–prefecture matches describe 74 distinct IDs. This is string matching on one saved page. It does not validate employer locations. The replay agrees with [PR 1’s Tokyo assertion](https://github.com/CodeDiggs/jobboard/blob/386657d0bc97cde635e123d32a35f4506d22c66a/backend/tests/test_listings.py#L82-L92) through a different path. The eight test methods and the reported suite result are separate evidence. The original suite was not rerun.

**Two ways to see examples.** H11 described an apparent return to sample listings. The API helper and the server could each supply them.

| Controlled call to the archived list helper | [Nov 10](https://github.com/CodeDiggs/jobboard/blob/70e039af109d416817c75e40ad58acbf1f0ef8be/jobboard-frontend/src/api.ts#L68-L90) | [Nov 26](https://github.com/CodeDiggs/jobboard/blob/7484dfbbc9341ccdd0a7cb4721df9b80eb502204/jobboard-frontend/src/api.ts#L89-L143) | [PR 1](https://github.com/CodeDiggs/jobboard/blob/386657d0bc97cde635e123d32a35f4506d22c66a/jobboard-frontend/src/api.ts#L29-L62) |
| --- | --- | --- | --- |
| Configured provider returns a successful empty list | Empty | Empty | Empty |
| Configured provider returns 503 or rejects the request | Sample | Empty | Error propagated |
| No configured base URL, relative request would return 503 | Sample without a request | Sample without a request | Relative request, then error |
| Local list request returns 503 | Sample | Sample | Error propagated |

The earlier [JapanJobs route](https://github.com/CodeDiggs/jobboard/blob/7484dfbbc9341ccdd0a7cb4721df9b80eb502204/backend/routes/external/japanjobs_routes.py#L7-L39) supplied two fixed rows on a cache miss. The [general route](https://github.com/CodeDiggs/jobboard/blob/7484dfbbc9341ccdd0a7cb4721df9b80eb502204/backend/routes/job_routes.py#L35-L53) inserted an example when its table was empty, without applying the country filter. PR 1 [routed JapanJobs through the database](https://github.com/CodeDiggs/jobboard/blob/386657d0bc97cde635e123d32a35f4506d22c66a/backend/routes/external/japanjobs_routes.py) and [excluded the known example from visible results](https://github.com/CodeDiggs/jobboard/blob/386657d0bc97cde635e123d32a35f4506d22c66a/backend/routes/job_routes.py#L11-L32). These are source observations. A bad regional match and a sample listing are distinguishable mechanisms. Without the original response, environment and browser state, the path actually experienced remains U.

**Reproduce from a full checkout** with Python 3.12, lxml and Node 24 by running `python3 research/ai-methodology/replay_initial_workflow.py`. The three pinned commits must be available locally. The alternative input directory layout is in the script. The replay checks ten blobs, runs extracted predicates and API helpers with simulated responses, and makes no network calls. Script SHA-256 `657f22dad908e54adb0100f7d73ae003092aa7d48df5b9dbc3f03e527e7c7f4d`. Output SHA-256 `5203ce2c40fc0d4edb647a387dafd5f03574759f007f7982ce4073785c1995fc`.

<details>
<summary>Provenance for IJB-METHOD-0095</summary>

PROVENANCE_ID: IJB-METHOD-0095  
ORIGIN: The owner requested country and regional browsing and later requested work on existing issues. The assistant proposed database-backed browsing. The researcher designed an offline comparison of filters and error handling.  
TRIGGER: 2026-12-17 UTC (ICT is UTC+07) · 01:19–01:26. Test the historical symptom in H11 and the first 2026 repair against retained inputs.  
SOURCE_REF: The ten pinned inputs and hashes in replay_initial_workflow.py, linked server routes, PR 1 and H11, H21–H22. Full manifest references under IJB-METHOD-0095 in research/ai-methodology/provenance.jsonl.  
DERIVED_FROM: IJB-METHOD-0094 · IJB-METHOD-0065 · H11 · H21 · H22  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed bbb52fd0f5aa8cb74640b943002695d64c3a15ed.  
ACTION: Extract the two archived filter expressions and three API helpers. Compare identical input rows, prefecture controls and controlled failures. Examine separate server-side sample paths.  
AUTHORITY: Direct owner assignment for documentary research, offline verification and reporting on the two existing research branches. No operational or release authority.  
VERIFIED_BY: Researcher checked ten Git blob IDs, duplicate ID consistency, equal prefecture maps, a deliberate hash mismatch and replay assertions with Python 3.12.16, lxml 6.1.0 and Node 24.24.0. No original full suite or live system ran.  
EVIDENCE_STATUS: Same fixture, 81 cards and 80 distinct IDs. Tokyo selection returned 0 then 39. Old filter with a name substituted gave 41 including two title-only hits. The client and server had distinct paths to example rows.  
ADOPTION_STATUS: PR 1 merged. The recorded predicate changed before the documented role split. No evidence of a 2025 user session, deployment or performance effect follows.  
ORIGIN_CONFIDENCE: High for code, fixture and replay. The exact cause of the reported symptom and authorship of the implementation remain unknown.

</details>

### Three outcomes at the December 10 handoff

| Case | Verified outcome | Limit |
| --- | --- | --- |
| C01 · Organizational continuity | The [first direction check](https://github.com/CodeDiggs/jobboard/commit/1a1b5c0181de612bf51aec0df9b10ba45b1bd1e7) is the direct parent of the [successor record](https://github.com/CodeDiggs/jobboard/commit/1128958a2ef3ff36ab9bb7db50475b924f8fb413). They use the same stream and cite the same board. The successor named one editor and a second reviewer for shared files. | The conversation failure is a participant report. Retaining assignments did not keep every status current. |
| C02 · A successful specialist check | [PR 169’s job](https://github.com/CodeDiggs/jobboard/actions/runs/48450463734/job/148825051378) ended at 01:49:42, **42 seconds before** the [merge](https://github.com/CodeDiggs/jobboard/pull/169) at 01:50:24. The job reported 32 pay and 20 authorization checks across seven IDs with no target failures. | The job tested the then-served revision. It could not certify a later deployment. The same records flagged other missing fields on 31 of 32 pay and 12 of 20 authorization reads. |
| C03 · Interrupted release verification | The [PR 170 push job](https://github.com/CodeDiggs/jobboard/actions/runs/48453515018/job/148835453530) ended in failure at 02:13:07. It logged 22 pay and 15 authorization results, seven revision/language failures and eight HTTP 502 responses. | The 15 interruptions leave those readings unverified. They establish neither 15 translation errors nor a single service cause. |

**An assignment survived while its status changed.** Five successive revisions from the [starting tree](https://github.com/CodeDiggs/jobboard/commit/e578c493db083b585ca20088cc14dc1cf54409ef) through [0002](https://github.com/CodeDiggs/jobboard/commit/1a1b5c0181de612bf51aec0df9b10ba45b1bd1e7), [0003](https://github.com/CodeDiggs/jobboard/commit/1128958a2ef3ff36ab9bb7db50475b924f8fb413), [0004](https://github.com/CodeDiggs/jobboard/commit/6b35159b87fe5df4cf2fb346b013b069568530c7) and [0005](https://github.com/CodeDiggs/jobboard/commit/e9d2980dcd2adcbe40deaf4d360a959750f60335) share tree `312dcc61d154b57a0bc43e0e30a9b669a85577e2`. Their messages preserve decisions. A comparison of changed files alone would miss all four records.

| UTC | Source and event | Cumulative #170 log entries at the cutoff |
| --- | --- | --- |
| 02:08:30 | [Publisher PR 172 merged](https://github.com/CodeDiggs/jobboard/pull/172). | 9 exact, 13 interrupted |
| 02:08:52 | The [successor posted](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488) with instructions to follow deployment and import. The post correctly treated #170 as pending. | 11 exact, 13 interrupted, 28 of 52 without either marker |
| 02:09:29 | [Publisher reported the merge](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572489038), 37 seconds after the handoff post. | 13 exact, 13 interrupted |
| 02:09:32 | [The successor’s commit](https://github.com/CodeDiggs/jobboard/commit/1128958a2ef3ff36ab9bb7db50475b924f8fb413) still described #172 as open, 62 seconds after the merge. The commit and earlier posted instructions are separate artifacts. | 13 exact, 13 interrupted |
| 02:13:07 | The targeted job finished. The workflow metadata updated one second later. | 37 exact, 15 interrupted |
| 02:13:13–02:13:57 | The [next oversight comment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572562932) explicitly updated the earlier snapshot and reported the failed checks. These are its creation and edit times. The [02:14:46 commit](https://github.com/CodeDiggs/jobboard/commit/e9d2980dcd2adcbe40deaf4d360a959750f60335) preserves the correction. | Final result available. The sentence first added at each edit is unknown. |

The [successor post](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488) and [Publisher post](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572489038) have matching creation and update times individually. There is no timestamp for drafting, reading or delivery to another conversation. The ordering shows a stale status followed by a documented correction. It does not identify who had seen the merge, whether any work was duplicated or how much effort was saved.

**Deployment boundary.** [Oversight](https://github.com/CodeDiggs/jobboard/commit/e9d2980dcd2adcbe40deaf4d360a959750f60335) and [Reliability](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7604984314) report the #172 revision live at 02:09:52. The last two HTTP 502 messages in the #170 job were logged at 02:09:37 and 02:09:53. The other thirteen interruptions preceded the merge. The live time is a report about the same underlying host, without a new direct host check. Log emission time cannot identify a request’s serving revision. The [later worker explanation](https://github.com/CodeDiggs/jobboard/pull/170#issuecomment-7572606913) attributes seven failures to the prior revision. The [combined assertion](https://github.com/CodeDiggs/jobboard/blob/ea165aef2402eeb35fd75c0c69193b594ce82f65/jobboard-frontend/tests/live_pay_authorization.py#L81-L87) cannot isolate that condition from language mismatch.

The successor proposed [Marketplace](https://github.com/CodeDiggs/jobboard/commit/6b35159b87fe5df4cf2fb346b013b069568530c7) and [Reliability](https://github.com/CodeDiggs/jobboard/commit/e9d2980dcd2adcbe40deaf4d360a959750f60335). The [owner’s reported intervention](https://github.com/CodeDiggs/jobboard/blob/c2bd684b0ab586184afe4a05f5882f09cc65be48/docs/project-coordination.md#L93-L102) and the Dec 11 [Reliability](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604883369) and [Marketplace](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604978833) acknowledgments distinguish proposal, authorization and pickup. The incident [#177](https://github.com/CodeDiggs/jobboard/issues/177) remained open at inspection.

**Recount.** Parse timestamped `PAY EXACT`, `AUTH EXACT` and `PAY AUTH NOT VERIFIED` JSON rows emitted before each cutoff. Match failures in order against the terminal result. For these two jobs the exact and interrupted sets are disjoint. The [earlier key convention](https://github.com/CodeDiggs/jobboard/blob/bbb52fd0f5aa8cb74640b943002695d64c3a15ed/research/ai-methodology/initial-inventory.md#L230) gives the same 52 unique keys and SHA-256 `864b31efe47c39a1276403c14f2ba2a4d6824353533c4a11b127b311aea9eab3` for both jobs. Counts at a cutoff describe logged messages, without assuming visibility to workers. In the separate [#164 push log](https://github.com/CodeDiggs/jobboard/actions/runs/48447223031/job/148813940546), three HTTP 502 revision probes preceded the successful result with 20 EEAS and ten CNC rows. The result still required semantic review.

SHA-256 of the UTF-8 comment bodies, in event order, was `82931a331f3c2e14bd767ff71e9424e94537c33485e18d4df3a2098a4400afc9` for the handoff, `70e3a3da4ef049560da9e0ba03ed1e371d69cf4b6b8c3df820890df6ca56fa80` for Publisher and `25375fc60af95c6c64d1755eebca2f00a7a2803aa006f1293e6fde6c3502e0aa` for the updated oversight comment. The register stores decoded log hashes.

**Open questions.** Which earlier conversations or local changes are absent from Git? Which request produced the reported regional symptom? When was the open-PR status observed? No evidence here measures person-hours, downtime, superiority over a different workflow or independent replication.

<details>
<summary>Provenance for IJB-METHOD-0096</summary>

PROVENANCE_ID: IJB-METHOD-0096  
ORIGIN: The owner assigned oversight, reported loss of the previous conversation and retained scope decisions. The successor recorded the assignments and proposals. The researcher compared the handoff with concurrent work.  
TRIGGER: 2026-12-17 UTC (ICT is UTC+07) · 01:20–01:27. Reconcile the three initial cases at the December 10 handoff, including an outdated status in IJB-PROJECT-0003.  
SOURCE_REF: Linked sequence IJB-PROJECT-0002 through 0005 and 0019, PRs 164, 169, 170 and 172, the three named archived jobs and comment hashes above. See research/ai-methodology/provenance.jsonl at IJB-METHOD-0096.  
DERIVED_FROM: IJB-METHOD-0065 · IJB-METHOD-0066 · IJB-METHOD-0067 · IJB-METHOD-0094 · IJB-PROJECT-0002 · IJB-PROJECT-0003 · IJB-PROJECT-0004 · IJB-PROJECT-0005 · IJB-PROJECT-0019  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology on research/ai-methodology. Observed bbb52fd0f5aa8cb74640b943002695d64c3a15ed.  
ACTION: Compare the coordinator’s recorded status to merge, posting and update times. Recount translation results at the handoff and at completion. Distinguish reported deployment from a verified user outcome.  
AUTHORITY: Direct owner assignment for documentary research, offline verification and reporting on the two existing research branches. No operational or release authority.  
VERIFIED_BY: Researcher checked four consecutive parent links and five identical trees, read comments with both timestamps, retrieved jobs and logs, matched the two 52-key sets and compared each interruption with the terminal array. Deployment timing comes from archived role reports. No live deployment query or rerun.  
EVIDENCE_STATUS: The #172 merge preceded the handoff post by 22 seconds and the successor commit by 62 seconds. Publisher and oversight subsequently recorded the merge. At posting, #170 had 11 exact and 13 interrupted pairs logged. It finished with 37 and 15. The 52-check #169 pass preceded merge.  
ADOPTION_STATUS: C01 continuity, C02 bounded success and C03 interrupted verification retained. Later update documented. Pickup is separate from recommendation. No claim of lossless context, service cause or efficiency.  
ORIGIN_CONFIDENCE: High for GitHub ordering and logs. Drafting time, individual observation, host status at any user request and causality remain unresolved.

</details>
