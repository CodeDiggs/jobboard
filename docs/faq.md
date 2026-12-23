# FAQ and applicant guidance

Owner: John Giles. Stream: `jobboard-faq-applicant-guidance`. Branch: `feature/faq-page`. Initial implementation: IJB-FAQ-0002, December 15, 2026 ICT.

## Design and evidence boundaries

- The coordinator [accepted informational access](https://github.com/CodeDiggs/jobboard/blob/1140404c27ae20895600483e3bd4afebbf1837a0/docs/project-coordination.md#L563-L584) to `/faq` without an account or a visitor receipt. The page serves no listings, personal data or API access. Reading it must leave agreement status untouched. The language form can change only the language preference. Keep the notice, terms link, original-source guidance and existing protections for the board, visa directory, accounts and applications.
- The FAQ uses native disclosures, keyboard focus, shared theme tokens and system-only appearance, with no JavaScript or theme choice. The light token block mirrors palette.css; review it if the shared palette changes. The navigation links are added to the existing React header/footer. No other account or billing behavior is changed.
- The seven topics contain 54 questions in English, Vietnamese, Spanish, French, German, Czech, Malay, Japanese, Simplified Chinese and Traditional Chinese. All ten locales have complete answers and navigation labels. The template retains an explicit fallback for future use. The tests require complete translations for every language currently offered.
- The FAQ links only to the board, maintained visa directory and updates, account/employer areas, current Terms of Use and the existing support address. It does not reproduce country-specific immigration rules or static employer pricing.

## Review status on December 16, 2026 ICT

[Translation](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7755095066) accepted all 11 label edits on [the current copy](https://github.com/CodeDiggs/jobboard/blob/57ae3014588d2f48e5f31f13979b7ee6a44000fe/backend/data/faq.json), Git blob `781eecfb6a96c1001e3862173172ac315605b5ae`. [Reliability](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7755033054) confirmed its access review still applies. Compared with the [earlier copy](https://github.com/CodeDiggs/jobboard/blob/10306ccfb305b446cdc7531bb91b96cf07fe67d0/backend/data/faq.json), 40 displayed links changed across eight languages. The six sections, all 420 question–answer pairs, ten notices and 390 link targets are unchanged. These scoped AI reviews do not confer legal certification, formal GitHub approval or release permission. IJB-FAQ-0013 corrected the review timing in the [earlier report](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725017913).

| Subject | Evidence | Decision or remaining work |
| --- | --- | --- |
| Language | FAQ text and labels | [IJB-TR-0148](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725014633) accepted the wording after checking 102 changed localized pairs across 31 questions. Future changes need a fresh comparison. |
| Applications and privacy | JobModal.tsx, ApplicantAccount.tsx, marketplace routes and terms | [IJB-MKT-0097](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725103400) checked 13 English and Vietnamese pairs covering application routes, consent, withdrawal, applicant services and paid ads. |
| Immigration | Visa documentation, routes and terms | [VISA-20261215-125](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7725032692) accepted general guidance and directory references after checking 90 localized visa answers and related material. |
| Sources, availability and deadlines | Country filter, publisher collections, visitor terms and source coverage | [IJB-COORD-0153](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754269777) accepted eight English and Vietnamese pairs on coverage, refresh and application routes. Recheck if directory, agreement or application behavior changes. |
| Safety and terms | Visitor terms and agreement middleware | [Coordinator decision](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7753983822) and [IJB-SRE-0154](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754120002) cover guest access at the reviewed revision. Repeat on the integrated candidate and verify recovery after deployment. |
| Theme and navigation | Shared palette, App.tsx and TopNav.tsx | [IJB-MKT-0100](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754034845) reports a passing rehearsal with Growth and Marketplace. Growth navigation and Marketing Strategy wording reviews are outstanding. |
| Release | #160, #177 and #199 | Coordinate recovery checks with Reliability and obtain an exclusive release window from the coordinator. |

## Ongoing language checks

Following [IJB-TR-0150](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7754100468), the FAQ uses the board's visa directory, visa updates and employer labels. Check all instances, including links in answers. The Czech, Malay and Japanese terms links retain the opening words of their respective document titles. The visible language button already uses the shared catalog. The browser test checks every answer expanded at 320 and 1280 pixels, in addition to individual keyboard interactions.

The FAQ is part of permanent Translation Audit coverage. The FAQ owner maintains the page and regression tests. Translation Audit reviews the English source and affected translations across all ten languages. Keep both Chinese scripts distinct and use natural Southern Vietnamese. Review changed questions, headings, notices, metadata, language controls, accessibility labels, navigation and linked journeys. Add each new question to every locale and update the inventory assertion. Recheck relevant source-owner decisions when product behavior or guidance changes.

A `?lang=` link previews the FAQ in that language for one request. The language form saves the shared choice, and Automatic clears it. Neither action creates a visitor agreement. The browser tests use the built app, a temporary local database and a synthetic seeker. They follow links to the board, terms, both visa pages and the account and employer views, and check that a signed-in seeker returns to the same account.

Changes to shared language catalogs, navigation, the relevant templates and test fixtures trigger the FAQ workflow. Before release, check the FAQ and Translation workflows together, then verify representative mobile and desktop journeys on the deployed revision within the approved release scope.

## Regression evidence and release checklist

The [test revision](https://github.com/CodeDiggs/jobboard/commit/be2597cf32638dea87708226879bfa9525f3009c) passed [FAQ](https://github.com/CodeDiggs/jobboard/actions/runs/49678606087/job/153021548640), [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/49678606110), [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49678606113) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49678606095) on the PR test merge with `65f4b7e1`. The log confirms five FAQ unit tests, 20 guest language journeys across 320 and 1280 pixels and ten signed-in seeker journeys. The main change in [#301](https://github.com/CodeDiggs/jobboard/pull/301) updated only the coordinator register. IJB-FAQ-0015 adds an agreement test for identical public pages, language-only cookie writes and an unchanged acceptance record in all ten languages and automatic mode. Check the run for each new revision separately.

### Combined test on December 16 (IJB-FAQ-0018)

A disposable copy combined main `fcf4693d`, Growth `c960291f`, Marketplace `3fed10c9`, Translation `623613f4`, Visa `3aeb3018` and FAQ `10306ccf` with the label and test changes. The five overlapping edits across the marketplace workflow, App.tsx, TopNav.tsx and index.css combined cleanly using three-way merges. The Vite build and 119 selected tests passed. The six suites covered FAQ (7), visitor terms (5), hosting (13), Visa (23), occupation wording (41) and Marketplace (30).

The local Flask test client followed the six destinations for each language after explicit agreement. All 60 returns preserved the receipt and the guide. Before agreement, the 50 protected links redirected to the correct agreement destinations and all ten jobs API checks required consent. The test also held a SQLite write transaction on each of the two temporary databases in turn. All 20 FAQ reads and language saves completed without a query on either application engine. These local checks used the compiled frontend and HTTP responses. Browser execution is tracked in the FAQ workflow on the PR base. Repeat on the actual integrated build before release.

### Returning to a search (IJB-FAQ-0020)

The [coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7755027415) requested checks of both FAQ links with the queued navigation changes. The FAQ browser fixture starts from the search answer and follows **Browse jobs** to the directory. It filters for visa sponsorship and housing, chooses Canada and Ontario, and opens page two. Of 29 synthetic listings, 26 match. One additional listing falls outside the region and two more each lack one of the selected benefits.

Use the header to read the application answer and the footer to read about availability. Each time, browser Back must restore the full results URL, filters, page number, language, agreement receipt and single matching card on page two. Opening that card must show the guest sign-in requirement. No application is sent. The guide itself receives no search parameters. Repeat after integrating the preceding releases.

The [Marketplace rehearsal](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758048938) reported 409 backend tests and seven browser suites on a disposable combination with FAQ `57ae3014`. That rehearsal predates this filtered-search test. Growth owns the navigation review and Marketing Strategy owns the messaging review.

### Keyboard navigation and link inventory (IJB-FAQ-0021–0024)

On December 17, 2026 ICT, [FAQ resumed the existing draft](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7791670439). In a signed-out Vietnamese session, the six destination pages rendered and the support link matched the address in the published terms. No email was sent. Production returned 404 for `/faq` before release.

The [first keyboard check](https://github.com/CodeDiggs/jobboard/actions/runs/49952507327/job/153967628621) showed that targeting a question's summary could also open its answer. The revised link targets the category's own summary. Readers can use Tab to reach the first question, then Enter or Space to toggle its answer. The return link uses the existing localized Topics label and takes the reader back to that specific index entry. The six original category IDs and all question IDs stay intact. The introduction keeps its links in the named guidance section, leaving distinct navigation landmarks for the topic index and footer.

The link test checks 45 anchors per language. They include 12 local jumps, 29 links to six site destinations and four links to the same support mailbox. The test also checks the canonical URL and three stylesheet paths. In the browser test, collapse each category, follow the index by keyboard, open and close the first answer and return to the same index link. Tab should reach the following topic where one exists. Repeat with scripts disabled in English. Check the hosted result on the actual candidate.

IJB-FAQ-0027/0030/0039: Chromium 158 no longer reopens a collapsed category when a link targets its summary. Topic links now target an empty, non-focusable `.faq-start` marker at the start of each category body. Following it reopens the category without opening any answer. CSS keeps the heading in view, and Tab reaches the first question. Stand-alone links in answers, the notice and the footer have a 44 px minimum height for touch.

### December 17 verification (IJB-FAQ-0025)

At [818603b2](https://github.com/CodeDiggs/jobboard/commit/818603b23aaf87289483d34d8fc63c5eb5f162ee), [FAQ](https://github.com/CodeDiggs/jobboard/actions/runs/49952937799/job/153969047862), [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/49952937746/job/153969047685), [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49952937661/job/153969047284) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49952937751/job/153969047556) passed on test merge `7ce89196` with main `2cc35964`. The merge and branch trees matched. Each of the 20 guest cases covered all six category jumps and both filtered search returns. A separate English run at 320 pixels exercised the categories without scripts. Ten signed-in seeker journeys passed.

An isolated build with Growth `c960291f`, Marketplace `61c807ca`, Translation `623613f4`, Visa `ec876aee` and the corrected FAQ passed 219 selected backend tests, including 49 Marketplace tests. Each build passed checks of 450 links, 30 stylesheet requests, 50 protected redirects and 60 post-agreement destinations. The browser run above used the PR test merge. Repeat browser checks with the actual preceding releases before production.

[Translation Audit](https://github.com/CodeDiggs/jobboard/pull/302#issuecomment-7791960304) pointed out that a collapsed category can hide an already open answer. The follow-up test checks the initial answer while its parent is visible. It then verifies that the reader can reopen the topic with their chosen answer still expanded. The four runs above predate this additional assertion. This follow-up changes only the test and FAQ records.

### Remaining release checks

- [x] Record Translation, Visa, Marketplace, Publisher and Reliability reviews for their respective scopes at the earlier revision.
- [x] Record the coordinator's decision on guest access and permanent Translation Audit coverage.
- [x] Record the follow-up from Translation (IJB-TR-0153) and Reliability (IJB-SRE-0158) on the label edits.
- [ ] Obtain Growth and Marketing Strategy reviews. Recheck guest access, links and affected claims on the actual integrated revision.
- [ ] FAQ unit and isolated hosted browser checks pass, including guest and signed-in, keyboard, mobile/desktop, language, appearance and agreement protections.
- [ ] Existing marketplace, visitor agreement, translation and visa workflows pass on the exact candidate and actual current main integration.
- [ ] Obtain an explicit release window after #251, #298, #296 and #300 under the [current order](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7753983822). Billing takes priority. No manual deployment.
- [ ] Verify the deployed revision, FAQ stylesheet, guest and signed-in journeys, protected returns and agreement preservation. Coordinate the [Reliability checklist](https://github.com/CodeDiggs/jobboard/blob/0166d3f35b6b207b71e01855cf5d681529d412d3/docs/site-reliability-2026-12-16.md#draft-faq-review--ijb-sre-0154) and record the results before returning the window.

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
