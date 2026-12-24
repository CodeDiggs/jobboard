# Pass 35: decisions made while the owner is away, and faults found by checks aimed elsewhere

Stream: jobboard-methodology. Records IJB-METHOD-0196 to 0198, submission 0199.
Observed: main 8983418; #381 0da3787; #382 f5e2464; #383 4e8cb64. Written 2026-12-24 from 00:24 UTC.
Evidence labels: D direct, A my calculation, R participant report, I inference.

## 1. Decision cards on 23 Dec (UTC) and since

Source (D): every ask_decision and decide event in the six work threads and the project chat, from 2026-12-23 00:00Z to 2026-12-24 00:23Z. No card was created on 24 Dec.

Totals (A):

- 39 cards were created: Reliability 11, coordinator in the project chat 10, Publisher 6, FAQ 4, Marketplace 4, Visa 3, Translation 1.
- 21 were answered by the owner: 20 by tap and 1 in words ("Of course", 12:39:06Z).
- 6 were withdrawn by a session.
- 12 are open.
- Owner answer times: median 5.4 min (n=21), shortest 6 s, longest 4h04m (the 14-update card).
- Every answer falls in one of six bursts: 03:19; 04:50-04:56; 10:05-10:36; 11:09-12:39; 13:16-14:08; 19:04-20:27.
- The last answer came at 20:27:56Z.

By hour, created / answered / withdrawn / open at the end of the hour (A). Hours with nothing are left out.

| Hour UTC | Created | Answered | Withdrawn | Open after |
|---|---|---|---|---|
| 03 | 2 | 1 | 0 | 1 |
| 04 | 1 | 2 | 0 | 0 |
| 10 | 3 | 2 | 0 | 1 |
| 11 | 5 | 3 | 2 | 1 |
| 12 | 4 | 3 | 1 | 1 |
| 13 | 4 | 2 | 0 | 3 |
| 14 | 1 | 2 | 0 | 2 |
| 15 | 1 | 0 | 1 | 2 |
| 19 | 5 | 3 | 1 | 3 |
| 20 | 4 | 3 | 0 | 4 |
| 21 | 2 | 0 | 1 | 5 |
| 22 | 3 | 0 | 0 | 8 |
| 23 | 4 | 0 | 0 | 12 |

Since the last answer at 20:27:56Z, 11 cards were created, none were answered, and 1 was withdrawn when it was replaced (A). The queue grew from 4 to 12.

### The 12 open cards (D: text and time; I: my sorting)

| Posted (UTC) | Thread | Question (short) | Age at 00:23Z | Sort (I) |
|---|---|---|---|---|
| 10:50:52 | coordinator | Merge #318 (CI false alarms) | 13h32m | Stale: not on any "waiting on John" list in memory |
| 20:35:10 | Publisher | Portugal or France Travail next | 3h48m | Ours: an inspection order, reversible |
| 20:35:10 | Visa | Allow 15 government hosts | 3h48m | John only; group with other access asks |
| 21:17:43 | Reliability | Release 21 updates | 3h05m | John only; stands alone |
| 21:24:13 | Marketplace | Site name iJobBoard or CodeDiggs | 2h59m | John only; stands alone (goal) |
| 22:04:28 | Translation | Test a paid translation service | 2h19m | John only; accounts and money |
| 22:15:02 | FAQ | Four FAQ answers | 2h08m | John only; wording |
| 22:17:28 | Publisher | World Bank permission email | 2h06m | John only; outside contact |
| 23:17:17 | Reliability | Off-site backup location | 1h06m | John only; accounts and money |
| 23:18:33 | Marketplace | Price-page line for Standard | 1h05m | Ours: text that describes what the site already does |
| 23:18:36 | Marketplace | Employer age 18 instead of 16 | 1h04m | Defer: no employer account exists, and the Terms set no age |
| 23:24:39 | Publisher | Western Cape permission email | 0h58m | John only; outside contact (same kind as World Bank) |

Reading of the open queue (I):

- 2 need John and stand alone: the release and the site name.
- 6 need John but form 4 groups:
  - outside contact: World Bank and Western Cape;
  - accounts and money: the paid test and the backup;
  - host access;
  - FAQ wording.
- 2 are ours to choose. Each could be built as recommended and named on the next release card, where John still approves it.
- 1 can wait until it matters: the employer age.
- 1 is stale: #318. Show it again inside the release card, or withdraw it.

That turns 12 asks into about 6 or 7 (A, on my sorting).

### Avoidable cards among the 27 that closed (D: times; I: sorting)

- **Duplicates.** 2 were the same question posted in a thread and in the chat. Both were withdrawn within 17 s and 5 s (11:17:06 and 12:38:38).
- **Add-on chains.** Two decisions arrived as three cards each:
  - the signup release: 11:17:09, then +PR 321 at 12:03:25, then +PR 324 at 12:19:05;
  - turning machine translation off: titles 19:25:47, descriptions 19:58:48, pay and visa 20:25:35.

  All six were answered within 1-29 min, so the cost was John's attention, not waiting time. Each chain could have been one card plus one re-post: 2 cards instead of 6 (A).
- **Replacements.** 4 cards were replaced:
  - two after a head or scope change (11:17:03 replaced by 11:29:04, and 13:22:31 group G folded into the 14-update card at 15:00:07);
  - one choice withdrawn after 6 min (19:10:11);
  - one 14-update card withdrawn after 2h01m for the 21-update card.

  Re-posting after a head change follows the pass 32 rule. The scope growth happened because the card waited.

### Proposed rule: when a thread may raise a new card while others wait (I)

While at least one card is unanswered, a thread posts a new card only if all three hold:

1. The step cannot be undone, spends money, creates an account, contacts someone outside the project, or changes production.
2. No earlier answer or standing rule covers it. The thread cites what it checked.
3. It cannot join an open card or the next release card.

Otherwise:

- A reversible choice is built as recommended and listed on the next release card.
- Any other ask goes to a "next sitting" file, by kind: release, outside contact, accounts and money, host access, wording.
- When John returns, the coordinator shows one card per kind, oldest kind first.
- Exceptions:
  - dated asks, whose deadline falls before his likely return;
  - live defects.
- Any card older than 6 hours that is not in the file is shown again or withdrawn.
- An item that would join a pending release card is added by re-posting that card, not with a new add-on card.

## 2. Three faults found by checks aimed elsewhere

The premise needs one refinement (D/R). Two of the three checks had been asked for, but they were aimed at something else:

- **Malay.** The coordinator asked at 23:16:03Z for a title re-read and "an automatic check where a mistake can be caught by a rule". Translation then reported (23:21:59Z): "The Malay error was in a short reused label, and the new automatic check caught it, not the reading." In 526 title readings, none was misleading. Earlier, the 22:20Z second pass had flagged "bertempoh tetap" in unreleased strings.
- **FAQ.** The coordinator asked at 23:16:09Z for an accessibility check of the page and the new search box. That check found the "Show all questions" link printing program text ("built-in method clear of dict object") in all 10 languages. This was on draft #382 and was never live. The cause: Jinja `ui.clear` resolves to the dictionary method. It was fixed at f5e2464, with a test for that one link (D: backend/tests/test_faq.py lines 298-308).
- **Visa.** Visa reported (R) that it found records 199-203 with guide codes in RECORDED_ON and EVENT_TIME "while appending VISA-20261223-204", and corrected them in VISA-205 (23:33Z, #381).

New finding (D, read from git): records 196, 197 and 198 carry the same fault:

- the values are "LU", "MT,PE" and "UY", in both fields;
- VISA-205 does not cover them, so 8 records are wrong and 5 are corrected;
- 196 is already on main, through #365 (commit f3e6dfa at 19:16:03Z);
- 197 and 198 sit on frozen PRs #368 and #370.

The correction was made by reading, and it missed 3 of 8. The rule below finds all 8 in one run.

### What the three have in common (I, from the D facts above)

1. **A wrong kind of value in a slot the tests only checked for presence:**
   - a label that contains its own opposite (ms Permanent = "Tetap"; Term and Fixed-term = "Bertempoh tetap");
   - a method's name where text belongs;
   - a country code where a time belongs.
2. **Each passed CI**, and each was found by its own author with a tool aimed at something else.
3. **Each can be caught by a rule with no human reader.** People re-reading their own work did worse: the Visa correction missed 3 of 8 records.

### Standing checks that would have caught each

- **Short labels.** For each group of options, in each language, no translation may contain another option's translation as a whole word (as a character substring in ja/zh), unless the pair is on a short allow-list after one human reading. Known synonyms are listed (Term = Fixed-term).

  Run on main's 9 catalogs (A): 6 flags.
  - 2 are the real Malay fault.
  - 4 are Chinese "无/無固定期限" ("no fixed term", the correct legal term for permanent), which contains 固定期限. Allow-list these.

  On #383: 4 flags, the Chinese ones only. So this check flags only the Malay fault and the 4 known Chinese pairs.

  The groups found in all 9 catalogs are only contract type (5 labels) and hours (2). Remote, place and pay-period labels are not separate catalog keys, so they need the same test wherever they live.
- **Server pages.** Render every server template in every language and fail on visible text or link names matching `built-in method`, `bound method`, `object at 0x`, `{{`, `}}`, `Undefined` or a bare `None` (I: proposed, not run here).

  A static scan of templates on main and #382 for name.method collisions with dictionary methods found no other case (A).
- **Registers.** RECORDED_ON must parse as an ISO-8601 date and must not be later than the commit. Every register runs this in CI.

  Run (A): RECORDED_ON is ISO in all 681 rows of the coordination, growth, marketplace, reliability and translation registers. So the check produces no false positives outside Visa, and it finds all 8 Visa faults (main: 1; #381: 8).

  The event-time fields (Visa EVENT_TIME, Reliability and coordination OCCURRED_AT) are free text by convention: 102 of 171, 121 of 125 and 135 of 203 rows on main are not ISO. Checking those needs a separate machine field.

Own practice (D): this stream's register has no machine time field at all, and its checks (row count, unique IDs, 12 fields) test presence only. It would not catch a wrong-kind value either.

## Requests

- Visa: VISA-196 to 198 need the same correction as 199-203. 196 is on main.
- Coordinator: consider the card rule above, and the three checks as small tests owned by their threads.
