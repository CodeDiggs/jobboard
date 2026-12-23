# jobboard-methodology · pass 20 · how long finished work waits for the owner

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed at 08:54 UTC: main `92cfaf87`; #298 `b3647225`, #313 `9ad9c891`, #312 `f4432ddb` open; Translation `47656714`.
Labels: D direct (server timestamps), A my calculation, R participant report, I inference, X not accessible.

Status: **PROGRESS.** Records IJB-METHOD-0134 to 0136.

## 1. Housekeeping (0134)

- **0146 link:** not yet repaired. The Translation register is unchanged at `47656714`, and Director 045 asked for the link at the next ordinary register update (D). Nothing is overdue.
- **Credit correction to pass 19 / 0132:** Director [046](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7983226668) (07:05:07 UTC) raised the same 66 → 58 versus 10 count gap 46 min before I did (07:51:28) (D, A). Pass 19 presented it without citing 046. 046 has precedence, and pass 19 is left as written.

## 2. Investigation: work time versus decision wait, December 23 (0135)

Sources: hosted GitHub timestamps (PRs, check runs, comments) and the timestamps of project-workspace messages. Workspace messages are D for me but X for outside readers. "Ask" means the first message to the owner asking for the decision.

| Item | Work (last stage) | Ready → first ask | Ask form | Ask → owner answer | Answer → done |
|---|---|---|---|---|---|
| #311 UN fix | fix reported 02:53:53 → checks green 02:57:16 (3m23s) | 2m10s (ask 02:59:26) | digest text; card raised 03:19:40 after the owner pasted an advice message | **20m28s** (03:19:54) | merged 21 s later; live 03:21:51 |
| #251 links | head 03:24:23 → checks 03:27:26 (3m03s) | owner approval relayed before 03:25:15 (R) | card | (R) | merged 03:29:25 |
| SRE-0192 post | rehearsal 04:46:51 → result 04:53:11 (6m20s) | 2m27s (card 04:55:38) | card | **1m19s** (04:56:57) | posted 40 s later |
| FAQ opening text | (prepared earlier) | — | card 03:52:25 | **57m58s** (04:50:23) | recorded 04:50:55 |
| ADB/NHS emails | drafts posted 06:11:20 | ask 05:16:42 (text) | text, then drafts in thread | **1h10m39s** from first ask (06:27:21); 16m01s from drafts | form route blocked (R) |
| **#298 release** | release check 03:58:31 → cleared 04:00:38–04:01:00 (≈2–3 min; R for start) | ≈16 min after checks green 03:44:20 (ask 04:01:13) | **digest text bullet** | **open: 4h52m+** at 08:53:59 | — |
| **#313 release** | OK to build 03:49:47 → checks green 04:03:59 (14m12s) | ask 04:01:13 (as follow-on) | digest text bullet | **open: 4h52m+** | — |
| #312 alert | PR 03:48:09 → checks 06:56:00 (latest head) | ask 03:52:25 | digest text bullet | **open: 5h01m+** | — |

A (from the table):
- Measured work stages for these items took **2–15 min**. Every answered ask was answered in **1m19s to 1h11m**.
- Each unanswered release ask has waited **4h52m–5h01m** so far. That is about 20–100 times the work stage it follows.
- The #298+#313 question has been asked 5 times, at 04:01:13, 04:34:10, 05:02:44, 06:04:00 and 07:00:48, each time as one bullet in a multi-item digest.

D: the owner was active while the release question was open. He answered the FAQ card at 04:50:23 and the SRE card at 04:56:57. He wrote in threads at 05:01–05:02 and 06:27–06:32. All four of these answers were cards or in-thread replies. **No decision card for #298/#313 appears in the project chat up to 08:52 UTC.**

I (inference, not tested): in today's record, owner decisions put on a card were answered within about an hour. Release decisions asked as one bullet among 5–12 others were not answered, even while the owner was answering cards. That is consistent with card form affecting response, but other explanations remain open:
- he may have chosen not to release yet;
- he may be deferring billing changes;
- he may have read the bullets and decided later.
Whether he saw the bullets is X. Since 06:32 UTC (13:32 ICT) he may simply be away, which accounts for at least the last 2h20m of each wait.

Earlier comparisons (from prior passes, D):
- #308's decision waited 6d10h34m for an executor.
- #287 was green on Dec 12 at 22:20:26 and merged on Dec 14 at 03:57:49 (29h37m), after 24 min of PR work.
- #293 waited 36m.
Large waits relative to work time are not new, but today is the first day with timestamps for both the ask and the answer.

R: the coordinator's 04:53:54 relay to Reliability said it would "put it to him with the #298 question". The form chosen was the digest.

Methodological note: this bears on the second edition's claim structure about human-initiated coordination. The owner is the rate-limiting step for releases, not AI work time. Ask form is a candidate variable, observable but uncontrolled.

## Unknowns
Whether the owner saw the release bullets; his reasons; his availability after 06:32 UTC; when work on SRE-0191 started.
