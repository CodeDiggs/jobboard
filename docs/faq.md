# FAQ and applicant guidance

Owner: John Giles. Stream: `jobboard-faq-applicant-guidance`. Branch: `feature/faq-page`. Initial implementation: IJB-FAQ-0002, December 15, 2026 ICT.

## Design and evidence boundaries

- `/faq` is public informational content, without an account or a visitor receipt, analogous to `/terms`. It serves no listings, personal data or API access, and does not change visitor agreement enforcement for the board, visa directory, accounts or applications. Coordinator/legal-policy confirmation of this access decision is required before release.
- The FAQ uses native disclosures, keyboard focus, shared theme tokens and system-only appearance, with no JavaScript or theme choice. The light token block mirrors palette.css; review it if the shared palette changes. The navigation links are added to the existing React header/footer. No other account or billing behavior is changed.
- 42 questions in six categories, with full drafts in all ten supported reading languages: English, Vietnamese, Spanish, French, German, Czech, Malay, Japanese, Simplified Chinese and Traditional Chinese. All ten navigation labels are localized. No current content locale uses a fallback; explicit fallback handling remains available for future locales. Translation Audit must review terminology and accuracy; draft coverage is not approval.
- The FAQ links only to the board, maintained visa directory and updates, account/employer areas, current Terms of Use and the existing support address. It does not reproduce country-specific immigration rules or static employer pricing.

## Source review before release

| Subject | Source at base 65f4b7e1 | Pending source-owner confirmation |
| --- | --- | --- |
| Sources, availability, deadlines | App.tsx country filter, publisher collections, visitor terms, docs/source-coverage.md | Publisher Operations: coverage and update descriptions, route distinctions |
| Applications and privacy | JobModal.tsx, ApplicantAccount.tsx, docs/marketplace.md, visitor terms | Marketplace: current deployed features, privacy and free applicant / paid employer separation |
| Immigration | docs/visa-directory.md, routes/visa_directory.py, visitor terms | Visa Directory: general guidance, eligibility and authoritative sources |
| Safety and terms | backend/data/visitor_terms/2026-12-08/en.json | Coordinator: informational access, legal boundary; no changes to terms |
| Theme, navigation, translations | palette.css, existing site_language.py, App.tsx, TopNav.tsx | Growth, Translation Audit and Marketplace appearance change integration |
| Release | #160, #177, #199, coordinator register 0078 | Reliability: CI, browser and deployment recovery; coordinator: exclusive release window |

## Release checklist

- [ ] Source-owner reviews and translation coverage approved; verify FAQ links on the exact candidate.
- [ ] FAQ unit and isolated hosted browser checks pass, including guest and signed-in, keyboard, mobile/desktop, language, appearance and agreement protections.
- [ ] Existing marketplace, visitor agreement, translation and visa workflows pass on the exact candidate and actual current main integration.
- [ ] Coordinator grants eligible release window after billing priority/recovery; no manual deployment.
- [ ] Verify live revision, production links and guest/signed-in journeys; coordinate recovery and record evidence before returning the window.

No production deployment or worker approval claimed by the initial implementation.

## First regression and corrective candidate (IJB-FAQ-0004)

At head 5826eacab5fe4217b58c99f166013b57c7d96663, Marketplace, Translation and Visa Directory workflows passed. FAQ run 49447495307 failed in the unit tests (job 152212341098): Flask's render_template invoked the unused Flask-Login context processor, which raised Missing user_loader or request_loader. The browser step did not execute. Use the explicit Jinja rendering pattern already used by the Visa Directory rather than alter authentication. Also correct the template's dictionary items lookup, distinguish public FAQ reading from terms-gated job browsing, add Spanish and French draft text, and expand language fixtures. No corrected-head pass claimed before rerun.

## Passing regression baseline and additional locale drafts (IJB-FAQ-0005)

At exact head 79555e80c043d8baa74ed0191cda2913dcd3a6ed, FAQ (49448576278, job 152216034597), Marketplace (49448576317), Visa (49448576330) and Translation (49448576384) passed. FAQ logs confirm three unit tests and the hosted browser exercise ran successfully. This includes anonymous and signed-in navigation, native keyboard disclosures, both appearance modes, terms gating and tested locale switches. A ResourceWarning for the CSS response fixture was also observed; close the response using a context manager. No production check or worker approval established. The next candidate adds German, Czech and Malay drafts, stronger checks of every rendered question and locale, and tests all supported language selections with three explicit remaining fallbacks. Rerun the full applicable regression suite on the new head.

## Complete draft locale coverage (IJB-FAQ-0006)

Added Japanese and separately worded Simplified and Traditional Chinese drafts for every question and answer. Clarified Czech application withdrawal terminology and German work authorization terminology. Assert all current language choices have full draft content and update hosted browser cases for East Asian locale navigation, disclosures, layout and language attributes. The preceding seven-locale commit 79223f792333a1c5eed1f443538aa552e8a3ed5d had four CI runs in progress when observed. The earlier four-locale head 79555e8 remains the last confirmed passing baseline at preparation. Full semantic review, current production feature confirmation and release eligibility remain pending. No release or account/billing/terms change authorized.

## First-pass review adoption (IJB-FAQ-0007)

At head 684a258eaac0c201549d02508cdb41114341eda7, all four regression workflows completed successfully: FAQ 49463588539 (job 152266433624, unit and browser steps executed), Marketplace 49463588585, Visa 49463588529, Translation 49463588544. Translation Audit completed first-pass review of 378 non-English pairs and 42 English references; see IJB-TR-0145, corrected count IJB-TR-0146, and IJB-TR-0147 ([initial review](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7723732613), [count correction](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7723737955), [remaining review](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7723848018)). Changes requested, not approval. New content adjusts 102 distinct locale/question pairs across 31 question IDs; 42 × 10 coverage preserved.

| Review group | Adopted adjustments |
| --- | --- |
| 0145 items 1–3 | VI: CV vs application, consent, withdrawal, independent verification, generic work eligibility, references, terms and disclaimer; all locales: applicant independently verifies employer before availability/sponsorship inquiries |
| 0145 items 4–7 | DE: broad authorization and sponsorship mention rather than promise; CS: future authorization not guaranteed; ES/FR: distinguish available direct application feature from acceptance; FR: visa/housing assistance not necessarily financial; Chinese: existing legal work qualification vs specific permit |
| 0145 item 8 | VI/MS/FR/CS: employer advertising rather than placement of workers; VI: refresh and recruiter fees |
| 0147 salary | Ten locales distinguish hourly/daily/weekly/monthly/annual quoted rate basis from payment schedule; Chinese distinguish deductions from take-home amount |
| 0147 family/documents/contract | DE/ES/Chinese dependent authorization; Czech proof of language skills; Japanese notice periods |
| 0147 employer verification/report | Ten locales explicit independent verification before contacting employers or following up; both Chinese variants refer to recruitment messages, not just formal job offers; ten locales report suspected financial fraud or identity theft without requiring actual loss |
| 0147 Malay and UI | MS source provider vs employer, portal terminology, travel, private insurance; both Chinese visa headings, German/Malay visa-rule updates, Vietnamese disclaimer |

Re-review requested for the revised exact head. No independent factual, legal or native-speaker signoff, release approval or production adoption inferred. Code routes, account/billing behavior and terms remain unchanged.

## Release evidence and system-only appearance hardening (IJB-FAQ-0009–0011)

At exact head b085e8841d048249b73445285cb3318dda13c892, all four revised-language regression workflows passed: FAQ 49469982180 (job 152287606972), Marketplace 49469982220, Visa 49469982017 and Translation 49469981995. [Source-level factual review crosswalk](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7724686983) and [14-assertion static queued-release compatibility rehearsal](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7724885681) are now linked to canonical entries 0009 and 0010. These do not establish source-owner approval or actual combined-runtime testing.

The Marketplace candidate #298 adds a shared `:root:not([data-theme])` system-light fallback. Match that specificity in FAQ's own complete light token block. This preserves the FAQ's current intended light palette and eliminates the identified higher-specificity partial override when that shared stylesheet is adopted, while leaving all other pages and the no-script CSP unchanged. New test cases check actual computed tokens in both schemes, live system preference changes, legacy and account-scoped saved appearance values remaining untouched, no API requests while reading, and native disclosure/language functionality with scripts disabled. The unit parser also checks the absence of scripts, inline event handlers and non-language forms. New-head test outcomes are pending at preparation.

FAQ content blob `816165933775caea1381479d43ca17e933d10d2a` is unchanged by this correction; all 420 previously reviewed localized pairs remain identical. No new wording, protected-route policy, account, billing, source or deployment change. Re-review of the content and source-owner confirmations remain outstanding; integration with actual preceding releases and fresh CI still required.
