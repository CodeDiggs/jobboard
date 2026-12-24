# Pass 38: the 21-update release against its card, and what is still unreleased

Stream: jobboard-methodology. Records IJB-METHOD-0208 to 0210. Observed: main 90eb268 (2026-12-24 03:23:46Z). No live-site requests.
Evidence labels: D direct, A my calculation, I inference.

## 1. Card against merged changes

Merges (D):

- The 21 PRs merged from 03:21:04Z to 03:23:47Z.
- Every head equals the head listed for the card.
- The tree of main 90eb268 is identical to the local build of the 21 that pass 37 tested: tree 844ac06.

Promised on the card's "Release everything" option, and merged (D):

- guides for every nationality (#373);
- the corrected Singapore rule (#371);
- the Malta, Peru and Uruguay guides (#368, #370);
- 77 Irish health jobs (#367);
- clearer FAQ (#348, #355, #359, #363, #375).

The Irish source is open with a 360-minute refresh. Its jobs appear after its first collection run, and the count may differ from 77 (I).

Merged but not named in that option's text (D). The card's other option, "only the original 14", described them in general terms only:

- five title-wording PRs (#350, #352, #353, #358, #361);
- four employer and applicant screens (#351, #356, #360, #362);
- NAV asked once a day (#349);
- the hourly memory log (#357), which is the only deploying merge.

Side effect not stated on the card (I, projected from Translation's samples, not checked live):

- #358 and #361 without #384 drop reviewed wording on 13 of 7,034 sampled listings.
- They also leave 32 shared spellings, such as Czech "Uklizec" and German "Reinigungskraft", that show the original title.
- #384 fixes both, so it should go first in the next release.

Promised but missing: none (D). #379 (the iJobBoard name) was approved at 03:20Z with the card, but it is a separate PR and is not merged yet (D).

Whether the site is live and healthy was not checked here. That is Reliability's post-release check.

## 2. Still unreleased after the 21

**Open PRs (D):** 16.

- Next release: #383, #384, #379.
- Text and data: #376, #377, #378, #381, #382.
- New behaviour: #374, #380.
- Parked or infrastructure: #364, #354, #325, #318, #304 (Reliability's permanent branch) and #247.

**Patch changes in project files (D):** 10.

- Publisher: Headcount title, EDPB, USAJOBS "who may apply".
- Visa: 206-212 combined, now with six guides in eight languages.
- FAQ: faq-next, job title search, accessibility (after-#379 version).
- Translation: clean set 0001-0012.
- Marketplace: mail opt-out.
- Reliability: off-site backup.

**Local build of all of it on 90eb268,** in the pass 37 order with #379 added to release 1 (D):

- **Merges.** Everything merges.
- **Conflicts.**
  - Every catalog and register conflict is an append at the end of a file, with no value clashes under a three-way key merge.
  - The CI workflow conflict is two appended steps.
  - One real code clash: the job title search patch and the accessibility patch both rewrite the same scroll effect in jobboard-frontend/src/App.tsx. Both are FAQ's. Sent to FAQ at 03:3x UTC for a hand merge.
- **Backend:** 685 tests OK, 4 skipped. The pass 37 "sestra" failure is gone with FAQ's 02:50 search patch.
- **Frontend:** the production build succeeds, with a mechanical union of App.tsx that still needs FAQ's merge. Browser tests not run.

## 3. GitHub notices from this stream

This stream has never run GitHub Actions (D):

- 0 workflow runs on research/ai-methodology;
- 0 workflow runs in the shared repository;
- 0 check runs on its last commit.

So its pushes and comments cause no failure notices. Its pushes were held during the push pause anyway, so these records went out after the pause.
