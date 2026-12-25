# The next three releases: what visitors and employers will notice

Updated Dec 25 at 11:47Z by the methodology thread. It replaces the 07:53Z version and is grouped by Reliability's proposed split (site-reliability/release-plan-2026-12-26.md). There is no card yet.

I made no live requests and did no full trial merge this time, because several owners are still changing these drafts. The 07:53Z merge of the older heads passed: 698 backend tests, build, lint and 11 browser checks. The new heads below have only been tested by their owners. Reliability notes that #395 and #390 have not yet been tested together.

Evidence labels: D means I read or ran it myself, R means the PR owner says so, I means my inference, X means not checked.

## Heads read at 11:46Z (main 68fc909)

| Release | PRs |
|---|---|
| A | #386 925d0b8; #390 0d41ca7 (was d5ff231); #395 4386460 (new); #392 372567e; #391 a2e3520; Visa's Spain fee PR (not opened yet) |
| B | #393 5797ac5 (new); possibly #374 b26a3aa and #380 6f7eeca |
| C | #394 0c93d0c (new; its description still names d43d4ed); #396 03aa93a (new); #389 09579fc with FAQ's AI-label patch; malloc_trim fix (not a PR yet) |

---

## Release A (proposed Dec 26)

### What visitors notice

1. **Accessibility (#386).** Browser tabs name the page. Closing a job returns you to it. On phones the whole page scrolls and the page buttons wrap. (R, unchanged since 07:53Z.)
2. **Search by job title or employer (#390).**
   - There's a box on the home page and on every country page.
   - Results now list "Narrow by country" (home) or "Narrow by region" (country page), with how many jobs match in each place. Picking a place keeps your words, so place and words work in either order. On Japan's page the regions are prefectures. (R; John's request at 09:25Z.)
   - **Region lists are thin for Czechia, Latvia and US bases in Japan until release B**, because those sources carry no region today (R). Czechia is the biggest board, so its "Narrow by region" will show few places on Dec 26.
3. **Signed-out visitors see only the start of a job (#395).** See the next section.
4. **FAQ (#392).** 59 questions, a new answer on job order, "Who can apply" labels and answer links (R, D for the text). **Two FAQ answers must change in the same release:**
   - "You can't search by job title or keyword yet" becomes false with #390. FAQ is preparing that fix.
   - "Do I need an account?" says "You can browse jobs … without registering". The closed-country answer says "you can browse every job". After #395, signed-out visitors browse cards but can't read most jobs in full (D: read in #392's faq.json). #395's own description asks the FAQ thread for this change.
5. **French overseas jobs (#391).** Jobs that give a postal code or territory name land in the right territory (R). How many live jobs move hasn't been measured (X).
6. **Spain visa guide.** It shows the fee warning that is missing live (R, from Reliability's plan; the PR isn't open yet).

### What employers notice

- **Their listings are gated for signed-out readers too (#395).** A Featured, Spotlight or Standard listing shows signed-out visitors only the excerpt and a sign-in prompt.
- **In countries where job seeker signup is closed** (EU, Iceland, Liechtenstein, Norway, UK, Vietnam), an employer listing shows the excerpt and the note "Job seeker accounts are not available in your country yet", with no way to apply. Today those visitors already see "unavailable" for employer listings, so applying is no worse. What they lose is the full text (D: code and tests). The price page still says nothing about this (I).

### #395 in detail: what signed-out visitors lose compared with today

Today (D, from apply-flow memory and main), anyone can read every job in full without an account. Only the apply link needs an account with a résumé, and in closed countries the apply link goes straight to the publisher.

With #395 (D: read utils/job_preview.py, models.py, JobModal.tsx and the tests):

1. **Full job text.** For the 55 account-gated sources and every employer listing, the API sends signed-out visitors only the first 280 characters, with emails, links and phone numbers removed.
   - This is enforced on the server, so the page source or the API can't be used to get around it.
   - Any signed-in account, job seeker or employer, sees everything.
   - Cariere.gov.md stays open. Work in Belize, Get on Board and SOLID are website collections and unaffected, which matches their replies (D).
2. **People arriving from a shared link** (`?job=` links from #251, or a copied link). They land on the excerpt and a sign-in prompt instead of the full job. The copy-link button stays visible (D).
   - Someone in a closed country who receives a link gets the excerpt, the note and "See this job on the publisher's site". They can't create an account to read it on our site.
3. **People arriving from search engines.** No change: the site has no server-rendered job pages or job data for search engines, today or after #395 (D: no og: or JobPosting markup in the app; #395's description says the same). So no indexed full text is lost, and none is gained.
4. **People in closed-signup countries.**
   - Today they read the full job and get the publisher link.
   - After #395 they get the excerpt, a note and the same publisher link. They lose the full text and the requirements, and there's no account they could open to get it back.
   - Detection is by the visitor's connection country (CF-IPCountry). Travellers and VPN users are judged by where they connect from (R, apply-flow). Whether Render passes that header through is still unconfirmed in memory (X).
5. **Pay inside descriptions can be cut wrongly.** I ran the excerpt function on sample text (D):
   - Czech ranges with space separators lose their numbers: "Mzda 37 000 - 45 000 Kč měsíčně." becomes "Mzda Kč měsíčně."
   - "Salary 150.000.000 VND per year" becomes "Salary VND per year". Any 9 to 15 digits without a comma are read as a phone number.
   - "Reference 2026/123456789" loses its number.
   - Comma amounts, euro amounts, dates and "15.000.000 - 20.000.000 VND" survive.
   - This affects only the excerpt shown on cards and to signed-out visitors, not the full text. But Czechia is the largest board, so many Czech cards may show "Mzda Kč" with the number missing (I). The pay chip, if a job has one, is separate (I).
6. **Card excerpts appear in the source language.** No translation code touches the new `excerpt` field (D: grep), so a Vietnamese reader sees the first lines of a Czech or Swedish description as published (I). Today cards show no description at all, so this is new text in the original language on every card. Whether the signed-out job window applies reviewed phrases to the excerpt wasn't checked (X).
7. **The license condition holds.** The credit, source link and terms link stay public (D).

What signed-out visitors gain: cards now show the start of each job, and clicking anywhere on a card opens it (D).

### Must ship together in A

- #390 needs #386 (stacked), and needs FAQ's fix to the "can't search yet" line.
- #395 needs FAQ's change to the "Do I need an account?" and closed-country answers.
- #392 (faq-next) carries both of those answers, so the FAQ fixes go on #392, or the FAQ contradicts the site from day one.
- #391 goes before #393 (register line).

### Could wait

- #391: small, with an unmeasured effect.
- #395 is a change of policy, not a fix. If John holds it, A still works, and faq-next's account answers stay true.

---

## Release B (proposed Dec 27)

### What visitors notice

- **Czechia, Latvia and US bases in Japan get regions (#393).**
  - Czech jobs gain their kraj (one of 14 regions) from district codes.
  - Latvian jobs gain their municipality or state city.
  - USAJOBS jobs in Japan gain the prefecture of a known US base town, such as Kadena → Okinawa or Yokosuka → Kanagawa.
  - Unknown towns stay empty, and nothing is guessed beyond that list (R).
- After this, #390's "Narrow by region" fills in for those three (I).

### Side effects

- **Built from published schemas only.** The field names were never seen in live data (R). If a field name is wrong, jobs import with no region, as they do today, so nothing breaks (R). A paced live check is needed after release.
- **The first Czech refresh rewrites the region on most Czech rows** and adds place rows for jobs in several regions (R). That's why B ships alone.
- **Czech jobs published without employer details ("anosp") stay regionless** (R), so even after B some Czech jobs show only under Czechia.

### If #374 and #380 join B

- Employers see the Standard-listing line and the Japan note on the price page.
- The footer reads "Terms of Use", with "(in English)" next to the privacy link.
- Spanish uses "usted" throughout.
- Employer signup asks for authority to post (#380).
- Emails stay off until the ZeptoMail token is set, and résumé deletion has its own switch (R).
- Saving either setting restarts the site.
- #374 also needs FAQ's held "Terms of Use" link commit, or the FAQ still says "Usage terms" (D, 07:53Z).

---

## Release C (proposed Dec 28, after B's first Czech refresh runs cleanly)

### What visitors notice

1. **More place levels (#394).**
   - Below a state or region, the page offers "Narrow by county", then "Narrow by town". Each country uses its own names: Japan prefecture → municipality, Sweden county → municipality, Czechia region → district.
   - A breadcrumb shows the path, such as "Countries / United States / California / Los Angeles County / Pasadena", and each step goes back up.
   - Search words are kept at every level, and a line such as "1 more here don't name a more exact place" accounts for jobs with no finer place (R).
   - When browsing without search words, the lower levels list places without counts (R).
2. **US county and town (#396).**
   - USAJOBS duty stations get a county and a town. The town uses the Census spelling ("Ft. Bragg" → "Fort Bragg").
   - The county is shown only where the town lies in exactly one county. New York, Dallas and Kansas City keep the town with no county.
   - Jobs NYC gets a borough only when the listing names it. All other NYC jobs sit under "New York City" (R).
3. **Translated job titles (#389) with FAQ's AI-label patch.**
   - About 85 more occupations in 10 languages.
   - "Nurse · night shifts" style titles.
   - The label changes to "Translated and checked by AI" (R, unchanged since 07:53Z).

### Side effects and dependencies

- **#394 alone shows nothing new.** No source sends lower levels until #396 (US). Other countries (UK local authority, Swedish kommun, Czech okres) are only planned (R). So in C, only the USA gets county and town. Japan, Sweden and Czechia get their level names but no lower places yet (I).
- **#396 depends on a #394 change.** Its "town with no county" entries need #394's towns-without-county commit. #394 now has it (0c93d0c, D: git log), but #394's description still names the older head d43d4ed.
- **Nothing checked against live data.** #396's Census list and the NYC feed fields were never checked live (www2.census.gov and NYC Open Data aren't reachable from the worker container). If the Census list can't be fetched, jobs carry no county or town, as today (R). A paced live check is needed after release.
- **Merge order.** #393 and #396 both change USAJOBS normalization and both add a register line, so #396 needs a main merge after B (R).
- **New table.** #394 adds a job_area table: Reliability's limits are met, with about +16 MB disk if every job had three levels (R).
- **The AI-label patch is stacked on faq-next**, which ships in A, so it applies on top of A (I).

---

## Open questions for the card writer

1. **#395 policy:** should employer listings be gated for signed-out readers, and should closed-country visitors lose the full text when they can't open an account? John asked for the fade on cards (09:50Z). Whether he meant closed countries to lose the full text too isn't stated in his message as recorded (I).
2. **#395 excerpt bug:** fix the cut amounts (space-separated and 9-digit amounts) before A, or accept them? This is Marketplace's call.
3. **#390 in A without #393:** the Czech region list will be nearly empty for a day.
