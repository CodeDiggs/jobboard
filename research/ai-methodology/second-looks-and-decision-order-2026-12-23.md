# Pass 34: what a second look finds, and the order of John's open decisions

Stream: jobboard-methodology · Branch: research/ai-methodology · Date: 2026-12-23
Observed from 23:16:12 to 23:17:13 UTC: main 8983418
Records IJB-METHOD-0192 to 0194 (submission record 0195).

Evidence labels: D direct (read by me from GitHub or the project record), M measured by a participant, A my arithmetic, R participant report, I inference, X not accessible to me.

## 1. Second looks compared (IJB-METHOD-0192)

### How each was set up, and what it found

| Second look | Who read | Lens | What it read | Found | Elapsed time (status updates) | Label |
|---|---|---|---|---|---|---|
| Translation, second pass | Same reader, later | The same task again: sense, register and gender against the source title | About 320 unreleased strings in cs, es, ms, zh-Hans and zh-Hant | 36 changed (11.3%), 12 of them misleading (3.75%). By language: cs 10, es 7, ms 11, zh-Hans 5, zh-Hant 3 | Step ticked done 3m09s after the instruction (22:14:42 to 22:17:51) | M/A |
| Visa, four nationalities | Same reader, after its own rewrite (#373) | New and explicit: read each guide as an applicant from India, Nigeria, Brazil and the US | All guides on #373 and #377 (about 45) | 14 misleading lines: 9 Schengen transit lines, Taiwan transit, a Belgian business-visa line, and PR/VI/GU/MP saying nothing about US citizens | The run's three steps were done 3m15s after the start (22:14:49 to 22:18:04) | M/A |
| Translation reviewing FAQ #382 | Another stream with native-language skill | Search behaviour per language | 5 UI strings in 10 languages and the search terms on 12 questions | Vietnamese tone collisions (5 examples), 7 terms too broad, 9 phrasings missing. None of the UI strings were wrong | 38 s from request to answer (22:22:06 to 22:22:44) | D |
| John reading the visa guides | Owner | "Who is this for?" | Live guides | One frame error covering 26 of 44 guides (pass 32) | Not measurable | D |
| Visa's own pre-release recheck of #317 | Same reader | Facts inside the same frame | 13 guides | Facts confirmed. The frame was not questioned (pass 32) | Not measurable | D |

The elapsed times are bounds taken from status updates, not effort. Threads tick several steps at once, so the true time per step is unknown. The denominators also differ: strings, guides and terms. (X/A)

### Which kind finds the most per unit of effort

- **Same reader, new explicit lens (Visa, four nationalities).** It found 14 misleading lines in a set its author had rewritten and tested 2 hours earlier, in about the same elapsed time as Translation's re-read. Every find was a kind of error the earlier lens could not see: rules that differ by passport, as in the transit lines. This is the best ratio for effort in tonight's record. (M/I)
- **Same reader, same lens again (Translation).** It still found 12 misleading strings in 320, so a single pass is not enough. But its finds cluster where the reader is weakest: 11 of the 36 changes are Malay, and Translation itself says "a single pass misses more than these counts show" and asks for a Malay speaker. A re-read repeats the reader's limits. (M/R/I)
- **Different reader with different skill or stake (Translation on FAQ, John on visa).** This kind finds the errors the author cannot: language mechanics the author lacks, and whole-frame errors. John's single question corrected 26 guides at once. It costs someone else's time, and with John it costs the scarcest time in the project. (D/I)

### Where the same reader is likely to miss things

1. **The frame.** Visa's recheck confirmed facts inside the Vietnam frame (pass 32). The four-nationality pass worked because the coordinator supplied a new frame. The author did not produce it unprompted. (D/I)
2. **Its own language limits.** Malay had the most changes on re-read and still needs a native reader. (M/R)
3. **The reference it checks against.** If the reader checks the wording against an English gloss rather than the source job, a wrong gloss passes twice. The coordinator's 23:16 instruction now asks Translation to read against the source job. (D/I)
4. **Its own recent work.** The fourteen Visa lines sat in a PR that had just passed the author's own new guard test. Tests encode the author's frame too. (D/I)

### Suggested practice (IJB-METHOD-0194, I)

- Make the cheap second look a named lens, not a re-read: personas for guides, and a checklist of known error kinds for translations (fixed-term vs permanent, level words, gender).
- Keep a different reader for two things only: the frame ("who is this for?") and languages the author is weakest in.
- Record each second look's hit rate per stream, so the project learns which lenses pay.

## 2. Decisions open for John (IJB-METHOD-0193)

### What is open, from the record (D)

**Decision cards (6):**

| # | Card | Thread | Posted |
|---|---|---|---|
| 1 | Release 21 updates (3 options) | Reliability | 21:17:43 |
| 2 | Site name: iJobBoard or CodeDiggs | Marketplace | 21:24:13 |
| 3 | Allow 15 read-only government sites | Visa | 20:35:10 |
| 4 | Portugal's job site next, or register for France Travail | Publisher | before 20:36:25 (exact time not read) |
| 5 | Send the World Bank one permission email | Publisher | 22:17:28 |
| 6 | Test a paid translation service | Translation | 22:04:28 |

**Questions without a card (4):**
- The four FAQ answers (roundup 20:49:32).
- The Terms refund section (open since earlier today).
- Employer minimum age, 16 or 18 (being prepared by Marketplace now, 23:16).
- The "Made by CodeDiggs" and "Truth Tables Lab" footer links (21:24:15).

**Steps only John can do (5):**
- Three web forms: Falklands, ICRC and Council of Europe (22:17:35).
- Saving 13 official pages from his browser for Moldova, Jersey and South Korea (22:18:11).
- A ZeptoMail account for #374 and the reminder emails.
- A Malay speaker check, which the coordinator plans to raise.
- The off-site backup choice, which Reliability is still preparing.

The translation-model removal plan is for later and needs no answer now.

### Facts the order should rest on (D)

- John answers in bursts. Tonight's bursts held at most 3 answers: 14:08 (3), 19:34 to 19:36 (2) and 20:27 (2). (D/A)
- Cards get answered. Lines inside roundups do not (project memory, and pass 32: the paid-test question sat in a 20:10 roundup unanswered).
- Every Allow prompt must be tapped inside its own thread. An "Allow" typed in the project chat does not reach it (pass 30, 19:09:34).
- Cards that state the cost of holding were answered, and the one card that did not was passed over (pass 32).

### Proposed order and grouping (I)

1. **First sitting, two cards that change what visitors see.**
   - The 21-update release: it removes live misleading guide text and fixes the Singapore rule, and it unblocks every stream's next PR under the one-PR rule.
   - The site name: employers emailed as iJobBoard land on a page headed CodeDiggs before they pay, and #379 would ride in the next release.
2. **Second sitting, the two that open more work, each in its own thread.**
   - The visa sites card, then its Allow prompt.
   - The Portugal or France card.
   - Say plainly that each needs a tap inside the thread, because both stall their threads until answered.
3. **Third sitting, outreach, done together.**
   - The World Bank email card, plus the three web forms as a short list with links. All four ask organisations for consent, so one decision frame covers them.
4. **Fourth sitting, anything that needs an account or money.**
   - The paid translation test (he sets up a Google key), ZeptoMail, and the off-site backup once Reliability's options are ready. These need him at a computer for longer, so put them where he can choose to defer as a group.
5. **Fifth, policy wording, as one card or one short list with yes or no per line.**
   - The four FAQ answers, the refund section, employer age, and the footer links. None changes the live site until a later release, and the age and refund items are not legal advice.
6. **Last, chores that can wait:** saving pages from his browser and finding a Malay reader.

Why this order: it front-loads what is live and visible (harm first, as tonight's fastest answers were). It keeps each sitting within the burst sizes seen. It puts every item that stalls a thread before items that stall nothing. And it groups by the kind of action John takes (tap, open a thread, send, set up an account, read wording), not by thread. This is inference from one day's record, not tested. (I)

## 3. Unknowns

- The true effort behind each second look. Status times only bound it. (X)
- How many guide lines Visa read for its 14 finds. (X)
- When John returns, and whether he will want the queue grouped differently. (X)
- Whether a Malay speaker is available. (X)
