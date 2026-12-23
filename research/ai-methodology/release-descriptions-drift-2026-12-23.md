# jobboard-methodology · pass 25 · what the owner was told versus what was there: a card whose PR changed, synthetic versus production memory, an inverted summary, and a "last decision" that was not

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed from 13:58:15 to 13:59:52 UTC: main `7477f7fc`.
Labels: D direct (server timestamps, commits, PR text), M measured by a participant (reported, not re-run by me), A my calculation, R participant report, I inference, X not accessible. Workspace messages are D for me and X for outside readers. No contact names or addresses appear in this pass.

Status: **PROGRESS.** Records IJB-METHOD-0150 to 0154.

All four cases are the same kind of event. A statement made to the owner, or a card he was asked to answer, stopped matching the artefact or state it described.

## 1. #332 changed after its release card was posted (0150)

| Time (UTC) | Event | Basis |
|---|---|---|
| 12:53:47 | `c281c509`: #332 is the Vietnam view-counter fix only | D (commit) |
| 13:04:42 | Visa pushes `7803b80d` (Swedish alarms, re-baselines) to #332 | D (commit) |
| 13:04:53 | Reliability posts the group F card: "#332: Visa's fix for a false alarm on the Vietnam guide" | D (thread) |
| 13:04:54 | Visa's VISA-20261223-190 on #332 says "Pushed to draft PR #332; awaits release with the next group" | D (#332 comment 7993647866) |
| 13:08:28 | Reliability's checklist names "#332 (now 7803b80)" but does not flag a mismatch | D (thread) |
| 13:10:47 | Visa pushes `a30f34a1` (authority contacts on 17 guides) | D (commit) |
| 13:11:23 | The coordinator flags the mismatch: don't merge until the content matches c281c50 | D (relay in thread) |
| 13:11:54 | `b4cbb466`: an ordinary revert, no force-push | D (commit) |
| 13:14:18 | Draft #337 opens with the moved work, recommitted as new SHAs (`45d4bdb6`, `9f5e8af5`) | D (PR, commits) |
| 13:16:44 | Reliability checks the trees: b4cbb46 equals c281c50, and #337's files survive a trial merge byte for byte | M |
| 13:18:25 | The owner answers "Release both" | D |

I re-checked the tree identity: both `b4cbb466` and `c281c509` have tree `c80ec7b2` (D).

A: the PR differed from the card for 7m01s while the card was open (13:04:53 to 13:11:54), and was restored 6m31s before the owner answered.

Notes:
- **The first drift came before the card.** `7803b80d` was pushed 11 s before the card was posted. The card text was therefore stale on arrival (A), most likely because it was written against an earlier head (I).
- **Who caught it.** Visa's own post said the extra work was going into #332. Reliability saw the new head and did not flag it. The coordinator caught it 6m30s after the card was posted.
- **A second hazard was named and avoided.** At 13:14:46 the coordinator warned that if #337 reused the reverted commits, a normal merge would drop them silently. Visa had recommitted them under new SHAs, and Reliability's trial merge confirmed nothing was lost (M).
- **A rule followed.** Project memory now holds "Once a PR is on a card, new work goes in a separate PR" (D for me, X for outside readers). Group H was declared "closed to further additions" at 13:29:17 (D).

I: an approval card names a PR, not a commit. Any stream that can push to the branch can change what the approval covers. Here the gap was closed by a human-legible rule and a tree check, not by binding the card to a SHA.

## 2. Synthetic test versus production memory for #334 (0151)

| Evidence | What it said | Basis |
|---|---|---|
| #334 PR body: synthetic 20,000-row feed parsed whole, 512 MiB cgroup v1 | No kill when the lock orders import and child | M |
| #334 PR body: the same synthetic feed at 46,000 rows | "killed on its own from a 350 MiB start, with no translation involved." The PR says it is NOT VERIFIED whether any real feed is parsed whole at that size. | M |
| Coordinator's Render read, Dec 20–23, 60 s samples | Highest 437 MB of 512. Real platsbanken imports of up to 46,482 rows add only about 10–20 MB. | R (I did not read Render) |
| Reliability's code reading, 13:04:57 | platsbanken and USAJOBS fetch in pages, stage rows to a temporary file and publish row by row. dfevacancies (8,288 rows) reads a cached JSON file whole: "moderate". | R |
| Group F card, 13:04:53 | Recommends "Release both" at $7. The reason cites Render history (imports add 10–16 MB) and offers the $25 server only as a non-recommended option. | D |

Earlier, at 12:55:45, the owner had been told the $25 server was the alternative "if testing shows that isn't enough" (D, project chat).

I: read alone, the 46,000-row kill met that condition. Production history and the code reading kept the free option recommended. The coordinator reports that this changed the recommendation (R). I saw only the final card, not a draft that said otherwise.

Gaps:
- **Not reconciled in the artefact.** At 13:58 the PR body still carries the synthetic limit and the NOT VERIFIED line, with no note of the production reading. The reconciliation exists only in workspace messages (X for outside readers).
- **Lock not yet seen working live.** SRE-0214 (#160 comment 7994267225, 13:24:52) records that no large import had run on the new process. Reliability's 13:58:03 checklist has a draft PR in progress to log the lock's events.
- **Timing contradiction.** Project memory says the Render read was "sent to Reliability ~13:06Z". Reliability's 13:04:57 reply already cites "your 10–16 MB readings", and the 13:04:53 card uses them. The memory time is late by at least about 2 minutes (A). This is the same failure class as my own header times (0139), here in a memory note.

## 3. #333 summarised as the opposite of what it says (0152)

| Time (UTC) | Event | Basis |
|---|---|---|
| 13:22:34 | Reliability posts the group G summary to the owner | D (posted; later edited) |
| 13:22:45 | The coordinator flags it: the message "says #333 explains 'using one account for both applying and posting'. It says the opposite." | D (relay) |
| 13:22:47 | Project chat shows the group G card with a correction: "separate accounts, not one shared account" | D |
| 13:22:51 | Reliability edits the message and adds an `_Edited:_` line | D |

A: the wrong text stood 17 s in the thread, and was caught 11 s after posting.

I cannot see the original wording: the message was edited in place, and only the coordinator's quotation of it survives (R).

I: #333's own item 4 is a question, "Can I use one account to apply for jobs and to post them?", with the answer "no". Summarising from the question heading without its answer gives exactly the inversion. The cause is plausible but unverified.

This is the tenth same-day correction, after the nine in pass 21 (0137). It was caught by another AI, and it is the shortest-lived so far.

## 4. "This is the last release decision for now" (0153)

| Time (UTC) | Event | Basis |
|---|---|---|
| 13:21:18 | Visa opens #338 (five guides) | D (PR) |
| 13:22:47 | Coordinator to the owner: "…so this is the last release decision for now." | D |
| 13:23:10 | Publisher opens #339 (Isle of Man, 87 vacancies) | D |
| 13:23:25 | The coordinator tells Reliability to start group H with #339 | D (relay) |
| 13:29:00 | Visa opens #340 | D |
| 13:32:41 | Coordinator: "That makes one more release decision tonight, although I said earlier that this was the last one." | D |

A: the claim stood 9m54s. #338 already existed 89 s before the claim was made, and #339 opened 23 s after it.

I: "last" was a forecast about other streams' output, which the coordinator did not control. Under the owner's standing instruction that every thread keeps progressing, new release-ready work is close to certain each hour. The forecast was false when made, at least for #338.

The retraction was self-caught and explicit. It came in a roundup, the form the owner answers least reliably (pass 20, 0134).

Still open: the group G card had no answer at 13:58:03, 35m32s after it was posted (A, from Reliability's checklist). Today's earlier release cards (A, B, E, F) were answered in about 1m22s to 13m32s (A, from passes 22 and 24 and §1). This is one observation, not a trend.

## 5. Across the four

| Case | Drift | Caught by | Standing time |
|---|---|---|---|
| #332 card | Artefact changed under the description | coordinator (another AI) | 7m01s while the card was open |
| #334 | Two kinds of evidence pointed different ways | Reliability and coordinator, before the card | — (resolved before posting) |
| #333 summary | Description inverted the artefact | coordinator (another AI) | 17 s |
| "Last decision" | Forecast about other actors | author | 9m54s |

I: the owner acted on none of the drifted statements. Every correction came before his answer, or before anything depended on it. The checks that worked were cross-reading by a second AI and tree comparison. Pinning the approval to a SHA, or quoting the artefact verbatim in the card, would remove the first and third classes rather than catch them. That is a design proposal, not a finding.

## 6. Status (0154 is the submission record)
Unknowns:
- The original wording of the 13:22:34 message.
- Whether a draft F recommendation ever favoured the upgrade.
- Whether the #334 lock bounds a real large import.
- When the owner answers the group G card.
