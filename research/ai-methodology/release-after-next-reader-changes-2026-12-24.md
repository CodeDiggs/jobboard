# Pass 40: the release after next, in plain words, 2026-12-24

Stream jobboard-methodology. Researcher: the AI platform (N-01), successor conversation. Observed main 12f5f5e, next-release tree 20817d8.

Task (coordinator relay 15:36:47Z): do the pass 39 list for the release after next while it is still easy to change.

Written Dec 24, about 15:47Z, by the methodology thread. Nothing here was pushed or released.

## How this was checked

The base was the next release: main 12f5f5e plus the 11 frozen PRs, as Marketplace's bundle has them (tree 20817d8, the expected one). On top of that I applied, in this order:

1. #386 (accessibility), with FAQ's one-line fix for the site name.
2. The job title search patch (6 commits).
3. #374 and #380.
4. Translation's 15 patches.
5. The off-site backup draft.

Every step applied. The only conflicts were in the nine language catalogs, where both sides added lines at the end. They were merged key by key, and no key was changed differently on both sides.

On the combined tree:
- Backend: 693 tests OK (4 skipped).
- Frontend: build and lint OK.
- Browser checks: all 11 that CI runs passed (accessibility, job search, FAQ, reading language, apply gate, the three marketplace checks, account appearance, Hanoi campaign, vacancy links).
- Not run: the PostgreSQL storage check and the live checks.
- No live-site requests were made.

## What visitors will notice

1. **Job title search (search patch).**
   - A search box on the home page searches every country, and the same box on a country page searches that country.
   - It matches the original title, the employer name, and our translated wording in all 10 languages. For example, "nurse" finds a Czech "Zdravotní sestra".
   - Results are listed newest first, not by relevance. Jobs whose source limits who may apply still come after the rest.
   - A job written in another language is found by an English word only where we have translated wording for its title. The FAQ thread measured that at about 23,000 of 180,000 jobs on a test copy.
   - Moldova's jobs can be searched only on Moldova's page, because of that source's terms.
2. **Accessibility and phones (#386).**
   - The browser tab names the page: "Jobs in Czechia | iJobBoard", or the open job's title.
   - Closing a job puts keyboard and screen reader users back on that job.
   - On phones the whole page scrolls, so the footer no longer covers the list and the first job is usually on the first screen.
   - Page buttons wrap on narrow screens.
3. **More job titles in the reader's language (Translation's 15 patches).**
   - About 80 more occupations are translated in all 10 languages: farm work, care, cooking, cleaning, construction, driving, warehouse and factory jobs, and Latvian and Finnish public jobs. Many Czech, Swedish, Dutch, German and Spanish spellings are added too.
   - On 218 unseen live titles this adds about 4 points fully translated and 5 to 7 points partly translated. That is Translation's measurement, not mine.
   - A long title that starts with a known job shows the job translated and the rest as published, for example "Nurse · night shifts, Brno".
   - The label under translated wording changes from "Reviewed wording" to "Translated and checked by AI".
   - Spanish job names show both gender forms.
4. **Signup (#374, #380).**
   - The privacy link says "(in English)" in the other nine languages.
   - The footer link "Usage terms" becomes "Terms of Use".
   - The Spanish screens use "usted" throughout.

## What employers will notice

1. **#374, on the price page.**
   - A line explains where Standard listings sit: "Standard listings appear with the newest jobs in their location and move down as newer jobs arrive. Featured and Spotlight listings stay above them for their whole run."
   - Japan gets a note that its listings can be drafted but not bought yet.
2. **#374, emails.** These start only once John sets the ZeptoMail token:
   - an email for each new application (no applicant name, address or résumé in it);
   - a reminder 3 days before a paid listing ends;
   - support can stop these emails for an address with one command.
3. **#380, signup.** The employer signup box reads "I am 16 or older and have authority to post for the business or organization I represent". Job seekers are unchanged.

## Nothing visible

The off-site backup sends an encrypted copy of the nightly backup to a storage bucket. It stays off until six settings exist.

## Side effects John should know

1. **The FAQ would quote a label that no longer exists.** The FAQ answer about translation names "Reviewed wording", in all 10 languages. Translation's set removes that label. No FAQ patch in this set updates the answer. The FAQ thread has the exact new wording in its notes, but it is not written yet. It must ship in the same release as the Translation set.
2. **Turning on email also turns on résumé deletion.** When John sets the ZeptoMail token, #374 also starts the 24-month résumé rule he approved: a notice, then deletion 30 days later, for job seekers who never sign in again. Nothing is due for about 23 months, because sign-ins have been tracked only since December. Saving the token in Render restarts the site.
3. **The #374 PR description is behind its code.** It describes the alerts and reminders. It does not mention:
   - the opt-out command;
   - the Standard line and the Japan note on the price page;
   - the footer rename;
   - the Spanish "usted" change;
   - the "(in English)" note.

   This is the same gap that pass 38 found after the last release, so the card should use this list, not the PR description.
4. **The Standard line says nothing about the new order from the next release (#387).** The line stays true, because it promises no position. Marketplace has a longer version that mentions jobs with a limit on who may apply (marketplace/standard-line-after-who-may-apply.json, not yet reviewed by Translation). It is not in #374.
5. **Search uses memory and disk on a server that is close to its limit.**
   - FAQ measured the cost on a test copy: about +6 MB steady and +14 MB while building, +27 MB of disk, and a first build of about 7 minutes on the live half-CPU server.
   - Reliability's rule is to release search only after the memory log has given two readings since the restart. Those readings now exist, but I did not check how much headroom is left today.
   - Translation changes rebuild part of the index each time they ship.
6. **Three of these are not yet pull requests.** The search patch, Translation's 15 patches and the backup draft are files only. Each needs a draft PR, and under the push rule that is one push per PR, before a card can name exact heads.
7. **John still has to decide on:**
   - whether to ship job search at all (it was built as a draft for his decision);
   - where the off-site backup goes (his card is open: B2 EU recommended);
   - the ZeptoMail account and token;
   - whether employers must be 18 instead of 16. #380 does not change the age.

## Merge order I recommend

Ship it as one release with one restart, in the order tested above.

1. **#386 accessibility.** First, it needs a merge of main and the one-line site-name fix.
2. **Job title search.** Its patch is built on #386.
3. **#374, then #380.** Each needs a main merge. Marketplace's prepared catalogs fit only if main's tree matches its expected-main-tree.txt.
4. **Translation's 15 patches, together with the FAQ translation-answer fix.** In one release, the search index is built once, already with the new occupations. That matters: FAQ's farm-worker search found 0 Czech farm jobs without Translation's farm occupations. I did not re-run that search with them.
5. **The off-site backup.** It can go anywhere in the order, because it touches only the backup code, and it stays off.

If John wants a smaller release, release #386, #374 and #380 first. They need no new memory and no decision from him beyond the card. Search and the Translation set can then go together later.

## Correction to my list for the next release (pass 39)

#382 at 718f787 also adds John's four approved FAQ answers in all 10 languages: opening dates, lost password and recovery code, invoices and currency, and the services we don't offer. My list named only the FAQ search. The PR description has the same gap.

## Evidence labels

- **D (direct, my measurement):**
  - the combined merge and its tests (693 OK, build, lint, 11 browser checks);
  - "Reviewed wording" in faq.json and the new label in ListingLanguage.tsx;
  - the parts of #374 that its description does not mention;
  - search uses the same ordering as browsing;
  - #382 718f787 includes John's four answers.
- **R (participant reports):**
  - search memory, disk and coverage (FAQ thread);
  - translation gains (Translation thread);
  - the résumé timing (#374 description).
- **I (inference):** in a single release the search index is built once.
- **X (not checked):** today's memory headroom.

## Method note

- **Outbound attempts.** While the browser checks ran, they tried to reach some third-party hosts, and the network refused them. The checks passed anyway.
- **Browser setup.** The browser checks need PLAYWRIGHT_CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium in this container.
