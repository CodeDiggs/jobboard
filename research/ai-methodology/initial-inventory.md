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
