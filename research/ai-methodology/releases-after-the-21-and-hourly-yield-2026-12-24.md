# Pass 37: releases after the 21, and what the hourly runs produce while John is away

Stream: jobboard-methodology. Records IJB-METHOD-0204 to 0206, submission 0207.
Observed: main 8983418 (unchanged since 2026-12-23 20:31Z); 37 open PRs; project files and thread records read up to 02:22Z. Written from 02:30 UTC. No live-site requests.
Evidence labels: D direct, A my calculation, I inference.

## 1. Inventory update since pass 36

New or changed patch files since 00:40Z: 28 (D). There are 41 patch files since 20:30Z on Dec 23. The changes:

| Stream | Change | Base | Status (D) |
|---|---|---|---|
| Translation | Clean set 0001-0011 replaces old patches 01-11 (SUPERSEDED.md); duplicates and compiled files are gone | main + #383 + #384 | Applies in order |
| Translation | #384 now 75cf773 (carries the 32 shared-spelling fixes and the guard test) | #361 | Open PR, not on the card |
| Visa | 208 display template and "Reviewed translation"; 209 es/fr for SE CZ BE US; 210 work section first, plain status lines; 211 six more languages for SE CZ BE US. Combined file 206-211 | #381 0da3787 | Applies |
| FAQ | Job title search (new) | main | Applies |
| FAQ | faq-next and the job-board accessibility patch (updated) | #382 / main | Apply |
| Marketplace | Mail opt-out (records "reply to stop") | #374 | Applies |
| Publisher | USAJOBS "who may apply" labels (new) | main | Applies |

## 2. Everything ready, built together on top of the 21 (local)

Method (D):

1. Built the 21 card heads in Reliability's order on main 8983418 (no conflicts).
2. Added every ready PR and patch below.
3. Resolved conflicts with a three-way key merge: a key changed on both sides with different values counts as a real clash.
4. Ran the full backend suite on the result.

Results:

- **Conflicts.** Every conflict was an append at the end of a file: 46 of 46 hunks in the nine catalogs and the Marketplace register, plus one in the CI workflow (the accessibility patch and the search patch each add a step). Real value clashes: 0.
- **Tests.** 679 tests, 1 failure, 4 skipped. The failure is test_job_search "sestra".
  - The search patch passes on main, on the 21, and on the 21 plus group 1.
  - It fails only together with Translation's clean set. The title-tail rule gives "Registered Nurse - Community" Czech reviewed wording, so a search for "sestra" now finds it too.
  - That is better search behaviour (I). The test's expectation is out of date, not the code. FAQ should update the test when the two meet.
- **Not run.** The frontend build and the browser tests.

### Proposed releases: 3 restarts after the 21 (I)

#### Release 1: fixes to what visitors see today

Ship right after the 21, or in the same window.

- **Contents:**
  - #383, the Malay fixed-term label;
  - #384, keeping title wording that the 21 would otherwise drop: 13 of 7,034 sampled listings, D from Translation;
  - Headcount board title, in every language;
  - Visa 207 register correction (records only).
- **Size (A):** 9 files, +3,670/-60. Most of it is #384's data and guard test.
- **Risk:** low. Wording and data only, all already tested on the 21.

#### Release 2: more of the site in your language, and guides for everyone

- **Contents:**
  - **Visa:**
    - #377, the Isle of Man guide;
    - #381, 14 misleading lines fixed, EES/ETIAS, family work rights;
    - patches 206-211: family rights in 10 more guides, the "Reviewed translation" display, and SE, CZ, BE and US guides in all ten languages.
  - **FAQ:** #378 (plain answers in 8 more languages), #382 (FAQ search), faq-next.
  - **Publisher:**
    - #376, EU agencies (+18 jobs);
    - EDPB (+2 jobs);
    - USAJOBS "who may apply" labels.
  - **Translation:** the clean set, about 25% of titles reviewed in each language, against about 9-11% live now (D from Translation).
- **Size (A):**
  - PRs, Visa and FAQ patches and EDPB: 19 files, +3,720/-446;
  - USAJOBS labels: 16 files, +98/-16;
  - Translation clean set: 23 files, +1,920/-83.
- **Risk:** medium.
  - The text volume is large.
  - Visa translations are AI-made and AI-read, with no native human. Their labels say so.
  - The guides now put the work section first and have new status lines, so visitors will notice a layout change.
  - Visa's Jan 1 values must change in every language at once. Visa is marking them.

#### Release 3: new things to use

Wait for the 21's memory log (#357) and a restart.

- **Contents:**
  - job title search;
  - the job-board accessibility fixes;
  - employer email alerts and reminders, with the opt-out record (#374 + patch, off until John's ZeptoMail token);
  - employer signup wording (#380);
  - off-site backup (off until John's keys);
  - #379 and the matching accessibility version, only if John picks iJobBoard.
- **Size (A):**
  - search 20 files, +425/-20;
  - accessibility 8 files, +93/-4;
  - #374 with opt-out 36 files, +629/-429;
  - #380 11 files, +24/-10;
  - backup 3 files, +403/-1.
- **Risk:** medium-high.
  - Search builds an index that FAQ measured at about 26 MB while building, on a site whose memory is climbing toward Reliability's 420 MB trigger.
  - Search's test conflicts with release 2 (above).
  - Emails need John's setup and the opt-out before the first send.
  - The rest stays off without John's settings.

Why three (I):

- Release 1 is small, and it fixes what is live and what the 21 would break.
- Release 2 is text and data, which tests cover well.
- Release 3 is new behaviour, settings and memory. It should come after the memory log and a fresh restart.

Folding 1 into 2 would hold the live Malay fix behind about 5,700 added lines of text. Folding 3 into 2 would put the memory risk into the large text release.

Order inside each release:

- Release 1: as listed.
- Release 2: Visa, FAQ, Publisher, then Translation last, so the catalog appends resolve once.
- Release 3: search after the Translation set, with its test updated.

## 3. The hourly schedule, judged by its output since 20:30Z

Facts (D):

- **Nothing reached applicants or employers after 20:32:53Z.** The last change they could notice was the 20:32 release: model translation off, approved at 20:27.
  - Main has not moved since 20:31Z.
  - No outside email was sent.
  - John has answered nothing since 20:27:56Z.
- **The hourly runs since then produced 43 reports to the coordinator** (FAQ 11, Visa 11, Marketplace 10, Publisher 9, Reliability 2), plus Translation's and Reliability's posts in their own threads. Together they produced:
  - 12 new PRs (#373-#384);
  - 41 patch files;
  - 11 decision cards (pass 35).
- **Rework caused by waiting:**
  - #384 rebuilt 3 times;
  - Translation's patch set rebuilt once;
  - #381's head moved twice;
  - #362's head moved once;
  - Visa's register corrected twice;
  - two versions of the accessibility patch, one for each answer to the site name.
- **Null runs.** Publisher had 3 runs with nothing qualifying (22:16, 23:17, 23:22). Its negative findings are recorded and cheap.
- **Live load.** The coordinator saw memory rise 20 MB while FAQ's walk and Publisher's census and listing sample ran (01:15-01:45). That is a correlation only.

### What the runs produced, sorted by what a visitor gets (I)

**Found something wrong with the live site, or with what the 21 would make live.** These are the only outputs whose value does not grow with waiting:

- the Malay label (Translation);
- 14 misleading visa lines (Visa);
- the Headcount title in English everywhere (FAQ site check);
- no job title search at all (FAQ applicant walk);
- the Japan checkout hold not stated on the price page (Marketplace walk);
- "reply to stop" with no record kept (Marketplace rehearsal);
- 13 sampled listings losing wording with the 21 (Translation and Reliability);
- memory still climbing (Reliability correction);
- Belize's permission confirmed intact (Publisher).

That is 9 findings, all from checks, walks and rehearsals.

**Added more to the queue.** Visitors only get this when John answers:

- the guides in ten languages, title batches, FAQ drafts and search;
- the email features and EU agency sources.

These are valuable but invisible tonight. Each extra hour adds rebase and retest work, and more for John to read.

**Made more decisions for John:** 11 cards, which collapsed to about 6 asks under the pass 35 rule.

### What to change while John is away (I)

1. **Once a stream's queue is bigger than one release can carry, stop handing it new content.** Hand it checks of the live site from saved data and local copies, a second read of its own queue, or the one-page decision John will need. Today that applies to Visa, Translation, FAQ and Marketplace.
2. **Prefer "find what's wrong" over "add more".** Every visitor-relevant finding tonight came from a walk, a check or a rehearsal, and none from new content.
3. **Slow the schedule when nothing can ship.** Two hours after John's last answer, run every 2-3 hours. Go back to hourly as soon as he answers a card.
4. **Keep all checks on local copies until the site restarts.**
5. **Have John's return ready, not just the queue.** The three releases above, the about 6 asks, and the order of the 6 sittings (pass 34) are what turn his next burst into visible change.
