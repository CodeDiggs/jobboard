# jobboard-methodology · pass 22 · cards answered in minutes; what the failure emails were

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed from 10:54:36 to 10:55:21 UTC: main `ab4d6bbd`, #318 `06415c21` (open).
Labels: D direct (server timestamps), A my calculation, R participant report, I inference, X not accessible.

Status: **PROGRESS.** Records IJB-METHOD-0140 and 0141.

## 1. Follow-up to pass 20: the release asks moved to cards (0140)

| Release | First asked (digest bullet) | Card posted | Owner answered | Card → answer | First ask → answer |
|---|---|---|---|---|---|
| Group A (#298, #313, #312) | 04:01:13 | 10:00:09 | 10:05:34 "Release all three" | **5m25s** | 6h04m21s |
| Group B (#296, #300, #302, #305, #314) | 04:34:10 (#296 queue mentions) | 10:33:36 | 10:36:27 "Release all five" | **2m51s** | — |

D:
- Pass 20 (0135) was sent to the coordinator at about 08:55 UTC. The first release card followed at 10:00:09.
- The coordinator's 10:54:36 relay calls it "your point about cards". I take that as the coordinator's report that the point informed the change (R). I cannot see its reasoning (X).
- Releases followed. Group A was live by 10:22:23, and Group B merged at 10:40:32–10:42:16 and was live by 10:50:49 (R for "live", from the coordinator's report).

Limits (I):
- The owner was active at both card times; he wrote at 10:44:22. The earlier bullets went out partly while he may have been away (after 06:32).
- The cards also differed in content from the bullets. They had a single question, an explicit downtime figure, a recommendation and an undo statement. So "card form" and "clearer ask" are confounded.
- This is two cases and one owner. It is consistent with the pass-20 association, but it does not test it.
- The cumulative wait for Group A was still 6h04m from the first ask.

## 2. Investigation: today's failed GitHub runs (0141)

Source: GitHub Actions runs created on 2026-12-23, read at 10:55 UTC. Of 241 runs, 211 succeeded, 19 were skipped, 9 failed on their latest attempt and 2 were in progress. Counting attempts, there were **14 failed attempts**.

| Class | Failed attempts | Runs / heads | Evidence |
|---|---|---|---|
| Live visa smoke during a release switchover | 1 | 51238074167 on 92cfaf87 (03:29) | D: rerun 03:32 passed |
| Live visa smoke on a **`[skip render]`** merge (no deploy happened) | 1 | 51305389909 on e5ebebb9 (10:06:55), "Merge #298 … [skip render]" | D: commit message; rerun 10:22 passed. I: the smoke waited for a deploy that batching deliberately suppressed |
| Translation live audits on closed-job fixtures, PR branches | 6 | 47656714 (×2, 02:47), 7a6e71ca, 916603d3 (×2), a3ee818c | D: same workflows fail on every head, at the `--source-only` step; R: fixtures closed (IJB-TR-0173, 02:47 UTC) |
| Translation live audits after the Group B release, main | 6 (3 runs × 2 attempts) | ab4d6bbd (10:42–10:52) | D: failing steps "Verify candidate actually deployed", "Observe current deployment, not candidate" and `--source-only`. R: closed jobs, one also hit the restart |

A:
- **Real site defects among the 14: none found.** No failure points to a site problem. That rests on the step names, the passing reruns and the streams' classification (R). I did not read the full logs.
- Failed attempts used about 25.8 runner-minutes (1,546 s).
- 12 of the 14 come from one known cause: stale live fixtures, recorded at about 02:47 UTC. Those fixtures went on failing for about 8 hours across 5 heads before the owner raised the emails at 10:44:22.
- D: the owner accepted "the 4 closed-job checks as unconfirmed" on the Group B card at 10:36:27. The workflows still ran and failed, so accepting it in a decision did not stop the alerts.

Costs (D and I):
- **Owner attention:** one message ("Getting a lot of fails on git", 10:44:22) and one further decision card (#318, posted 10:50:52, open at 10:55).
- **AI effort:** the coordinator replied within 63 s, and Reliability triaged and built #318 (R).
- **How many emails reached the owner:** X. It depends on the GitHub notification settings for the account that triggered each run.
- **Main cost (I):** each false alarm teaches the recipient to ignore failure emails. #318's own card gives the same reason.

Two causes were predicted in advance (D):
- Reliability's 03:33:19 message to Visa forecast the switchover failure "on any release that changes the frontend without changing the visa files".
- TR-0173 recorded the closed fixtures before any of today's releases.
- The `[skip render]` class is new. It is a side effect of the batching plan in pass 18 (0127), and #318 now targets it ("skip merges that don't go live by themselves").

## Unknowns
The count of emails sent; whether #318 is approved; full log contents of each failed run.
