# Pass 36: unreleased work behind the release card, and the program-text check

Stream: jobboard-methodology. Records IJB-METHOD-0200 to 0202, submission 0203.
Observed: main 8983418 (unchanged since 2026-12-23 20:31Z); 37 open PRs; project files read 2026-12-24 01:0x UTC. Written from 01:29 UTC.
Evidence labels: D direct, A my calculation, I inference.

## 1. Inventory

Method (D/A):

- Open PRs come from the GitHub API, each with its head, base and changed files.
- Patch files are every *.patch or *.diff under project files changed since 2026-12-23 12:00Z: 17 files, holding 14 distinct changes. The Visa 206, 207 and combined files are one change; the two job-board accessibility files are one change in two versions.
- Each patch was applied with `git am --3way` to the base its name or owner gives.
- Each stream's tip (its PR stack plus patches) was merge-tested with `git merge-tree` against every open PR outside its stack, and against the other tips.

### By stream

Owner is read from the branch name and thread (I).

| Stream | Open PRs (base chain) | Patch files | Applies to its base? |
|---|---|---|---|
| Translation | #350 <- #352 <- #353 <- #358 <- #361 <- #384; #383 on main | 01-08 on #361 ac6607b | Yes, all 8 in order (D) |
| FAQ | #348 <- #355 <- #359 <- #363 <- #375 <- #378 <- #382 | faq-next on #382 f5e2464; job-board accessibility on main, and a version after #379 | Yes (D) |
| Visa | #368 <- #370 <- #373 <- #377 <- #381; #371 on main | 206+207 on #381 0da3787 (207 fixes records 196-198) | Yes (D) |
| Marketplace | #351 <- #356 <- #360 <- #362; #374, #379, #380 on main | none | n/a |
| Publisher | #367, #376 on main | Headcount board title on main; EDPB on #376 f568c63 | Yes (D) |
| Reliability | #304 (opened Dec 16), #318, #325, #349, #354, #357, #364 on main | off-site backup on main | Yes (D) |
| Growth (thread resolved) | #247 (opened Dec 11, not a draft) | none | n/a |

### Where they clash (D)

- **Open PRs against each other.** 12 pairs conflict:
  - 9 are within Marketplace: #374 and #380 against its own stack, on the 9 catalogs and its register.
  - #374 against #325 (backend/render_gunicorn.py).
  - #374 against #304 (docs/site-reliability/rehearse_checkout_overlap.py).
  - #354 against #325 (backend/utils/listing_translation.py).
- **The Translation stack itself merges cleanly with main.** Patch 01 does too. But from patch 02 onward, the tip conflicts with main in all 9 catalogs. With 02-08 applied, the tip conflicts with 19 open PRs outside its stack and with 5 of the 6 other stream tips (not FAQ).
- **Other stream tips.** Visa, FAQ, accessibility, Headcount, EDPB and backup conflict only with #304 (one file), and the accessibility patch also conflicts with #379 (LocaleProvider.tsx). The owner has already prepared an accessibility version for after #379.
- **Cause.** In the 7 pairs I examined, all 63 catalog conflict hunks sit at the end of the file (A). Every change that adds catalog keys appends them in the same place.
- **Overlaps inside Translation.**
  - Patch 05 carries the Malay fixed-term fix that is also #383.
  - Patch 07 touches the same two files as #384 and no longer applies on top of it.
  - Patch 06 contains 3 compiled files (backend/routes/__pycache__/*.pyc).

### Most likely to rot or clash (I, ranked)

1. **Translation patches 01-08.**
   - They sit on a 6-PR base chain.
   - They already conflict with main from 02.
   - They duplicate #383 and #384 in part.
   - They carry compiled files.
   - Every other catalog change moves their conflict point.
2. **#304 and #247.** These are the oldest open PRs, 8 and 13 days old. #304 conflicts with every stream tip on one file.
3. **#325 and #354.** These are the translation-service options. Their card was withdrawn on Dec 23 at 19:16Z. They conflict with each other, and #325 also conflicts with #374.
4. **Marketplace #374 and #380 against their own stack.** These are catalog and register conflicts within one stream.
5. **The accessibility patch.** Which version applies depends on the site-name decision (#379).

Low risk: Visa 206+207, FAQ faq-next, Headcount, EDPB and backup. Each applies cleanly to its base and touches no catalog.

### Proposed order once the card is answered (I)

1. **#383**, the live Malay error. It conflicts with no open PR (D).
2. **Main-based patches that overlap nothing:** Headcount title, then off-site backup (once John picks a location; it stays off without keys). Then EDPB, with or after #376.
3. **Fold into the stream's one open PR, since they apply now:** Visa 206+207 into #381, and faq-next into #382.
4. **Marketplace in stack order:** #351, #356, #360, #362, then #374 and #380, with the owner resolving the catalog ends once. #379 goes in only if John picks iJobBoard, followed by the matching accessibility patch version.
5. **Translation last of everything that touches the catalogs.**
   - Rebase the stack on main once, after step 4.
   - Drop what #383 and #384 already carry.
   - Remove the compiled files.
   - Open 01-08 as one or two PRs.
6. **Close or park:**
   - #325 and #354, unless John reopens that option;
   - #304 and #247, to be asked of their owners;
   - #318, on its own card.

Process point (I): catalog keys added in a fixed sorted position, or merged by a step that combines new keys, would remove the conflict class behind most of these clashes. Until then, every PR that touches a catalog should go into one batch per release, so the ends get resolved once.

## 2. Program-text check, run on local copies

Method (D):

- Flask test client on a local worktree, with outbound network pointed at a closed local port. No live site requests.
- Every GET route with no argument, plus each argument value the data provides (FAQ items, visa guide codes), in all 10 languages: en, cs, de, es, fr, ms, vi, ja, zh-Hans, zh-Hant.
- On branches that have FAQ search, POST /faq/search with 5 queries per language.
- Scripts and styles are removed. Visible text and the title, aria-label, alt, placeholder, content, value, href and lang attributes are scanned for: built-in method, bound method, method-wrapper, object at 0x, <function, {{, }}, {%, %}, jinja2, Undefined, Traceback, dict_keys/items/values. A text node or attribute that is exactly None, True, False, [] or {} also counts.

Results (A):

- **Control.** The scan was first run on #382's parent of the fix (98ae424). It reports 50 hits: "<built-in method clear of dict object at 0x...>" on the search results page, 10 languages x 5 queries. So the rule finds the known fault.
- **main 8983418.** 78 routes, 780 requests, 540 HTML pages: 0 hits.
- **All 37 open PR heads and the 7 stream tips with patches applied.** 44 refs, 31,980 requests, 21,470 HTML pages: 0 hits.

Scope (D):

- This covers server-rendered pages only: FAQ, visa directory, terms, privacy, agreement and the publisher boards.
- The React job board is not covered. It needs a browser run.
- Pages whose routes fetch from outside hosts rendered with the fetch refused.

Proposal (I): keep this as a test that runs per release on the queued set. It took about 7 s per ref here.

## 3. The #318 card

Message cmsg_01G3x85fiF9vJS7WUetB1o1cQ62qdNKX6GNukvhERePHsq: an ask_decision in the project chat, not in a thread.

- Posted 2026-12-23 10:50:52Z.
- No decide event.
- It sits on the project chat page covering 00:58:12Z to 11:03:25Z. Pages are served oldest first, so reading back from the newest stops before it unless you page from the start.
- Given to the coordinator at 01:2x UTC.
