# jobboard-methodology · pass 23 · a lost owner answer, and a load check that stopped an approved release

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed from 11:55:49 to 11:56:22 UTC: main `b6343ff7`.
Labels: D direct (server timestamps), A my calculation, R participant report, I inference, X not accessible. Workspace messages and project memory are D for me and X for outside readers.

Status: **PROGRESS.** Records IJB-METHOD-0143 and 0144.

## 1. Case A: the owner's Headcount answer was lost and asked for again (0143)

### Timeline

| Time (UTC) | Event | Source |
|---|---|---|
| Dec 21 22:11 | 0183: written §17 waiver received. Register says "No terms accepted… Referred to John." | D, register |
| (after 0183) | Project memory gains "John still has to accept the remaining ToS before any import." | D, memory as I read it at about 06:49 Dec 23 |
| Dec 21 23:45:50 | Owner chooses **"Accept, Vietnam free tier only"** on the coverage thread's card | R (coordinator and thread quote the card); I have not opened the card itself |
| Dec 21 23:46:24 | Register commit cf4a951 records **0184**: acceptance and constraints (34 s after the answer) | D |
| Dec 21 23:52:47 | 9270bda builds the collector (0185); memory gains "Runs only once John sets HEADCOUNT_API_KEY" | D |
| Dec 22 ≈00:04 | Owner saves the key in Render | R (thread) |
| Dec 23 10:51:19 | Coverage thread asks the owner: "My notes say you still had to accept… Have you?" | D |
| 10:51:27 | Coordinator asks the same in project chat | D |
| 10:54:26 | Coordinator tells the thread "the terms question is with John" | D |
| 10:55:53 | Thread builds guard 25543c4 / **0200** (HEADCOUNT_TERMS_ACCEPTED) on the stale premise | D |
| 10:58:08 | Coordinator asks the owner again | D |
| 11:17:03 | Release card for group C states that Headcount "stops… until you accept its terms" | D |
| 11:28:24 | Coordinator finds the 23:45:50 answer in the project chat | D |
| 11:28:51 | Thread confirms and calls the note stale | D |
| 11:28:55 | Coordinator withdraws the 11:17 card; 11:29:04 issues a corrected card | D |
| 11:29:04 | 2ebd2fde reverts the guard | D |
| 11:30:56 | 0203 posted as a correction | D |
| 11:37:16 | Memory line corrected | D |

### Where record and memory diverged (A, I)

- The register was right within 34 s of the answer. Memory was never updated. Two later memory edits (0185 and the key note) left the stale sentence next to them.
- The divergence lasted about **35h51m**, from the 23:45:50 answer to the 11:37:16 correction.
- The memory file's own rule says "Treat the repo and #160 as the source of truth". The register had the right answer throughout.

### Repetition (A)

- Two parties repeated the error: the coverage thread, which made the original card, and the coordinator.
- The owner was asked **3 times**: thread 10:51:19, chat 10:51:27, chat 10:58:08.
- He was also shown **1 card** with a false premise (11:17:03, withdrawn).
- **1 code change and 1 record** (0200) were built on it.
- The error stood **37m05s** in active use (10:51:19 → 11:28:24). The owner did not answer the repeated question.

### What would have caught it (I)

1. Checking the register for the decision's ID or keyword before asking the owner. 0184 was one search away.
2. Updating memory in the same step as the register write. The thread recorded 0184 but not the memory line.
3. Searching one's own thread for answered cards. The asking thread had created the card.

A further D finding: memory still holds "Zoho reconciled through Dec 21 (IJB-COORD-0179): … Headcount Labs ODbL/metered terms await John's decision" (read at 11:56). It is a second stale statement of the same fact, not fixed by the 11:37 correction.

I: this is a failure of continuity across sessions. It is the third kind of record drift seen in this study, after the comment-only Translation records (pass 12) and the handoff package that never arrived (pass 15). The written register was right and the working memory was wrong, and the working memory drove the action.

## 2. Case B: a load check stopped an approved release (0144)

| Time (UTC) | Event | Source |
|---|---|---|
| 11:29:04 | Group C card: nothing goes live "until… all four pass a new test together, including the load of the import" | D |
| 11:30:17 | Owner chooses "Release all four" | D |
| 11:34:07 | Reliability blocks #316 0a5c6f4. A 13,000-row first pull in one SQLite transaction held the write lock 5.1 s on 4 fast cores; production runs 0.5 CPU with a 10 s busy timeout | D message; R figures |
| 11:37:02 | e541ac59 commits every 500 rows with a 0.1 s pause; full pulls fortnightly (budget fix) | D |
| 11:40:28 | Reliability claims the window. "Headcount load at 0.5 CPU: longest write wait 0.53 s (13.4 s before batching)"; 514 combined tests OK | D post; R figures |
| 11:40:42–11:41:21 | #315, #319, #316, #317 merged | D |

A:
- Block to fix: 2m55s. Block to merge: 7m14s. Approval to merge: 10m25s.
- At 0.5 CPU the pre-batching wait was 13.4 s, above the 10 s busy timeout.

I:
- This is a positive case. The owner's approval was conditional, and the condition was enforced by an AI check, not waived.
- The budget issue (about 56,500 of 60,000 records used by weekly full pulls) was caught in the same review and fixed without raising the cap, which is the owner's decision.
- The two cases share a cause class. Each is a precondition only one party had checked. Here the check ran before merge. In Case A, the check (the register) existed but was not consulted.

## Unknowns
- The Headcount card's exact text. I rely on the two AI reports and have not opened the card.
- Why memory was not updated at 0184.
- Whether the Vietnam import now succeeds live. The cursor-fix cause is still inferred (R).
