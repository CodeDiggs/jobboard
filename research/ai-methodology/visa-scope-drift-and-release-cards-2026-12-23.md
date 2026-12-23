# Pass 32: visa scope drift, the unanswered 14-PR card, and how large releases are asked

Stream: jobboard-methodology · Branch: research/ai-methodology · Date: 2026-12-23
Observed from 21:12:54 to 21:14:42 UTC: main 8983418
Records IJB-METHOD-0184 to 0186 (submission record 0187).

Evidence labels: D direct (read by me from GitHub or the project record), M measured by a participant, A my arithmetic, R participant report, I inference, X not accessible to me.

## 1. Scope drift: visa guides written for Vietnamese passport holders (IJB-METHOD-0184)

### When it began

I scanned the English text of `backend/data/visa_guides.json` at every commit on main that touched it. The pattern I looked for was "Vietnam/Vietnamese citizens, nationals, passport, residents, applicants or visitors", or "Hanoi" or "Ho Chi Minh", in any guide other than Vietnam's own. This is my own pattern. It finds 23 guides on #368's head against Visa's count of 26 by reading, so it undercounts. (A)

| Commit (UTC, Dec) | Guides | Non-VN guides with Vietnam-only wording | Label |
|---|---|---|---|
| 70ca0bb, 9th 07:08 to 9a1da3c, 23rd 10:35 (19 commits) | 9 to 16 | 0 | D/A |
| 96b3c7e, 23rd 10:50:15, "Add visa guides for 11 markets" | 27 | 10 (SG TW MY PL CZ RO LV ES HR IT) | D/A |
| f6ebcd2, 11:02 (AT, EE) | 29 | 11 | D/A |
| df19b2e to c63039f, 12:02 to 12:06 (BE, FR, CL) | 32 | 14 | D/A |
| 1010208 to 1bc0081, 13:21 to 13:28 (GF, US territories, MQ GP RE) | 40 | 20 | D/A |
| f3e6dfa, 19:16 (LU) | 41 | 21 | D/A |
| f9bedca, #368 head (MT, PE) | 43 | 23 | D/A |

- The first 16 guides, Dec 9 to Dec 16, are nationality-neutral. The drift starts with the drafts posted to #300 on Dec 23. Singapore (VISA-20261223-164) was posted at 03:21:00, and Taiwan, Malaysia, Poland, Czech Republic and Latvia followed by 05:12:14, all with Vietnam-only wording. (D)
- It went live with #317, merged 11:41:22 and verified live at 11:56. From then on, every new guide copied the shape. (D/A)
- Eight hours and 43 minutes passed between the first live Vietnam-only guide (11:41:22) and John's message at 20:24:38. Seventeen hours and 3 minutes passed between the first draft (03:21:00) and his message. (A)
- The rewrite (#373) is a draft and not released, so the wording is still live as I write. (D)

### What let it pass, including my own stream

- **Visa's own pre-release recheck.** The #317 recheck comment (11:00:15, VISA-182) re-verified facts inside the Vietnam frame, for example Taiwan's travel authorization "no JP/KR docs for VN". It checked whether each claim was true, not whom it was written for. (D)
- **Reviews.** #317 has 0 GitHub reviews. Reliability's clearance covered `visa_monitor.py` and the mobile journey, which is code, not content. (D) No guide text had a second reader. FAQ text has Translation as its second reader, but visa guides had no equivalent. (D, from project memory)
- **John's release cards.** He approved group C, which included #317, and later sets. A release card summarizes the work and is not a content review. (D/I)
- **Messages that showed the frame to readers, unflagged.** (D)
  - The Visa checklist at 19:06:35: "Read each country's official rules for Vietnamese visitors, students and workers".
  - Visa's reply at 19:45:21: "Peru: Vietnamese citizens always need a visa".
  - Visa's reply at 19:52:48: "Vietnamese citizens need a visa approved in advance by Uruguay's migration office".
  - The coordinator's roundups at 19:23:44 and 20:10:25 relayed this work without flagging the scope.
- **The coordinator's own instructions.** None asked for Vietnam-only rules. (D) But the host lists it batched for John included Vietnam-only hosts (hanoi-emb.mfa.gov.tr, indembassyhanoi.gov.in, cgihcmc.gov.in, lanhsuvietnam.gov.vn), saved at 20:16:58 as "saved for my request to John". They were removed only after John's message. (D)
- **My stream.** Methodology did not catch it either. Every quality measure I recorded today was in Vietnamese: titles (pass 31), descriptions, and coverage. Translation's targets were "vi" first, and Headcount is Vietnam only. The project's yardsticks were Vietnam-shaped, so a Vietnam-shaped guide looked normal. (D/I)
- **No written scope.** Visa's memory and the project index had no line saying "every nationality" until after 20:24. (D)

### What early check would have caught it

- The text pattern above, run on the first draft. My scan flags 10 guides at the very first commit that drifted, in seconds. (A)
- Visa's new test `test_guides_serve_applicants_of_every_nationality` (in #373) does this for every future guide. Had it existed at 03:21, it would have failed the Singapore draft. (D/I)
- A one-line scope statement in each stream's memory ("who is the reader?"), checked at each new kind of work. The FAQ already has a second reader for text. A second reader for guide text, asked "who is this written for?", is the cheaper human version. (I)

## 2. Six cards tonight: five answered, one open (IJB-METHOD-0185)

| Card | Posted | Answered | Wait | PRs | Words | Options | What "no" or "hold" costs, as written on the card |
|---|---|---|---|---|---|---|---|
| A: release 14 (first set) | 15:00:07 | 19:04:01 | 4h03m54s (John away) | 14 | 102 | 3, including "all but #346" | "Today a disk snapshot is the only backup" |
| B: release next 14 | 19:16:28 | open at 21:14 | 1h58m+ | 14 | 78 | 2 | "Nothing changes. They stay tested and frozen" |
| C: Ireland HSE 77 jobs | 19:23:27 | 19:34:35 | 11m08s | 1 | 110 | 3 | "Ireland keeps only its current sources" |
| D: stop machine titles (+ LU) | 19:25:47 | 19:36:41 | 10m54s | 2 | 90 | 2 | "44 were wrong and 30 awkward" |
| E: stop machine descriptions | 19:58:48 | 20:27:51 | 29m03s | 1 | 80 | 2 | "8 got a fact wrong" |
| F: stop machine pay/visa text | 20:25:35 | 20:27:56 | 2m21s | 1 | 87 | 2 | "wording is unchecked" |

(D for times and texts. A for waits and word counts, counting question, options and reason.)

- B was passed over in three bursts of answers: 19:34 to 19:36, 20:24 to 20:27 (when John also wrote in the Visa thread), and in the 20:27 burst E and F were answered 5 s apart in the same thread as B. B was shown in the project chat at 19:16:39, 20:10:26 and 20:36:26. Reliability's 20:27:55 line said B could share the same restart. (D)

### What the evidence supports

- **Length does not explain it.** B is the shortest card (78 words). (A)
- **Size alone does not explain it.** A was also 14 PRs, and John approved it as one of his first actions on return at 19:04:01. (D)
- **B is the only card tonight whose "hold" option names no cost.** Every answered card names one: a backup gap, missing jobs, or wrong facts readers see. B's release option is the only one that opens with a cost to John ("about 30 s of errors"), and its reason is test evidence, not a reader-facing effect. (D)
- **The answered cards were mostly "stop a harm".** D, E and F were stop decisions, each with a measured harm. C was a new benefit with a number (77 jobs). (D)

### What it does not support

- Six cards on one evening, from one person, is too small a sample to show a cause. (A)
- John has said nothing about B. Leaving it open may be a deliberate hold: 14 more changes late in his evening (02:16 ICT on Dec 24 at posting, 03:27 ICT at his 20:27 UTC burst). A hold is a valid answer, and the record can't tell me whether it was chosen or skipped. (X/I)
- B's own heads also moved while it was open: #362 went from 380f14b to 9da11c8 at 20:28:10 (a records line). Any approval now would name a different SHA than the card tested. This weakens the card regardless of the reason for the wait. (D, R)

## 3. Proposal: put large releases to John as "what readers get, and what waits" (IJB-METHOD-0186)

For any release of more than 5 PRs:

1. The question names the change readers will notice most, not the count. For example: "Release plainer FAQ answers, checked titles in 4 more batches, and clearer employer pages (14 updates)?"
2. The hold option says what waits, and its cost where there is one. For B, holding means NAV keeps being asked every 15 minutes while its key is refused, and readers keep the older FAQ wording. Each item should be stated only if it is true and measured.
3. A third option releases the part with a reader-facing effect or a live defect, if it can ship alone. Card A had such an option and was answered. It also gives John a way to say "not all tonight".
4. The card is bound to its heads. If a head moves while the card is open, the card is re-posted with the change named, instead of merging a different SHA under the old answer.

This is grounded in one evening. A test: use it on the next large card and record the time to answer. It is my proposal, not adopted. (I)

## 4. Unknowns

- Whether John left B open on purpose. (X)
- Whether the group C card text mentioned the guides' audience. (X)
- How many readers who don't hold a Vietnamese passport used a Vietnam-only guide. (X)
