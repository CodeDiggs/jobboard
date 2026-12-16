# Pass 4 — Market visibility versus vacancy acquisition

Stream: jobboard-methodology. Owner: John Giles. Investigation begun 2026-12-10, resumed 2026-12-13 (Vietnam local dates). Historical checkpoints below in UTC. Prior research HEAD 900d245383d7271ba1e8e1dc54e08370ab69be3b; shared HEAD 453f3a45c1f47faaf7cbccd27167bc141b1b9554. Read-only operational investigation; no application changes. Current main observed 78a917adfa824d9872758f3cea375d970ec8c984. Earlier cases remain intact.

## Receipt, assignment and evidence convention

METHOD-COORD-20261210-006 explicitly acknowledges C06/C07 and directs this visibility investigation. METHOD-COORD-20261211-010/012 retain descriptive comparison, verification and release restrictions. These director records were inspected at shared director HEAD f1dcc5894ffe7304030a311cfa6dac3288372ad5. Prior seven cases received; receipt does not mean final manuscript adoption. Detailed research stays here; cross-project summary goes only to assigned shared branch. This case extends the earlier sequence as IJB-C08 (C08). Follow-up to C07 is not an additional independent case.

The interrupted pass left the permanent branches unchanged; both refs were checked before resuming. No assertion about the cause of the interruption. Dates and counts are tied to their actual source checkpoints rather than represented as current market coverage.

## IJB-C08 — Operational metric changes under a human directive

**Bounded question:** Does a smaller, evidence-filtered country directory represent loss of available vacancies, improved display, or actual acquisition? What records permit those outcomes to be separated? **Window:** December 10 initial baseline, release and follow-ups; later observations identified separately.

**Origin:** John directed the worker to populate or hide empty markets. Publisher Operations selected the shared availability rule, source verification and tests. [Worker pickup, #160](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7574149873); [IJB-COORD-0075/0077](https://github.com/CodeDiggs/jobboard/blob/88ab22ef635cd341c1e5e924ab9d78b9b335cdd4/docs/coordination-provenance.jsonl#L75-L77); [coordinator 0010](https://github.com/CodeDiggs/jobboard/blob/48fdde9274ab326349b34c87e1075727c110e1d3/docs/project-coordination.md#L43). Owner instruction attributed by participant records; complete original private prompt not independently recovered. Authority is product policy, not unrestricted source collection or publisher contract acceptance.

### Pinned implementation and test evidence

[PR #183](https://github.com/CodeDiggs/jobboard/pull/183), merged fe0765857b4e187506139f2c611b633ded9499f9, 03:54:37; worker reports deployment at 03:56:05. [PR #184](https://github.com/CodeDiggs/jobboard/pull/184), merged 88ab22ef635cd341c1e5e924ab9d78b9b335cdd4 at 04:00:42, records evidence only (three documentation files, no application change).

Direct code and PR file inspection shows:
- The country API preserves the full roster and exposes an additional availability indicator for qualifying collections. App.tsx builds the same eligible list for homepage and location menu: positive count or, without benefit filters, a qualifying collection. Hidden countries remain accessible by direct route; the visa directory is separate. The displayed denominator can change because the component receives the filtered list. Do not confuse that UI denominator with 250 total markets.
- [partner_availability.py](https://github.com/CodeDiggs/jobboard/blob/fe0765857b4e187506139f2c611b633ded9499f9/backend/utils/partner_availability.py) examines supported public widgets, rejects referral-only entries, requires scoped local workplace evidence, rejects global/remote/unspecified locations, and for UN frames rejects procurement and missing closing dates. The availability indicator is a market/publisher expiry in memory, not imported job records. Hourly loop waits after each pass; nominal interval is not a guaranteed start-to-start cadence. Empty or failed checks clear the indicator; it expires after at most two hours from a successful check (or sooner at the applicable UN deadline). Denial/rate-limit stops that publisher for the pass; this is not evidence of universal legal compliance. Jobee and AjiraPlex use local-place and link checks, not the UN dated-notice predicate. A checked frame is weaker evidence than independent employer confirmation of every vacancy.
- [Partner tests](https://github.com/CodeDiggs/jobboard/blob/fe0765857b4e187506139f2c611b633ded9499f9/backend/tests/test_partner_availability.py) contain four deterministic cases including invalid scope, expiry, empty response and exclusion from benefit-filtered browsing. They mock source responses. Test definitions inspected; full 322-test backend run is a worker report (one skipped), not independently rerun here.
- [Candidate workflow](https://github.com/CodeDiggs/jobboard/actions/runs/48467617888/job/148883541555) directly read: 115, 35 and 7 unit tests reported in three groups; build and browser fixture steps succeeded. The log explicitly records “Passed populated-country navigation, search, reset and benefits on desktop and mobile”. The fixture uses five constructed country rows, three eligible, at widths 1280 and 390; it is not the production 124-market observation. [Visa candidate workflow](https://github.com/CodeDiggs/jobboard/actions/runs/48467617971) also completed success. No fresh test execution in this pass.

### Observed outcome and denominator reconciliation

[Worker baseline](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7574149873) at 03:34 UTC: all 250 homepage markets visible; 85 positive built-in counts, 2 separately hosted collections, 86 configured widget-only, 75 referrals only, 2 no route. Built-in count includes more than strictly indexed inventory, so 85 must not be directly subtracted from the later 75 indexed markets to infer ten markets lost.

[Worker production audit, 03:57 UTC](https://github.com/CodeDiggs/jobboard/blob/88ab22ef635cd341c1e5e924ab9d78b9b335cdd4/docs/source-coverage.md#L17-L28), [record 0078](https://github.com/CodeDiggs/jobboard/blob/88ab22ef635cd341c1e5e924ab9d78b9b335cdd4/docs/coordination-provenance.jsonl#L78), [handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7574541667):

| Mutually exclusive strongest route | Visible | Hidden |
|---|---:|---:|
| Current indexed vacancy | 75 | 0 |
| Website-only vacancy | 12 | 0 |
| Checked widget with current local opening evidence | 37 | 0 |
| Configured widget without verified opening | 0 | 49 |
| Referral only | 0 | 75 |
| No route | 0 | 2 |
| Total | 124 | 126 |

Arithmetic verified directly from pinned documentary records: 124/250 = 49.6%; 126/250 = 50.4%; 75+12+37=124; 49+75+2=126. The reported browser audit found identical 124-country sets in the directory and desktop/mobile menu; Greenland search gave zero; clearing restored 124. The previous menu had 85 entries, so it gained 39 eligible markets while homepage visibility fell by 126. These are distinct UI surfaces and a changed classification rule, not a 126-market loss of vacancies or a 39-market acquisition. #183 added zero indexed jobs per coordinator and PR scope. The raw historical 250-row API capture was not retrieved; arithmetic and code/test evidence independently inspected, full production census is participant-reported and coordinator-reconciled.

### Contrast: actual acquisition and repeat publications

[PR #181](https://github.com/CodeDiggs/jobboard/pull/181) merged c941664d4176c3e04997c16df5393064583b9bda. At 03:00 worker reports Mozambique and Uganda each had zero indexed jobs; at 03:17 each had one. Signed-out Apply routes were reportedly traced to original employer forms. [Worker handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7573791191); [evidence record 0074](https://github.com/CodeDiggs/jobboard/blob/8b0501f405dc967bf038ff7806c2716edd268254/docs/coordination-provenance.jsonl#L74). Source inspection confirms a separate embassy-internship collector, validated workplace evidence and declared eligibility. No employment application submitted.

Separate re-query of the retained Render archive (same archive as worker/coordinator, 03:00–06:30 UTC, app type, text filter matching publications of two listings, forward, 100 limit, no more pages) returned exactly:
- 03:16:59.590691417 — Published 2 listings from werkenstages.
- 04:17:24.942844588 — Published 2 listings from werkenstages.
- 05:17:26.489093265 — Published 2 listings from werkenstages.
- 06:17:29.800016748 — Published 2 listings from werkenstages.

These are four publication events reporting two rows each, not eight distinct new vacancies. Association with the same two internships relies on participant source/ID evidence; log rows alone do not establish stable identity. A broader preliminary log query for werkennl returned a different inventory and was not used to identify these internships. The narrowed source-matched query resolves that distinction. Later coordinator 0014 reports seven more runs through 13:22; not independently re-counted here.

[Coordinator log at 78a917a, records 0014, 0021, 0025, 0047](https://github.com/CodeDiggs/jobboard/blob/78a917adfa824d9872758f3cea375d970ec8c984/docs/project-coordination.md) records later Ghana check at 14:20 with 124 visible; Cabo Verde added one indexed opening and became the sole newly visible market at 14:46 (125/250); later sidebar observation 127 requires surface/route reconciliation; December 12 records 139 then 137 after two territories became empty. These are dated participant/coordinator records, not fresh researcher production checks. They illustrate why counts are dynamic, not a monotonic productivity measure. Separate future audit should inspect underlying census and availability transitions.

### Negative evidence, adoption, and release eligibility

Production #183 visa smoke first failed after readiness on a 502, then same revision passed on repeat; coordinator 0012 ties the two observations to a deployment without identifying common cause or continuous downtime. This is C03/C06 follow-up, not an independent new failure. Widget checks can return no confirmed opening or lose access; referral-only markets may nevertheless offer real jobs at external sites. Hiding them is a product eligibility decision, not proof that countries have no employment. No traffic, user satisfaction, placement, revenue or comparative efficiency inference. Public-release eligibility: provisional descriptive example after director/manuscript review and human release approval. No private communications or commercial detail transferred.

## C07 follow-up — dated adoption of previously proposed roles

At earlier C07 checkpoint, Marketplace and Site Reliability were AI recommendations without confirmed authorization or pickup. Preserve those historical records. Later [IJB-PROJECT-0019](https://github.com/CodeDiggs/jobboard/blob/78a917adfa824d9872758f3cea375d970ec8c984/docs/project-coordination.md) states John confirmed on Dec 11 that he started both chats after missing initial proposals and being alerted by a reviewer. This sequence is John's account as recorded by coordinator; do not attribute independent human review or exact elapsed delay beyond dates.

- Reliability: coordinator identifies permanent branch operations/site-reliability and [pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604883369), [incident timeline](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7604984314). Records 0020, 0024 and 0028 describe measured investigation and a later live import agreement check. Those outcomes are participant/coordinator reports pending source-level research of the incident; do not equate role activation with comprehensive reliability.
- Marketplace: coordinator 0019 records named pickup; 0023/0026 document isolated consent/withdrawal regression, correction, release verification and remaining hosted end-to-end limits. No commercial or personal details copied into shared case. Full payment success is not inferred.
- Further organizational initiative: 0038/0040 document coordinator-proposed Sales role, John's authorization and worker pickup. At initial checkpoint no genuine outreach/placement success demonstrated. 0045 documents Reliability succession on its original branch. These are candidate follow-up evidence, not new independently audited cases.

Thus documented human authorization and worker pickup now supersede earlier unknown activation status prospectively, not retroactively. Keep role proposal, human approval, registration, first contribution, adoption and independently verified operation separate. No autonomous organizational authority or causal efficiency established.

## Next investigation

Trace Reliability and Marketplace role activation through exact issue and branch evidence, then their separate failure/recovery tests; inspect the new market census and mission-edition schedule-versus-actual-run findings as later bounded cases. Acknowledge current coordinator handoffs without taking operational ownership. No new roles, production changes, correspondence, schedules or publication.

## Linked terminology correction — 2026-12-15

IJB-EXT-016 / PMR-006: replaced the earlier phrase “Independent retained Render log query” with “Separate re-query of the retained Render archive.” The same underlying host archive was used; this is not independent data generation or independent replication. Earlier report versions and provenance remain available at their original commits. No observed count or historical date changes.

## Market visibility and follow-up · C08 — attribution supplement

jobboard-methodology · research/ai-methodology · 2026-12-16 ICT (UTC+07) · Observed research HEAD `03fba43c6de73f4339ee912952ddedc84fd2c16c`

The original 124 visible and 126 hidden markets describe the participant’s historical snapshot. Later market counts describe later checkpoints. Neither the sum of 250 nor a visibility change establishes a count of newly acquired openings. The C07 follow-up belongs to the existing case.

PROVENANCE_ID: IJB-METHOD-0062  
ORIGIN: The original research report is recorded under IJB-METHOD-0027. The researcher identified missing inline attribution during the owner-directed GitHub audit.  
TRIGGER: 2026-12-16 ICT (UTC+07) direct continuation. The historical triggers stay with the original records.  
SOURCE_REF: [Original report](https://github.com/CodeDiggs/jobboard/blob/ece5c01ea8a82184c4b8c49715353d9706ee65c1/research/ai-methodology/market-visibility-and-role-followup.md) · [Terminology correction](https://github.com/CodeDiggs/jobboard/blob/0047155a5730e08ac63a561eba751e89b87b8d31/research/ai-methodology/market-visibility-and-role-followup.md) · [IJB-METHOD-0027](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L27) · [IJB-METHOD-0028](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L28) · [IJB-METHOD-0036](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L36) · [IJB-METHOD-0037](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L37) · [IJB-METHOD-0038](https://github.com/CodeDiggs/jobboard/blob/03fba43c6de73f4339ee912952ddedc84fd2c16c/research/ai-methodology/provenance.jsonl#L38)  
DERIVED_FROM: IJB-METHOD-0027 · IJB-METHOD-0028 · IJB-METHOD-0036 · IJB-METHOD-0037 · IJB-METHOD-0038  
PERFORMED_BY: Jobboard methodology researcher on the AI platform (N-01), jobboard-methodology, research/ai-methodology. Observed 03fba43c6de73f4339ee912952ddedc84fd2c16c.  
ACTION: Link the visibility report to its dated handoff, terminology correction and denominator qualification. Preserve the difference between display and acquisition.  
AUTHORITY: Standing documentary research remit and owner-directed additive notation repair on this research branch.  
VERIFIED_BY: The researcher checked the first report at ece5c01ea8a82184c4b8c49715353d9706ee65c1 (blob 9a96b63fcfc46549a38401eaf63ac2c10ee9ba0c), the pre-supplement file at 03fba43c6de73f4339ee912952ddedc84fd2c16c and the linked project records. No source operation repeated.  
EVIDENCE_STATUS: Report history and the qualification are documented. The original live census was unavailable for direct reconstruction.  
ADOPTION_STATUS: Retrospective notation added to research/ai-methodology/market-visibility-and-role-followup.md. Original conclusions remain subject to the dated qualifications. No new case, publication or release decision.  
ORIGIN_CONFIDENCE: High for retrieved versions and the current correction. Historical authorship and execution retain their source qualifications.
