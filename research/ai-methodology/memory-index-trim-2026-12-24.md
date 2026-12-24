# Pass 41: shortening the shared memory index, 2026-12-24

Stream jobboard-methodology. Researcher: the AI platform (N-01), successor conversation. Observed main 12f5f5e.

## Task

The coordinator relayed this at 19:39:04Z: the project memory index had reached its size limit, so new sessions might not load all of it. The task was to shorten it to about 9 KB without losing anything that matters.

The coordinator set these conditions:
- save the old text first;
- keep every line of John's standing instructions, with their message ids;
- keep the push rule, the open items that wait on John with their card ids, and the current release state;
- move history to the stream files;
- where two lines disagree, keep the newer one, after checking it.

## Measurements (D)

- **Before:** 16,221 bytes (memory version 42ad2cc99f1a). The full copy is in the project file methodology/memory-index-before-2026-12-24.md.
- **After:** 9,397 bytes (version 73185c3f1a00).
- **Section sizes before:**
  - "Release state (Dec 23)": about 4.0 KB, of which two lines were marked "history".
  - "Waiting on John": about 5.4 KB in 17 lines.
  - "Memory and translation": about 1.5 KB.
  - "John's standing instructions": about 4.3 KB.

## Lines that disagreed with the record (checked against threads, cards and GitHub)

1. **"Open cards (Dec 23): 21-update release and site name".** Both were answered at 03:20Z Dec 24 (decide events in the Reliability and Marketplace threads).
2. **"Card ids (as of 23:19Z)" listed six cards as open.** The FAQ answers card was answered at 03:28Z. The World Bank and Western Cape cards were answered at 03:28Z, and Publisher's memory records the emails as sent at 03:29Z. Three remain open: the paid translation test, the off-site backup location and employer age. I found no decide event for these in their threads' last 40 messages, and the older index lines call them not yet shown or still to ask. This is an inference (I), not a full scan.
3. **"#318 is NOT approved ... put it on the next release card".** #318 merged at 03:43Z on John's tap.
4. **"Next 14 PRs: card posted 19:16Z, still unanswered".** That card was withdrawn and replaced by the 21-update card, which was released.
5. **"Set after the 21 also holds #382 (f5e2464)".** The head is now 718f787. **"#384 (12438e2)"** is now 75cf773.
6. **"Memory climbs again: 345 MB at 01:15Z ... 14-21 MB/h".** This is stale. The coordinator's reading at 19:38Z was 363 to 366 MB, nearly flat, after the 03:25Z restart.
7. **"Coordinator's choice since 02:32Z: runs every 2 hours".** Superseded by the 4-hour pace at 03:31Z.
8. **"Visa open point: has ETIAS started?"** Answered: not started (Visa, #381).
9. **"Still to ask him: an off-site backup copy".** The card was posted at 23:17Z Dec 23 and is still open.

## What was removed or moved

- **Release history from Dec 23 (main 8983418, the 14-PR card, the set-after list):** site-reliability.md already holds it.
- **The pass 36 and pass 37 release plans:** methodology-research.md holds them. Both are superseded by the 11-PR next release and the release-after list.
- **OOM and memory-read history, #324/#325/#354 and the translation model card:** site-reliability.md holds these. A one-line pointer stays in the index.
- **Work in Belize, employer emails and the Falklands text:** publisher-operations.md and marketplace-billing.md hold these. A one-line outreach list stays in the index.
- **The Netherlands 2027 fees and the Jan 1 check:** visa-directory.md holds these. A one-line Jan 1 note stays in the index.
- **The "every 2 hours" and "one open PR per stream" rules:** superseded by the 4-hour pace and one task per thread. Dropped.

## Kept

- **John's standing instructions:** every line, with all four message ids, and the push rule in full. One container note was added (the Chromium path).
- **Shortened lines (wording only, nothing lost):**
  - The first line no longer calls the hourly pace "the coordinator's choice". It now says each run re-schedules the next, every 4 hours.
  - The #318 line keeps its outcome and the three audit emails. It now names #388 instead of "Reliability is preparing a change".
- **Working practice:** condensed from 7 lines to 6. The card rule and the merged-PR check are kept.

## Evidence labels

- **D (direct):** byte counts, the decide events read, main's SHA, and whether #384 is merged.
- **R (participant report):** memory readings (coordinator) and the email sends (Publisher's memory).
- **I (inference):** that the three cards are still open.
