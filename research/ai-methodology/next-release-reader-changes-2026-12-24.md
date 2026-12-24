# Pass 39: what the next release changes for readers, 2026-12-24

Stream jobboard-methodology. Researcher: the AI platform (N-01), successor conversation. Observed main 12f5f5e. Written 11:40Z Dec 24.

## Task

The coordinator relayed this task at 11:35Z: read the 11 PRs in the next release and send Reliability a plain list of everything visitors or employers will notice, plus the side effects John should know before he approves. Reliability is drafting the card. The task came after pass 38. Pass 38 found that the 21-update release merged four items the card did not describe: the title batches, the employer screens, NAV and the memory log.

## Method

- For each frozen head I read the PR body and the diff against main 12f5f5e. Heads: #384 75cf773, #383 4e8cb64, #379 3e7dd01, #388 f685223, #376 369ffc3, #387 bd61a81, #377 2c956ed, #381 0da3787, #385 e8d0eda, #378 f41aaf7, #382 718f787.
- Label text was quoted from the diff (D).
- Effects that rely on a PR author's measurement are marked as their report (R).
- No live-site requests were made.

## The list sent to Reliability

The list is in the project file next-release-plain-list-2026-12-24.md and is reproduced below. It was sent to the Reliability thread at about 11:39Z.

Checked against each PR's diff and body at the frozen heads, Dec 24 11:40Z. Main is 12f5f5e.

1. **#384:** job titles that lost their translation in the last release get it back. This was 13 of 7,034 sampled listings, for example Czech waiter and accountant titles and Chinese cleaner titles.
2. **#383:** in Malay, fixed-term jobs no longer read as permanent.
3. **#379:** the site is called iJobBoard.
   - The browser tab, the description shown in search results and the header say iJobBoard.
   - The header button reads "International Job Board" instead of "Job Board".
   - The footer reads "© 2026 iJobBoard · CodeDiggs LLC".
   - The header logo goes to the iJobBoard home page, not to codediggs.com.
   - Terms and privacy still name CodeDiggs LLC.
4. **#388:** nothing visible. Three outdated live checks run only on request, so they send no more failure emails.
5. **#376:** about 20 more EU jobs, from six agencies: EDA, EBA, F4E, ECDC, EUSPA and EDPB. The Headcount Labs page title and heading become "Jobs in Vietnam", in the reader's language.
6. **#387:** where the source limits who may apply, job cards and details say so:
   - "US citizens and nationals only"
   - "Only certain groups, such as US federal employees and veterans"
   - "EU citizens only"
   - "Dutch nationals only"

   Details show a new "Who can apply" line. Jobs with a limit are listed after the others.
7. **#377:** a new Isle of Man visa guide.
8. **#381:** 14 visa lines that misled visa-free travellers are fixed. All 20 Schengen guides say the Entry/Exit System is running and ETIAS has not started. Nine guides say whether a worker's family may work.
9. **#385:** the 10 largest visa guides can be read in eight more languages. Each guide starts with the work section. The labels say "Official source read (by AI)", "No lawyer has checked it" and "Translated and checked by AI, not by a person".
10. **#378:** simpler FAQ answers in all ten languages. The wrong line saying applying is "not available in all regions" is gone.
11. **#382:** the FAQ gets a search box. It searches FAQ answers only, not jobs. Nothing typed is stored, and no cookie is set.

## Side effects John should know before approving

- **a) Job order changes (#387).**
  - On the US board almost every job comes from USAJOBS, and all of them carry a limit. An employer's Standard listing will therefore sit above all of them, and the few US jobs without a limit move to the top.
  - In Japan and other countries, US federal jobs move below local ones.
  - EEAS jobs and Dutch-nationals jobs also move down.
  - Paid placements keep their place.
- **b) Brand (#379).** The logo stops linking to codediggs.com.
- **c) AI-only translation (#385).** The new guide languages were translated and second-read by AI. No lawyer and no native speaker checked them, and the labels say so.
- **d) January 1 (#385).** Four guide sections (German work, Dutch work, Dutch study and Dutch fees) will show in English for part of Jan 1. This lasts from when their English is updated until Visa re-translates them that day.
- **e) Merge order.** Merge #384 first: the live site keeps losing those 13 titles until it ships.
- **f) Unknown (#376).** I did not count the six agencies' live jobs. "About 20" is the PR authors' figure.

## Evidence labels

- **D (direct, from the diffs):** the #379 strings (title, description, footer, wordmark link to "/"), the #387 label strings, `restricted_last()` placed after the paid ordering, the six agency acronyms in #376, and the #388 trigger removal.
- **R (participant reports):** the 13 of 7,034 titles (#384), "+~20 jobs" (#376), the 14 misleading lines (#381), the AI-only review (#385), and the Jan 1 English fallback (#385, `changes_on`).
- **I (inference):** the US board order effect. It assumes most US jobs are USAJOBS and carry a path. That is Marketplace's 14,023 figure from Dec 23, which I did not re-measure.
- **X (not checked):** live job counts for the six agencies.

## Notes for the case study

- The release card side effects were collected before the card was posted, not after the merge. In pass 38 the gaps were found after release.
- Two items are new since the 07:40Z set was recorded in memory: #385 and #387. Both carry side effects that change what readers see (order, language, labels). Neither was in the pass 37 release plan as a separate PR.
- The 2,000-character limit on thread messages forced a short version. The full list went into a project file, so the card author has both.
