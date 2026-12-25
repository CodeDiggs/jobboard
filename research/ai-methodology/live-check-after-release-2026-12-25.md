# Pass 43: live site against the release list, 2026-12-25

Stream jobboard-methodology. Researcher: the AI platform (N-01). Observed main 68fc909. Coordinator relay 03:43:22Z.

Done by the methodology thread. I made 14 single requests to ijoboard.com, at least 10 seconds apart, with no bulk calls and no sign-in or agreement. Main is 68fc909.

## Matches the list

- **#387, who may apply and job order.**
  - US page 1 shows 20 Jobs NYC listings, none with a limit (14,258 US jobs in total).
  - Pages 150, 400 and 713 are all USAJOBS, each labelled "us-citizens" or "us-federal-groups".
  - Japan page 1 is all local jinji jobs, and Netherlands page 1 is werkennl jobs with no limit.
  - The live script bundle carries "Who can apply", "US citizens and nationals only", "Only certain groups, such as US federal employees and veterans", "EU citizens only" and "Dutch nationals only", 10 times each (one per language).
  - A job's details (USAJOBS id 102) return support_facts ["us-citizens"].
- **#382, FAQ search.**
  - The search box is on /faq, and the tab title is "Frequently asked questions · iJobBoard".
  - "refund" in English returned listing answers.
  - "quên mật khẩu" in Vietnamese put "Nếu tôi quên mật khẩu thì sao?" first and the lost-recovery-code answer third.
  - "buscar trabajo por título" in Spanish returned job-search help answers.
  - The results page title names the query.
- **#382, John's four answers.** These are live: the opening date for accounts, the recovery code, invoices and currency, and the services we don't offer. Each topic appears in the English FAQ.
- **#378.** The wrong "not available in all regions" line is gone from the English FAQ.
- **#383.** The Malay "Kontrak bertempoh" label is in the live bundle.

## Different from my list

1. **My side effect (a) was wrong about the US board.**
   - I wrote that almost every US job is from USAJOBS. That was based on Marketplace's Dec 23 note that all 14,023 US jobs were USAJOBS.
   - Live, US page 1 is entirely Jobs NYC (City of New York) jobs, which carry no limit, so they now come first.
   - The unrestricted group is under 150 pages (fewer than about 3,000 jobs). I did not count it exactly.
   - **What a reader notices:** an American visitor now sees New York City jobs first, not federal jobs.
   - **For employers:** a Standard listing still goes above every USAJOBS job, but it competes on recency with New York City postings. Marketplace's pace figure (1,008 USAJOBS arrivals in 18.7 h) no longer describes page one.
2. **The FAQ still says "Reviewed wording".** That matches the label listings show today. It becomes wrong only when the Translation set ships, which is already known and planned.

## Not checked (no request spent)

- The six EU agencies' jobs (#376).
- The Headcount Vietnam heading.
- The Isle of Man guide (#377).
- The eight new guide languages (#385). Visa checked two guides.
- Billing, the main pages and the site name. Reliability checked these.

## Evidence labels

- **D:** the live API responses, the bundle strings and the FAQ pages listed above.
- **R:** the coordinator's report that the release went live at 01:10Z, and the checks done by Reliability and Visa.
- **I:** that Marketplace's "all US jobs are USAJOBS" premise was already wrong on Dec 23, rather than Jobs NYC being added since. Not verified.
