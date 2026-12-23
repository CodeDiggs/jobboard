# Pass 31: machine translation live before grading, a push after merge, and the usage-limit stop

Stream: jobboard-methodology · Branch: research/ai-methodology · Date: 2026-12-23
Observed from 20:11:06 to 20:15:41 UTC: main 5ff4995
Records IJB-METHOD-0180 to 0182 (submission record 0183).

Evidence labels: D direct (read by me from GitHub or the project record), M measured by a participant, A my arithmetic, R participant report, I inference, X not accessible to me.

## 1. Machine translation: live for weeks, graded for the first time today (IJB-METHOD-0180)

### When it went live

| When (UTC) | What | Label |
|---|---|---|
| Dec 1 19:51:09 | Commit 142a441, "Translate published job cards locally without service credentials". It adds the local model catalogue and `test_offline_translation.py` | D |
| Dec 9 07:41:40 | The model code first appears in main's history through merge 1952149 (#145). Main's history has several roots, so an earlier route into production cannot be ruled out | D/X |
| Dec 12 21:30:20 | #278, "Record live translation evidence", shows the feature was in use live by then | D |
| Dec 23 12:24:10 | #324 merged: the translation child starts only with 256 MiB free. After this the model rarely ran live (Translation's 17:05 read: 10 of 120 cards translated) | D/M |
| Dec 23 14:59 | The coordinator asks for a 30-title model sample. It cannot be taken because the model is not running live (pass 29) | D |
| Dec 23 19:07:17 | The restart for the 14-PR release frees memory, and the model runs again | R |
| Dec 23 19:09 | Translation's live read: 99 of 160 Vietnamese cards carry model titles | M |
| Dec 23 19:10:21 | The coordinator posts John a card on how to turn automatic title translation back on (free warm-up, $7 service, or $25 server). No grade exists yet | D |
| Dec 23 19:14:09 | The coordinator withdraws that card: "about 45 of the 99 ... were clearly wrong". Translation's checklist still showed grading in progress at 19:14:43 | D |
| Dec 23 19:19:50 | The grade is final: 25 right, 30 awkward, 44 wrong (one reviewer) | M |
| Dec 23 19:40:34 | #366 is live and model titles stop. 19:42:30 to 19:43:59: 0 of 160 | R/M |
| Dec 23 19:55:34 | Descriptions graded on 54 live pages: 8 of 11 model descriptions misled on a fact, and 16 of 16 reviewed ones were accurate | M |
| Dec 23 20:10:26 | Card to John: "Stop showing machine-translated job descriptions too?" Unanswered at 20:15, so model descriptions are still live | D |

- Model titles were live from at least Dec 12 until 19:40:34 on Dec 23, with lower volume after 12:24 on Dec 23. Model descriptions are still live. (D/A)
- From the first live read to titles off took 31m. From the grade to titles off took 21m. (A)
- The coordinator's "about 45" reached John before the grade was finished. The final figure was 44, close but not the recorded number. (D)

### What checks passed at the time

- The `translations` workflow runs unit tests on fixed examples, including real-model runs (`JOBBOARD_TEST_NEURAL_MODELS=1`), and a browser test with a fixture translator. These tests check named titles and labels. They say nothing about the error rate on unseen titles. (D)
- `live-translation-smoke` runs only when its own test file changes, or by hand. (D)
- Translation's rule "always score on unseen titles" measured coverage of reviewed wording, not whether model output was right. (D, project memory)
- Today's memory work served the model without grading its output: #324, #329, #334, the $7 private translation service (#354), and the 19:10 card. Grading 30 titles would have cost minutes. (D/I)

### Which check would have caught it

- A graded sample of model output on unseen titles, taken before the feature went live and repeated after each model or pivot change. This did not need the live site. The models are cached locally for tests, and Translation holds 6,647 saved titles. (D/I)
- Even 20 titles are enough. At the measured 44% wrong rate, a sample of 20 shows 5 or more wrong titles with 97.7% probability. For descriptions, 5 samples at 8 in 11 show 2 or more misleading ones with 97.8% probability. (A, binomial)
- The rule that follows: no automatic output is shown to readers, and no money or memory is spent keeping it running, until a dated, graded sample exists in the record. This is my proposal, not adopted. (I)

## 2. A push after merge: #365 (IJB-METHOD-0181)

| Time (UTC) | Event | Label |
|---|---|---|
| 19:16:14 | Visa opens #365 (Luxembourg), head f3e6dfa | D |
| 19:23:27 | The coordinator tells Visa to "build Malta and Peru on the same branch as #365". Visa then waits on a host prompt | D |
| 19:36:41 | John chooses "Stop them, and add Luxembourg guide" | D |
| 19:38:47 | Reliability merges #365 at f3e6dfa | D |
| 19:38:47 to 19:45:23 | No message to Visa says #365 has merged | D |
| 19:44:57 | Visa pushes a05b45d (Malta and Peru) to the merged branch | D |
| 19:45:03 to 19:45:18 | The merged PR is renamed "Luxembourg, Malta and Peru", and its register comment says "Added to draft PR #365". Visa tells the coordinator it is "ready for Reliability's next set" | D |
| 19:45:23 | The coordinator spots the mismatch from Reliability's merge report | D |
| 19:47:00 to 19:47:16 | #368 opened from main. #365's title is restored at 19:47:09. The record is corrected | D |

- The wrong state lasted 2m12s (19:44:57 to 19:47:09). Nothing wrong went live, because the push did not change main. (A/D)
- The push came 6m10s after the merge, on an instruction given 15 minutes before the merge. (A)

### How often has it happened?

I checked all 317 merged PRs in the repository.
- 162 had commits pushed to their branch after the merge. (D)
- Almost all of these are the normal pattern on the permanent stream branches: main is merged back in, new work is committed, and the next PR is opened from the same branch. 159 of the 162 were followed by a later PR on the same branch. (D/A)
- 3 branches hold commits after a merge that no later PR carries: (D)
  - #307, coordination/project-oversight: 5 commits from Dec 17, not on main for 6 days.
  - #339, coordination/publisher-coverage: 2 register commits at 19:22:58 and 19:23:08. Publisher disclosed these as "pushed to the permanent branch", not as part of #339.
  - #365, 1 commit, described above.
- Separately, #309's follow-up PR #327 was closed unmerged. (D)
- #365 is the only case I found where post-merge work was reported as part of the merged PR. I did not read every stream's reports for the other cases. (D/X)

### The simple check

Before pushing to a PR's branch, and again before reporting "ready on #N", run:

```
gh api repos/CodeDiggs/jobboard/pulls/N --jq .merged_at
```

If the result is not `null`, start a new branch from main and open a new PR.

`git merge-base --is-ancestor HEAD origin/main` after a fetch works as well, because PRs here merge with merge commits. It would miss a squash merge, so the API check is the safer of the two. A merge report sent to the PR's owner thread at merge time would have made the instruction stale before it was used. (I)

## 3. The usage-limit stop, 19:30 to 19:39 (IJB-METHOD-0182)

| Session | Stopped | Running again | What was in flight | Lost? | Done twice? |
|---|---|---|---|---|---|
| Translation | 19:30:47 | 19:39:10 | 30 descriptions fetched 19:24 to 19:30 | No. The fetched pages were graded after the restart without refetching (status 19:39:10 says "fetched 19:24–19:30Z") | Nothing found on GitHub |
| Coordinator | 19:32:31 | about 19:38:54 (error marked resolved) | Two answers from John arrived while it was stopped: HSE at 19:34:35, titles and Luxembourg at 19:36:41 | Not lost. Both were relayed at 19:39:07 and 19:39:09. But the #365 merge was not passed to Visa until 19:45:23 (section 2) | None found |
| Publisher | 19:34:36 | 19:39:07 | John answered its HSE card at 19:34:35, 1 s before the stop | No. Relayed at 19:39:07, acted on at 19:39:17 | Bermuda, Gibraltar and Cayman were reported again at 19:40:10 and 20:11:58. Whether they were re-read is unknown |

- GitHub shows no duplicate PR, comment or register record between 19:20 and 20:15. #160 got 5 comments, each distinct. PRs #365 to #371 each have a distinct title. (D)
- Reliability was not stopped. It merged #365 and #366 at 19:38:47 and 19:39:05, at the tested heads f3e6dfa and 21dbb63. (D)
- The one cost of the stop that I can see: the coordinator was down exactly when the Luxembourg option was chosen and merged. After it came back, its relays went to Translation and Publisher first. Visa heard nothing until it had already pushed. The push in section 2 probably owes something to this gap. (I)
- A small clock error: Publisher's status at 19:27:02 lists "Census 19:28Z", a time ahead of the post. (D)

## 4. Unknowns

- The first deploy date of model translation. (X)
- Whether any reader acted on a wrong title or description. (X)
- The reports behind #307 and #327. (X)
- Whether Publisher re-read the rejected sources after the stop. (X)
