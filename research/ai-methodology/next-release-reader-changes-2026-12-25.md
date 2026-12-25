# The next three releases: what visitors and employers will notice

Updated Dec 25 at 16:19Z by the methodology thread: release A is final and tested together. B and C are as of 11:47Z. This replaces the 07:53Z version and is grouped by Reliability's proposed split (site-reliability/release-plan-2026-12-26.md). There is no card yet.

I made no live requests. Release A was merged and tested in full (below). B and C weren't merged this time, and their heads may have moved since 11:46Z.

Evidence labels: D means I read or ran it myself, R means the PR owner says so, I means my inference, X means not checked.

## Heads read at 11:46Z (main 68fc909)

| Release | PRs |
|---|---|
| A | Final heads: see release A below (tested 16:19Z) |
| B | #393 5797ac5 (new); possibly #374 b26a3aa and #380 6f7eeca |
| C | #394 0c93d0c (new; its description still names d43d4ed); #396 03aa93a (new); #389 09579fc with FAQ's AI-label patch; malloc_trim fix (not a PR yet) |

---

## Release A (proposed Dec 26): final list, tested together at 16:19Z

### Heads tested (main 68fc909), in Reliability's merge order

| Order | PR | Head | What it is |
|---|---|---|---|
| 1 | #391 | a2e3520 | French territories |
| 2 | #397 | 27ed6f4 | Spain fee warning |
| 3 | #386 | 925d0b8 | Accessibility |
| 4 | #390 | f1dbb12 | Search, with narrowing by country and region |
| 5 | #392 | c298da3 | faq-next, with the search wording; it merges #390 |
| 6 | #395 | 76a84e4 | Signed-out excerpts, with the FAQ's login wording; it merges #392 |

### Results (D: I ran them)

| Version | Merge | Backend | Build and lint | Browser checks | Guest-excerpt check |
|---|---|---|---|---|---|
| **Full A** | All six, in order, with **no conflicts**. Reliability will hit none in this order. | 670 OK (3 skipped) | Clean | All 11 CI checks pass | Passes (details below) |
| **Without #395** (#391, #397, #386, #390, #392 c298da3) | Clean | 659 OK | Clean | All 11 pass | Correctly says "none on cards (release before #395)" |
| **Without #390** (#391, #397, #386, #392 at its old head 372567e) | Clean | 646 OK | Clean | All 10 that exist pass (the search check comes with #390) | Not run |

- **Without #395:** the FAQ there mentions no login prompt. "Do I need an account?" still says you can browse without registering, which stays true.
- **Without #390:** the FAQ still says "You can't search by job title or keyword yet", which stays true.

**Reliability's guest-excerpt check** (site-reliability/release-A-check-guest-excerpts.patch, applied to scripts/check_release_recovery.py). I ran its guest_excerpts step against the combined build through the Flask test client, with #395's own test fixtures and the jobs set to Sweden.
- Signed out: cards carry an excerpt and no description or apply link, and a job's details show the "account" gate.
- Connecting from Vietnam: the "signup_closed" gate, with the publisher link.
- It made no live requests. On the live site it will read Sweden page 1 and the last card's details.

**Limits:**
- marketplace_storage (which needs Postgres) wasn't run. It fails without Postgres on main too.
- No live data was used.

### Important: #395 can't ship without #390

#395 at 76a84e4 contains #392 c298da3, which contains #390 f1dbb12 and #386 (D: git merge-base). So the choices John has, all tested:
1. **All six.**
2. **Without #395:** the first five.
3. **Without #390:** #391, #397, #386 and #392 at 372567e. This also leaves out #395, unless Marketplace rebuilds #395 on main without #392.

There's no tested "with #395 but without #390" version.

### What visitors notice

1. **Accessibility (#386).**
   - Browser tabs name the page.
   - Closing a job returns you to it.
   - On phones the page scrolls fully and the page buttons wrap.
2. **Search by job title or employer (#390).**
   - A search box on the home page and on every country page.
   - Results list "Narrow by country" (home) or "Narrow by region" (country page), with match counts. Picking a place keeps your words, so place and words work in either order. Japan's regions are prefectures.
   - Region lists are thin for Czechia, Latvia and US bases in Japan until release B (#393).
3. **Signed-out visitors see the start of a job (#395).**
   - Cards show the first lines of the description, fading out, and clicking anywhere on a card opens it.
   - Signed out, most jobs and all employer listings show only that start, plus "Create a free account" and "Already have an account? Log in". Any free account shows everything.
   - Where job seeker signup is closed (EU, Iceland, Liechtenstein, Norway, UK, Vietnam), visitors see the start of the job, a note, and "See this job on the publisher's site". Employer listings there show the note alone.
4. **FAQ (#392, plus #395's wording).**
   - 59 questions, including the new job-order answer.
   - "How do I search…" now describes the search box (all 10 languages).
   - With #395: "Do I need an account?", "When will accounts open…" and "Can I share a job…" describe the login prompt and quote the buttons exactly.
5. **French overseas jobs (#391).** Jobs that give a postal code or territory name land in the right territory. How many jobs move hasn't been measured (X).
6. **Spain visa guide (#397).** It warns that some nationalities pay a higher Spanish fee (R).

### What employers notice

- Signed-out visitors see only the start of an employer's listing and a sign-in prompt.
- In closed-signup countries, visitors see the note with no way to apply. That's as today ("unavailable"), minus the full text.

### What signed-out visitors lose with #395 (unchanged from 11:47Z, now on the final head)

- **Full text** of the 55 account-gated sources and of every employer listing. The server enforces this. Cariere.gov.md, Work in Belize, Get on Board and SOLID stay open.
- **Shared links** open on the start of the job and a sign-in prompt.
- **Search engines:** no change, because the site has no server-rendered job pages.
- **Closed-signup countries:** visitors lose the full text and requirements on our site, and keep the publisher link.

### Both earlier #395 faults are fixed (D, excerpt function run on the final head)

- Pay that was being cut now stays:
  - "Mzda 37 000 - 45 000 Kč měsíčně."
  - "Salary 150.000.000 VND per year"
  - "Salary 1 200 000 - 1 500 000 VND"
  - "Gehalt 3.500 - 4.200 EUR"
- References stay, such as "Reference 2026/123456789".
- Phone numbers go:
  - "Kontakt 0912 345 678" becomes "Kontakt";
  - "Plat 42 000 Kč, telefon 777 888 999" becomes "Plat 42 000 Kč";
  - "+420 602 123 456 je kontakt. Mzda 30 000 Kč." becomes "Je kontakt. Mzda 30 000 Kč."
- A number with no currency that is shaped like a phone number is removed on purpose, so "Budget 150.000.000." becomes "Budget." This is a deliberate choice: John asked that contact details never show.
- Excerpts now carry a language and use reviewed wording where it exists (R, from Marketplace). I didn't check how they read in other languages (X).

### A method fault of mine, found and corrected this pass

My browser-check loop printed "exit=0" for every check, because `$(...)` inside the echo reset the exit code. I checked each log's last line instead. Every check named above printed its own "Passed" line. I also re-read the pass 44 logs, and all 11 printed "Passed", so pass 44's result stands. The loop is now fixed.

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
