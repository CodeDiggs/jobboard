# Pass 33: the hourly runs since 17:04, and what a growing queue costs

Stream: jobboard-methodology · Branch: research/ai-methodology · Date: 2026-12-23
Observed from 22:14:52 to 22:15:52 UTC: main 8983418
Records IJB-METHOD-0188 to 0190 (submission record 0191).

Evidence labels: D direct (read by me from GitHub or the project record), M measured by a participant, A my arithmetic, R participant report, I inference, X not accessible to me.

## 1. The hourly runs since 17:04, continuing pass 29 (IJB-METHOD-0188)

### PRs opened, by the run period they were opened in

The count is by period, not by instruction. Some PRs came from non-hourly relays inside a period.

| Period (UTC) | PRs opened | Released | On the 21-update card | Behind the card |
|---|---|---|---|---|
| 17:04 to 18:06 | #359, #360, #361 | none | 3 | none |
| 18:06 to 19:09 | #362, #363, #364 | none | 2 (#362, #363) | #364 |
| 19:09 to 20:10 | #365 to #370 (6) | #365, #366, #369 | 3 (#367, #368, #370) | none |
| 20:10 to 21:12 | #371 to #375 (5) | #372 | 3 (#371, #373, #375) | #374 |
| 21:12 to 22:14 | #376 to #379 (4) | none | none | 4 |
| **Total** | **21** | **4** | **11** | **6** |

(D, from GitHub at 22:15. A for the sums.)

- The 4 that were released all went out on small single-purpose cards. 3 stopped a live harm: machine titles (#366), descriptions (#369), and pay and visa text (#372). The fourth was one guide carried along with one of them (#365). Their cards were answered 2 to 29 minutes after posting. (D)
- None of the 17 others has been released. The oldest of them, #359 (17:07), has waited 5h08m. The 14 PRs that went live at 19:04 all predate this period. (D/A)
- I count main as moving three times since 17:04 (5f4a442 at 19:06, 5ff4995 at 19:39, 8983418 at 20:31), and each move came from a decision card, not an hourly instruction. (D)

### Instructions that rested on a wrong assumption

| Run | Instruction | Wrong assumption | Cost | Label |
|---|---|---|---|---|
| about 19:09 | Card to John to turn model translation back on ($7 service recommended) | That the model's output was worth restoring | Withdrawn 4 min later. Nothing bought | D |
| about 19:06 | Tell John the HSE terms allow reuse | The reuse page was missing from the new site | Corrected on the card at 19:23. John decided on the right facts at 19:34 | D |
| 19:23 | "Build Malta and Peru on the same branch as #365" | That #365 would stay open | Push after merge. Fixed in 2m12s (pass 31) | D |
| 20:10 | Visa host list kept for John, including Vietnam-only hosts | The Vietnam reader frame (pass 32) | Removed after John's 20:24 message. Never asked | D |

- As in pass 29, none of these did harm. Each was caught before John acted on it, by a measurement (the 99 graded titles), a re-read (HSE's terms), a merge report, or John himself. (D)
- The coordinator adopted the "checks, not PRs" practice at 18:09. 17 of the 21 PRs were opened after that (#363 to #379). Of those 17, 8 fall under its exceptions: dated work (#371), live defects (#366, #369, #372, #373), new vacancies (#367, #376), and one guide carried with a defect fix (#365). The other 9 are ordinary queued work (#363, #364, #368, #370, #374, #375, #377, #378, #379). (D/I)

## 2. What the queue costs (IJB-METHOD-0189)

Costs from the record since 17:04:

| Cost | Count | Instances | Label |
|---|---|---|---|
| Full retests of the waiting set by Reliability | 10 finished, 1 running | 17:10, 19:16, 19:25, 19:47, 19:58, 20:14, 20:16, 20:25, 20:38, 21:17. One started at 22:14 | D |
| Retests caused by main moving | 3 | After 19:06, 19:39 and 20:31. The other 7 came from added PRs or moved heads | D/A |
| Merge conflicts to resolve | 4 | #354 vs #366 (config.py), #325 vs #346, #371 vs #368/#370 (visa register), #369 vs #372 (listing_translation.py) | D |
| Heads that moved after testing | 11 | Marketplace stack of 4 (#351, #356, #360, #362, main merged in at about 19:11), #366 (19:23), #372 (20:19), #368 and #370 (20:20), #362 again (20:28, while on a card), #354, #325 | D |
| Queued content later found wrong | 3 PRs | #368 and #370 (and #365, live) carried Vietnam-only guide text that #373 now rewrites in the queue | D |
| Message budget | Reliability: "4 left until 02:46Z" at 20:17, "last message to you before 02:46Z" at 20:38 | Coordination of the queue used up the release thread's messages | D |
| Cards replaced | 1 | The 14-update card was withdrawn and replaced by the 21-update card at 21:17 | D |

### Is there a size at which new PRs should stop?

- The record does not support a single number. Retest cost tracks how often main moves and how often heads move, not the queue length. It took 10 retests for a queue of 14 to 21. (A/I)
- Conflicts tracked something else: two or more open PRs from one stream touching the same append-only file. The visa and marketplace registers and listing_translation.py are examples. All 4 conflicts were within one stream or one file. None appeared between streams on different files. (D)
- The visa stream had 5 PRs open at once (#368, #370, #371, #373, #377) and needed a stack and a merge to resolve its register. Marketplace had 4 stacked (#351, #356, #360, #362) and moved all 4 heads when it merged main. (D)
- So the measured limit is per stream: past one open stack per stream, each new PR adds a conflict or a moved head. A project-wide cap is not supported by this evening's data. (I)
- John's decision does not grow with the queue in time, but it grows in what he has to read. The 21-update card needs one tap but covers 7 different kinds of change. (D/I)

## 3. Recommendation: one queued PR per stream; further work waits as a tested draft (IJB-METHOD-0190)

While a release card is waiting:

- Each stream keeps at most one open PR behind the card. A stream whose PR is already queued adds new work to that same PR until the card is answered. If the PR is on the card itself, the new work goes into a tested draft in project files ("ready to open"), with its tests run and its record written.
- When the card is answered, each stream opens its next PR from main, so there are no cross-stack retargets and no register merges.
- The exceptions stay as they are: live defects, dated work and new vacancies may open their own PR, because those are what got released fast tonight.
- Reliability retests the queue once per main move, not once per added PR. On tonight's record, that is 3 retests instead of 10.

This keeps John's rule. Every thread still produces something each run (a draft, a measurement, a record), and the queue stops adding conflicts and moved heads. It is grounded in one evening, and it is my proposal, not adopted. (I)

## 4. Unknowns

- How many tested drafts kept only in files would need fixes when finally opened. (X)
- Whether John reads the 21-update card as one decision or many. (X)
- Retest time per run. Reliability reports test counts, not durations. (X)
