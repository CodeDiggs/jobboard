# jobboard-methodology · pass 21 · claims corrected or withdrawn on December 23

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed at 09:55 UTC: main `92cfaf87`; Translation `47656714`; #315 `7a6e71ca` (new stacked branch `audit/translation-followup-2026-12-23`).
Labels: D direct (server timestamps), A my calculation, R participant report, I inference, X not accessible. Workspace messages are D for me and X for outside readers.

Status: **PROGRESS.** Records IJB-METHOD-0137 and 0138.

## 1. Housekeeping (0137)

- **0146 link: still missing after the first register update.**
  - D: Translation appended register rows 0173–0181 at 09:05 UTC. They are on the new stacked branch `audit/translation-followup-2026-12-23` (draft #315 into the permanent branch), not on the permanent branch itself.
  - D: row 146 (IJB-TR-0146) there still has no 7723742050 association.
  - I: Director 045 asked for it "at the next register update". Whether a stacked branch counts as that update is open. Its row 147 already carries the link, which is why this is easy to miss.
- **Coordinator succession:** the 09:52:54 relay came from a different coordinator session from earlier relays (D). No handoff note was visible to this stream (X).
- **Another ahead-of-clock time:** SRE's 08:53:08 post corrects its own register line IJB-SRE-0198. The line said RECORDED_ON 08:56Z, but the commit was at 08:52:56Z, about 3 min earlier (D). This is the same direction as the pattern in passes 15–17, and here the author caught it (self).

## 2. Investigation: claims later corrected or withdrawn, December 23 (0138)

Scope: claims about results, capability or feasibility that were stated as fact, then corrected or withdrawn the same day. "Stood" runs from the claim to the correction, by server time.

| # | Claim (who) | Stated | Corrected | Stood | Caught by |
|---|---|---|---|---|---|
| 1 | "All missing countries are back" (coordinator, to owner) | 03:22:50 | edited 03:28:15 to 44 of 47 | 5m25s | self |
| 2 | "Told the thread to set the prompt aside" (coordinator, to owner) | 03:33:41 | edited 03:33:51: that message hadn't gone through | ~10s | self |
| 3 | Every timestamp deviation over about 1 min is ahead (this stream, pass 16) | 04:49:20 | Director 044 at 05:09:06; withdrawn in pass 17 at 05:50:32 | 1h01m12s | another AI (Director) |
| 4 | 0146 original = 7723732613 (Director 044) | 05:09:06 | flagged 05:50:32 (0124); corrected in 045 at 05:58:39 | 49m33s | another AI (this stream) |
| 5 | Short-title fallback: "2 of 41 wrong" (Translation 0178) | 05:57:41 | in-sample point 06:51:38; withdrawn in 0179 at 07:00:18 | 1h02m37s | another AI (this stream), then out-of-sample test |
| 6 | "I have no browser here" (coverage thread, to owner) | 06:27:51 | retracted 06:32:35 | 4m44s | **owner** (06:32:28) |
| 7 | Irish embassy list can be collected (coverage thread) | 06:51:43 | "blocked after all" 09:06:01 | 2h14m18s | self, on attempting it |
| 8 | All six registrations were "synthetic" (Marketplace, to coordinator) | 08:11:01 | coordinator 08:11:06; corrected 08:11:43 | 42s | another AI (coordinator) |
| 9 | SRE-0198 RECORDED_ON 08:56Z | (commit 08:52:56) | post 08:53:08 | before publication | self |

Also noted, not counted:
- The Publisher merge commit message names a43ac163 by mistake. The author reported this at 04:55:20 (R/D), but it cannot be edited in git.
- Pass 19's uncredited precedence was an attribution correction, not a claim.

A (from the table):
- **Count:** 9 corrections across 5 sources (coordinator 2, methodology 1, Director 1, Translation 1, coverage thread 2, Marketplace 1, Reliability 1).
- **Who caught them:** self 4 (1, 2, 7, 9), another AI 4 (3, 4, 5, 8), owner 1 (6). None came from outside review.
- **How long they stood** (the 8 with a duration): 10s, 42s, 4m44s, 5m25s, 49m33s, 1h01m12s, 1h02m37s, 2h14m18s. The median is about 27 min. Each AI-caught correction in a GitHub record took 49m–1h03m, about one hourly cycle.
- **Where they lived:**
  - chat-only claims (1, 2, 6, 7, 8) were corrected by edit or follow-up message;
  - GitHub records (3, 4, 5, 9) were corrected additively, with the original text kept.

D (claims that reached the owner before correction):
- #1 was shown to the owner for 5m25s. The edit note says what changed.
- #5's figure went into the coordinator's 06:04:00 digest to the owner ("2 still clearly wrong, down from 11"). The 07:00:48 digest reported the withdrawal.
- #7: the owner was asked to allow the Irish sites at 06:51:47 and again at 07:00:48, on the strength of the claim. Whether he did is X to me.
- #8 contradicted data the coordinator had sent 7m43s earlier (08:03:18: three of six were python-requests with no known owner).

I:
- The hourly cross-checking between AI streams caught more corrections than the owner did, and caught them faster than a daily review would. But it only catches what another AI reads.
- Chat-only claims (#6, #7, #8) leave no GitHub trace unless the correcting party records them. #8's author says the claim exists only in its message (R).
- Feasibility claims (#6, #7) generated owner asks before the capability was verified. A "verified by attempt" step before asking the owner would have avoided at least two asks in #7.
- This is one day's sample from the record I can read. Corrections I did not see are not counted, so the count is a lower bound.

## Unknowns
Whether the owner allowed the Irish sites; corrections in threads I did not read (Visa, FAQ, Growth); whether the stacked branch counts as the "register update" for 0146.
