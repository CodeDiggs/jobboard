# Visa directory workstream

Initial review: 2026-12-09. Canonical destination list: backend/utils/countries.py
(ISO territories plus XK); no separate country roster. Initial editorial guides:
GB, HK and VN. Every other destination is explicitly pending, not an inferred visa rule.
The guides contain English and Vietnamese summaries; the UI and liability notice
use all ten existing reading languages. Other guide translations remain pending
and are explicitly labelled as English fallback.

## Routes and data

- /boards/visas — standalone searchable destination directory; available to guests after the existing anonymous visitor agreement. No account, registration, login, or JWT is required. The global job-board header links to it.
- /boards/visas/<ISO> — guide or pending status, linked from each vacancy page.
- /boards/visas/updates — confirmed changes, destination filter.
- /visa-updates.atom?country=HK — public read-only subscription (no visitor
  cookie required, contains notice and agreement link).
- /api/visa-directory — agreement-protected coverage/status report.
- backend/data/visa_guides.json — manually verified claims, original sources and
  heading locators; editorial verification date is separate from fetch date.
- backend/data/visa_transitions.json — approved substantive changes only. Empty
  on first deployment; fixtures never enter this file.

## Monitoring

The production Gunicorn worker starts a low-frequency daemon using the existing
persistent disk, not an additional paid service. It does no network work in page
requests. A filesystem lock and atomic JSON replacement protect state across worker
restarts. Sources are individually due every 24 hours, with backoff on failures.
Respect robots.txt, crawl delay, request rate, Retry-After, access denial; do not
follow unreviewed redirects or accept contracts. Verify returned content and anchor.
HTML text fingerprints ignore markup/whitespace changes. Official text PDFs have a bounded text-extraction adapter (8 MB, 100 pages); invalid/encrypted/image-only PDFs fail safely. PDFs remain original citations, with article/page locators in claims. Static laws and notices do not by themselves detect future legislation at a different URL; additional official new-legislation monitors are still needed. Broad page changes are
candidates, not legal determinations. The first successful check establishes a
baseline without a feed item. Failed checks retain the last known guidance.

A source review log contains exact old/new fingerprints. Examine the changed
official passage, distinguish dates, identify the affected traveler, and confirm
that replacement text is correct. For a confirmed change, append an editorial
record to visa_transitions.json:
country, source, before, after, affected, summary, heading, url,
announced (or null), effective (or null), replacements (claim ID to
language-text map), reviewed (ISO date). URL must be the exact configured source
or its fragment. The next successful matching check applies the replacements
and emits exactly one notice. Future-dated changes are displayed separately
from the current rule until effective. Unknown edits stay in review. The
initial narrow automatic classifier confirms an isolated UK six-month
Standard Visitor fee change only when all other normalized content is unchanged
and the old amount matches the guide in every available language. The actual
announcement/effective dates remain unknown when the official source does not
establish them. The first successful fetch with a conflicting fee is flagged
for review without inventing a historical event. Do not auto-approve guesses
or accept publisher obligations.
Any new source requires checking access/reuse terms, authority and anchor.

## Rollout criteria

Run targeted tests, build, verify production deployment, agreement, navigation,
locale persistence, guide links, Atom and successful scheduled fetches. Coverage
counts must distinguish editorially verified, monitored successfully, pending and
failed. The initial phase has no confirmed historical changes and no test notice
in production. Remaining work: all destination guides, remaining guide translations,
more targeted source extraction (including PDFs and structured official amendments),
and confirmation of real scheduled production checks.

## Follow-up 2026-12-09

Production smoke run 48195125920 verified guest navigation and locale persistence; 13/15 source checks succeeded, while two legacy /en/ Hong Kong URLs served non-document content. Replaced those with directly verified /eng/ official sources under new IDs (no artificial change events). The Vietnam guide uses the March 2026 consolidated immigration law and Decree 393/2026/NĐ-CP (effective December 5, 2026); its sources are new baselines, not historical feed announcements. Confirm actual production reachability of the PDF and e-visa sources before claiming monitoring success. The source registry may retain retired HK source rows in persistent storage, but the directory counts only active sources.

## Oceania coverage and source recovery — 2026-12-09

Added New Zealand and Australia with seven source-linked English/Vietnamese topics each (mainland jurisdiction, not separate territories). NZ INZ/MBIE content is attributed under CC BY 3.0 NZ; Australian Home Affairs content under CC BY 3.0 AU. Government sources are paraphrased; attribution does not imply endorsement. Current verified editorial count: 5/250. Singapore ICA/MOM commercial reuse restrictions require separate review; no agreement, paid service or permission request has been accepted. Canada and other territories are pending.

Production after PR #127: 19/21 active sources checked successfully (GB 8/8, HK 7/7, VN 4/6); both Hong Kong replacements established baselines. Vietnam exemption and e-visa landing-page validation failed. Retire those two source IDs, use a narrowly reviewed CMS extraction profile for the official exemption list, the Immigration Department's informational page and the Ministry of Public Security's fee procedure; keep the current evisa.gov.vn application checker. New IDs prevent replacement baselines from generating false historical events. NZ/AU monitoring has not yet been demonstrated; dynamic official pages may require a lawful authoritative alternative. The unchanged conservative approval policy applies to every new source.

## Branch-first release gate — 2026-12-09

All visa changes belong on a dedicated feature branch. The candidate must pass the frontend build, visa and visitor-agreement tests, a browser exercise against its own isolated local application, and any other applicable regression workflow before merging into main. Never push untested visa changes directly to main. Do not weaken assertions or disable notifications to make a failure disappear. The post-deployment browser smoke uses the same applicant-path exercise, verifies that the expected content edition is deployed, and separately reports the real monitoring state. Missing attempts, malformed status records and applicant-path failures remain test failures. A reported upstream access denial or failed source is a coverage deficiency, not an assertion that the application itself is broken or that monitoring is healthy.

Australia's nine Home Affairs source checks were denied HTTP 403 on 2026-12-09. Those URLs remain in the verified guide, but are marked manual-only and excluded from unattended requests until a permitted authoritative source or explicit access approval is reviewed. Preserve the old checks and timestamps, do not bypass the restriction, and do not count manual-only sources as successfully monitored. VN exemption-list validation and fee-authority connectivity remain unresolved; their failure status and normal backoff are retained.

## Permanent workstream and provenance — 2026-12-09

Stable ID: `jobboard-visa-directory-2026-12-09`. Repository: `CodeDiggs/jobboard`. Permanent branch: `feature/visa-directory` (original pilot branch; do not replace, delete or force-push). The owner is John Giles; this conversation owns the Visa Directory, official-source research, monitor, public feed and tests. Publisher outreach and general translation streams are outside this assignment.

The single canonical append-only [provenance ledger](visa-provenance.jsonl) is maintained on this branch. Each JSONL record carries all 12 required provenance fields, event and record dates, supporting immutable references, origin confidence, and adoption/evidence distinctions. Historical source evidence and unresolved findings are retained. Never change existing rows: append a linked correction or verification. Use UNKNOWN for missing attribution; authorization is not technical authorship and automation is a trigger. Work on this branch, run all applicable tests before merging a PR, verify the specific deployment separately, and append linked results. Preserve earlier branches and PRs as historical references; do not count multiple commits as multiple discoveries. The operational notes above are historical; use the latest provenance entries for current status.

## North America and Australian legal correction — 2026-12-09

Candidate adds CA and US seven-topic EN/VI guides. Canada: the primary statutory basis is the Immigration and Refugee Protection Regulations (Justice Canada), with specific IRCC procedural/fee links. The Reproduction of Federal Law Order permits federal-law reproduction; guidance here is original factual summary, not copied/adapted IRCC guidance, and no copyrighted forms or graphics are redistributed. U.S.: State Department and USCIS public-information policies were reviewed; cite their official guidance, including current nationality restrictions, B-status interview guidance, and work authorization. No access bypass or contract acceptance. Each scheduled fetch remains subject to robots.txt and content validation; reachability is not established until production checks.

Australia: Federal Register F2026L01503 (registered 13 November, commenced 28 November 2026) and explanatory statement confirm condition 8503 for new visitor applications under subclasses 600, 601 and 651, without retroactive application. Corrected both entry and job-seeking claims. Register attribution uses CC BY 4.0. All nine denied Home Affairs sources remain manual-only; three new legal sources include the version register as a candidate-change watch, not proof that every Home Affairs rule has an automated substitute. Since the amendment predates the directory's initial baseline it is an editorial correction, not a fabricated post-baseline feed item. VN exemption/fee checks remain unresolved. Production retest of PR #132 passed (run 48203232958, attempt 2, job 147963356242); 30/41 successful, 3 destinations fully monitored, 9 manual-only, 2 failed, 0 published. See append-only provenance entries 020–024 for evidence and candidate status.

## Production smoke deployment gate — 2026-12-09

The recurring HTTP 502 smoke failures occurred during overlapping Render deployments, including PR #137 attempt 1 ending before the deployment completed; attempt 2 passed. The expected immutable visa edition is now a SHA-256 fingerprint of the visa-only checked-in code/content. The public Atom response exposes it in X-Visa-Edition. Before any browser consent or applicant checks, the smoke must observe two consecutive valid, cache-busted Atom responses with the expected edition and no-store, separated by a polling interval. A bounded readiness gate tolerates 502/503/504, timeouts and older valid editions, but fails on a sustained outage, mismatching edition, invalid feed or unexpected status. Existing navigation, data and monitor assertions are unchanged. Branch CI includes seven deterministic readiness tests and the actual isolated browser journey. No notification setting changed. Later interruptions after readiness remain possible, and genuine failures remain visible.

US source recovery: PR #137 production report recorded ten State Department 403 responses and two USCIS 302 responses. Keep ten denied source URLs as manual-only, preserve historical observations, do not bypass access controls. The two USCIS redirects require explicit target verification before changes. Added the independently published Government Publishing Office HTML text of Proclamation 10998 (90 FR 59717–59729), with public-domain attribution and exact content anchors. This is a fixed published instrument, not a watch of all subsequent enactments. The eCFR access notice directs automated consumers to its official APIs; future adapter research must use those APIs rather than circumvent its restricted HTML routes. New legal source reachability not verified until live baseline. No substantive new change notice is asserted.

## Japan, Ireland and Vietnam source reinforcement — 2026-12-09

Candidate adds seven-topic EN/VI guides for Japan and Ireland, with explicit nationality/entry, work permission, fee and employer distinctions. Japan MOFA and ISA Public Data License reviewed; Japanese-language legal guidance monitored with Japanese anchors. The revised MOFA fees effective for applications accepted July 1, 2026 are JPY 15,000 single and 30,000 multiple, not pre-July amounts. Transit application procedures vary by mission; the Australian mission's updated source is clearly identified. Irish summaries use public factual guidance and attribution to ISD and DETE; DETE PSI reuse and the national PSI framework reviewed. The separate Irish Immigration Account portal is not linked, accessed for account services or automated, and its terms are not assumed to license unrelated public sites. The ISD public page refers to Highly Skilled Job Interview Authorisation; detailed current application procedure remains unresolved, so the guide directs applicants to the authority rather than asserting a general interview right. New content uses original summaries, not copied forms or graphics. No paid contract or permission assumption for future retrieval.

Vietnam: retained previous two failed sources as honest failure records. Added public Government news summaries of Resolution 44/NQ-CP and 229/NQ-CP with substantive exemption anchors and the official Gazette's Circular 28/2026 and 81/2026 document entries. The gazette entries track official metadata, not the full fee tables; previously visually verified signed instruments support the amounts. These additions are complementary monitoring, not full recovery of the failed sites. The earlier fees and legal changes predate new baseline checks; no fabricated feed notice. US redirect and denied source limitations remain outstanding. Candidate totals: 9 guides, 63 guidance sections, 92 sources, 19 manual-only; production coverage must be checked separately.

## Germany and official-source recovery — 2026-12-09

Candidate adds Germany's seven EN/VI topics using German federal statutes and dated EU legislative consolidations, not copied restricted government guidance. Gesetze im Internet expressly permits deep links and supplies legal data for automated processing; EUR-Lex permits reuse of legal documents with attribution. The two EUR-Lex HTML consolidation URLs showed a bot challenge during web review and are manual-only pending a permitted document interface; current German nationality and route checkers are links for applicants, not automated sources. The Make it in Germany editorial site restricts use of its articles; do not republish those articles or automate that site in this candidate. Germany's EUR 50,700 and 45,934.20 Blue Card thresholds derive from the §18g formula and the EUR 101,400 annual ceiling in the 2026 regulation; amounts are explicitly year-specific, future year verification still required. German consolidated texts are not the promulgated official edition. The opportunity card, business exceptions, employer authorization duties and study rules are distinguished from ordinary visitor status.

Recovered source candidates: canonical baochinhphu.vn URLs were actually opened for the same Vietnamese resolutions previously served by failing TLS subdomains; replace only those source profiles with new IDs. Original vn-exemptions-v2 passed a later scheduled check (07:53:05 UTC), preserve its baseline. No TLS verification disabled. JP eight denied ministry/embassy URLs are manual-only; retire the failed obsolete graduate URL and cite the already monitored ISA FAQ Q44–46, which explicitly supports the graduate claim. Preserve historical observations in persistent state and provenance. Ireland four failed profiles now use body scope with multiple verified substantive markers from the exact public pages; new IDs distinguish extraction changes from legal changes. No existing successful baseline is silently reset and no source is promoted based on a fixture. New broad body scope may flag irrelevant page changes; ambiguous diffs still need review. US redirect recovery remains unresolved. Candidate totals: 10 guides, 70 claims, 106 registered sources, 29 manual-only. Production fetches and complete checks pending.

## Netherlands, Vietnam fee source and recurring change integrity — 2026-12-09

Candidate adds the Netherlands (European jurisdiction only) with seven EN/VI topics. IND Proclaimer explicitly permits reuse with source credit; NetherlandsWorldwide and Government.nl declare CC0 with material-specific exclusions. Use original factual summaries, source credit and links; do not copy restricted photos/forms or use login portals. Source profiles use substantive markers and retain normal robots/TLS/backoff checks. 2026 orientation year, student work, employer sponsor, income and fee distinctions were checked against IND; the 2026 amounts page does not yet list 2027. The IND transit fee and NetherlandsWorldwide mission tariff differ, so avoid asserting a universal transit amount and direct travelers to their responsible mission. The new Vietnamese government article reproduces the fee schedule's substantive foreign-visa rows; replace the persistently unreachable MPS procedure profile only for the fee claim, keep the already-working e-visa information and fee gazette entries. Historical failures retained, fresh ID establishes a new baseline. No source promoted without runtime check.

The prior notice ID used only country/source/before/after hashes. A genuine confirmed A→B, B→A, A→B sequence could therefore advance the monitor baseline without updating the displayed guide on its third event. Preserve first-edge IDs and add a predecessor-bound occurrence ID for later repeated edges. A repeated editor-approved edge must include a `previous_event` equal to the last accepted event ID (visible in review logs); a stale approval for the same hashes is not enough. A narrowly confirmed GB automatic fee recurrence remains eligible only after all existing fee/context checks pass. Legacy GB predecessor can be recovered from the matching last claim event; if no reliable predecessor is known or an ID collides, queue for review instead of silently advancing. Retest after disk reload and ensure unchanged checks do not duplicate events. Fixtures are never published in production. Broader substantive-change classification and independent legal review remain incomplete.

## Sweden and Dutch source recovery — 2026-12-10

Candidate adds seven EN/VI Swedish topics, preserving June 2026 salary and study reforms, graduate/qualified job-search exceptions, employer duties and fee categories. Migrationsverket permits attributed text use, disclaims responsibility for edits, and restricts images, logo and framing; use original summaries and plain links only, no new contract or indemnity. EU-owned Commission guidance has CC BY 4.0 attribution. 90% and reduced 75% thresholds use the application-date median, and the old-permit renewal transition ended December 1. Bachelor/master study grants from June 11 normally limit semester work to 15 hours with specific exceptions; earlier permits retain prior conditions until extension. Five Dutch pages were reopened and substantive passages confirmed; new body/keep_forms profiles use multiple required anchors and new IDs, preserving failed history. Actual production DOM not retrieved; extraction hypothesis and live recovery remain unverified. Daily GB/HK unchanged logs show ongoing monitoring. Candidate totals 12 guides, 84 claims, 132 sources, 29 manual-only. US redirects, denied sources and France licensed bulk-data acquisition remain unresolved.

## Successor review and Schiphol validation — 2026-12-11

The permanent branch was preserved and synchronized with main after checking the branch-only ledger additions and that main contained the exact earlier 65-record prefix. See VISA-20261211-069. The official Schiphol guidance still links airport-transit visa status to the prohibition on crossing passport control, and separately identifies baggage collection and onward Schengen transfers as reasons to leave the airside zone. Five retained December 10 production checks of nl-transit-body reported missing passage validation, not a regulatory change. The exact production response body was unavailable; stripping a heading is a hypothesis, not a proven cause. The candidate nl-transit-rule-body requires the complete visa-specific passport-control prohibition plus both itinerary conditions, replacing the less substantive UI heading requirement. The new ID retains old observations and starts a fresh baseline rather than publishing a synthetic change. HTML extraction failures now report anchor vs required-marker indexes vs insufficient text, without dumping retrieved content or relaxing verification. A synthetic CMS fixture exercises removed headings, missing conditions, reversed permission and historical failure retention. Candidate tests and production reachability remain separate verification steps. No changes to guide claims, access rules, scheduling, or publication approval. Billing release coordination remains with Reliability; do not deploy an untested or uncoordinated visa candidate.

## December 11 targeted source review and pre-existing legal corrections

See VISA-20261211-084–086. The Dutch transit recovery is production-verified in #211; the six outstanding successful-but-review observations are distinct. The Dutch 2026 consular page still lists EUR 90 for adult Schengen and transit applications in Vietnam; Canada's section 183 six-month rule and section 187 international-business/labour-market conditions are still supported by the current official text. A whole-document fingerprint cannot establish whether the change was cosmetic, and the historical raw passages are unavailable. Retain all six pending hashes and do not manufacture cosmetic approvals. The Canadian official bulk XML repository supplied an actual IRPR record (October 29 current-date, October 23 amendment; immutable commit 855cdfc65207a6906c414e09a77d7f93267c5356), older than the live November 29/November 3 metadata; do not activate the older consolidation as current law. The signed 325/NQ-CP scan is visually verified, with accompanying government HTML as a new monitored candidate and primary PDF as manual citation. Australia: F2026L01347's operative commencement table says October 2 (registration October 1), F2026L01607 November 28, and F2026L01690 December 5. Updated existing EN/VI study, fees and job-search claims with narrow conditions and dates, preserving older guidance and visitor condition 8503. Vietnam: added geographically and operationally restricted group-tour pilot, not general work/entry authorization. These four instruments predate the directory's initial baselines; these are editorial additions, not synthetic post-baseline notices. Candidate totals 12 guides, 84 claims, 137 registered sources (30 manual, 107 automatic). Production retrieval and exact-head regressions pending. Existing failed/manual/queued source observations remain intact. The independently executed PostgreSQL component harness passed twice (IJB-SRE-0027); no production storage change authorized or implemented.

## Finland editorial candidate — 2026-12-11

Seven mainland Finland topics in English and Vietnamese; Åland remains separately pending. Aliens Act 301/2004, student/researcher Act 719/2018, salary decree 860/2024, fee decree 1336/2025 and EU Visa Code support original factual summaries. Finlex FAQ explicitly permits use; open data CC BY 4.0; Copyright Act 404/1961 § 9 excludes statutes and regulations. Migri and the foreign ministry reserve rights in their website content; retain those manual links, no automated reuse assumed. Direct Finlex statute HTML exposed only a navigation shell and attempted open-data payloads were unavailable in this environment. Keep statutory HTML citations manual; use directly opened original 2026 fee decree PDF and the existing tested EU Schengen page as two automatic candidates subject to robots and validation. The PDF expires December 31; monitoring a static law cannot detect its successor. EU Finland portal pages dated April 2025 are stale (25 vs 30 hours, EUR 560 vs EUR 800, one vs two years job seeking, old fees); do not use them as current national rules. Manual status now accurately means manual verification is required in all ten locales, with explicit source-level reason displayed in English. Prior source statuses preserved. Candidate totals: 13 guides, 91 topics, 151 sources (109 automatic, 42 manual). CI and production retrieval not yet verified. Marketplace billing has release priority.
