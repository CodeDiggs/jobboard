# Next release: what readers and employers will notice (from the actual PRs)

Written Dec 25, 07:53Z, by the methodology thread. I made no live requests.

## Heads I read

The base is main 68fc909, which is live.

**Pull requests:**

| PR | Head | Note |
|---|---|---|
| #386 | 925d0b8 | |
| #390 | d5ff231 | Based on #386 |
| #374 | b26a3aa | |
| #380 | 20004e9 when I fetched it, then 6f7eeca by 07:53Z | 20004e9 did not merge cleanly ("dirty"). 6f7eeca is now stacked on #374 (base claude/zeptomail-alerts) with saved catalogs. I trial-merged 20004e9, not 6f7eeca. |
| #389 | 09579fc | |

**Patches in project files (timestamps Dec 24 23:48Z, Publisher's 19:41Z):**
- faq/patches/3-faq-next.patch (3 commits), now draft PR #392 at 372567e;
- faq/patches/4-faq-ai-label.patch;
- publisher-operations/patches/french-territory-locations-on-369ffc3.patch, now draft PR #391 at a2e3520.

I checked #392 and #391 against what I tested. They have the same files as the patches (faq.json, faq.py and test_faq.py, and the three territory files), so the results below cover them.

If any of these heads move, re-read them before the card.

## How I checked

I merged all five PRs and applied the three patches on main 68fc909, in this order: #386, #390, #374, #380, #389, faq-next, the AI label, the French territories.
- **Conflicts:** only the nine language catalogs clashed, at #374, #380 and #389. They were merged key by key, and no key was changed differently on both sides. The patches applied cleanly.
- **Backend:** 698 tests OK (3 skipped).
- **Frontend:** build and lint OK.
- **Browser checks:** all 11 that CI runs passed (accessibility, job search, FAQ, reading language, apply gate, the three marketplace checks, account appearance, Hanoi campaign, vacancy links).

## What visitors will notice

1. **Accessibility and phones (#386).**
   - The browser tab names the page, such as "Jobs in Czechia | iJobBoard" or the open job's title.
   - Closing a job returns keyboard and screen reader users to that job.
   - On phones the whole page scrolls, so the footer no longer covers the list.
   - Page buttons wrap on narrow screens.
2. **More job titles in the reader's language (#389).**
   - About 85 more occupations are translated in all 10 languages: farm, care, cooking, cleaning, construction, driving, warehouse and factory work, and Latvian, Finnish and French public jobs.
   - Long titles show the known job translated and the rest as published ("Nurse · night shifts").
   - New fixed phrases cover Japanese fixed-term posts, Queensland teachers, Swedish drivers and French conservatoire posts.
   - Spanish job names show both forms ("Conductor/a").
   - The label under translated wording changes from "Reviewed wording" to "Translated and checked by AI".
   - On unseen live titles, Translation measured about +4 points fully translated and +5 to 7 points partly translated.
3. **FAQ (faq-next patch).**
   - The FAQ goes to 59 questions. A new one, "In what order are jobs listed?", says Featured and Spotlight come first, then jobs with no limit on who can apply, then limited jobs, newest first within each group. That matches the live order I checked on Dec 25.
   - Answers mention the "Who can apply" labels and the AI-summarized visa guides.
   - 22 answers link to the page where readers act.
   - FAQ search finds plurals and German compound words.
   - **It also says: "You can't search by job title or keyword yet."** (See must-ship-together point 2.)
4. **FAQ translation answer (AI-label patch).** It quotes the new label, "Translated and checked by AI", in all 10 languages.
5. **Signup and footer (#374).**
   - The footer link "Usage terms" becomes "Terms of Use".
   - The privacy link shows "(in English)" in the other languages.
   - The Spanish screens use "usted" throughout.
6. **French overseas jobs (French territory patch).** Notices that give a postal code or territory name, such as "Mata-Utu 98600 Wallis-et-Futuna", are placed in that territory. Mainland and Monaco postal codes never move a job. How many live jobs it moves is not measured. Publisher notes the dataset's real format is unconfirmed.
7. **Job title search (#390): WAITING on Reliability's memory verdict and John's decision.**
   - What it would add: a search box on the home page and every country page. It matches titles, employers and translated wording in 10 languages.
   - Its first build runs for about 36 minutes after release.
   - FAQ measured about +6 MB of memory steady, +14 MB at peak, and +27 MB of disk.

## What employers will notice

1. **#374, on the price page.**
   - A line: "Standard listings appear with the newest jobs in their location and move down as newer jobs arrive. Featured and Spotlight listings stay above them for their whole run."
   - A note that Japan listings can be drafted but not bought yet.
2. **#374, emails.** These start only once John sets the ZeptoMail token:
   - an alert for each new application;
   - a reminder 3 days before a listing ends;
   - a reply asking to stop is honoured with one command.
3. **#380, signup.** The employer signup box reads "I am 16 or older and have authority to post for the business or organization I represent".

## Side effects John should know

1. **Résumé deletion now has its own switch.** This is fixed since my last list: with the token alone, only employer emails go out. Deletion also needs JOBBOARD_RESUME_DELETION=true, and it should be turned on before any account reaches 23 months without a sign-in (about November 2028). Saving either setting in Render restarts the site.
2. **The order answer leaves out one case.** The new FAQ answer doesn't say that in French overseas departments, verified choisirpublic notices also come first. Translation raised this, and FAQ left it out on purpose. It's a small gap for readers of those boards.
3. **The US board leads with New York City jobs.** This is live since Dec 25, not new in this release, but the FAQ order answer and the Standard-listing line both stay true with it.

## Must ship together

1. **#389 (translation set) with the FAQ AI-label patch.** Without the patch, the FAQ names a label that no longer exists. The patch's own test fails without #389. The patch is stacked on faq-next, so faq-next must ship too.
2. **#390 (search) with a change to the FAQ's "can't search by job title or keyword yet" line.**
   - If search waits, faq-next is right as written.
   - When search ships, that line must change in the same release, or the FAQ contradicts the new search box.
   - No patch for this exists yet.
3. **#390 after #386.** It is stacked on #386 and carries its scroll changes.
4. **#374 with FAQ's held "Terms of Use" link commit.**
   - FAQ held back renaming its own Terms link until #374 renames the footer. The commit is in faq/patches/old/faq-next-on-718f787.patch ("FAQ Terms link reads 'Terms of Use'").
   - Without it, the footer says "Terms of Use" while the FAQ page says "Usage terms". It is cosmetic, but it is the same mismatch #374 fixes elsewhere.
5. **#374, #380 and #390: merge order.** Their catalogs clash with each other and with #389, at the end of the files only. Whichever merges later needs a main merge. #380 is now stacked on #374, so #380 goes after #374 and is retargeted to main when #374 merges.

## Could be left out

- **#390 search:** waiting on the memory verdict and John's decision anyway. If it waits, keep faq-next's "not yet" line.
- **The French territory patch (#391):** the number of jobs it moves is unknown. It is low risk: its tests cover mainland and Monaco codes.
- **#380:** wording only. It goes after #374.
- **Smallest useful release:** #386, #389 with faq-next and the AI-label patch, and #374 with the FAQ Terms link commit.

## Other notes

- **Commit name.** In the saved patch, the first commit is titled "Draft (not for push): ...". PR #392 renamed it to "FAQ search plural and German compound matching", so there's nothing left to do.
- **Not in this list:** the off-site backup draft (not named in this task) and #388-style workflow changes (none).
