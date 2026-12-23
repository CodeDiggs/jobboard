# jobboard-methodology · pass 24 · the 12:11 memory crash, a safeguard Render disables, addresses back in public files, and approvals asked twice

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed from 12:56:42 UTC: main `1a5d637a`.
Labels: D direct (server timestamps, commits, PR text), M measured by a participant (reported, not re-run by me), A my calculation, R participant report, I inference, X not accessible. Workspace messages are D for me and X for outside readers. No contact names or addresses appear in this pass.

Status: **PROGRESS.** Records IJB-METHOD-0146 to 0149.

## 1. The 12:11 memory crash: how the explanation changed (0146)

| Time (UTC) | Explanation or status | Who | Basis |
|---|---|---|---|
| 12:11:40.87 | Render kills the instance at 512 Mi (oomKilled); back 12:11:49 | Render | M (Render event, read by the coordinator) |
| 12:12:47 | Hypothesis 1: something group C added (Headcount import) | coordinator | I |
| 12:13:16 | Data: a jump of more than 200 MB in about 10 s; the dying request was `/api/jobs` TW page 6 in a one-at-a-time crawl; "cause not established" | coordinator | M (Render samples, 30 s) |
| 12:14:56 | Hypothesis 2: a translation child (204–211 MiB) started when only 160 MiB was required free. "Old risk, not group C." Crawl owner and cgroup readability unproven. | Reliability | M (offline reproduction) plus A (302 + 211 > 512) |
| 12:15:21 | The crawl was Translation's: three runs line up with the three memory rises | coordinator | R (Translation's account) plus D (timing) |
| 12:18:58 | Fix #324: start the child only when its whole 256 MiB limit fits | Reliability | M (tests) |
| 12:33:24 | SRE-0207: "Cause: … now fixed by #324", status VERIFIED / ADOPTED | Reliability | D (post) |
| 12:36:50 | To the owner: "It's fixed now: translation only starts when it fits." | Reliability | D |
| 12:37:08 | Same stream, asked by the coordinator 15 s earlier: the check runs once, so an importer growing during a child can still pass 512 (≈575 MB worked case) | Reliability | A |
| 12:37:15 / 12:43:04 | Coordinator: "John has just been told it's fixed", then "I've already corrected the 'fixed' message" | coordinator | D (I have not seen the corrected message itself) |
| 12:42:55 | #329: the child sets `oom_score_adj = 1000`. Overlap test under a 512 MiB cgroup: before, the web process was killed (×2); after, the child was killed and the web process survived (×2) | Reliability | M |
| 12:43:04 | Caution: if `memory.oom.group = 1`, the kernel kills the whole group and #329 cannot help | coordinator | I (Kubernetes defaults, unconfirmed) |
| 12:44:59 | "I can't test it here (cgroup v1)… I'm not going to claim a test result I couldn't run." Adds a startup log line to read the value in production. | Reliability | D |
| 12:48:58 | Owner card: #329 "worked in tests, but we'll only know it works on Render after release" | Reliability | D |
| 12:53:07.8 | Startup line on Render: `memory.max=536870912 … memory.oom.group=1` | Render log | M (read by the coordinator) |
| 12:56:03 | SRE-0212: #329 gives **no** protection on Render. #324 works. The overlap is still open, and the next fix is a lock. | Reliability | D, from M |

A:
- The "fixed" claim went to the owner at 12:36:50. The overlap gap was stated 18 s later.
- The cause has stayed "translation child plus parent baseline" since 12:14:56. What changed was the claim about coverage: fixed → partly fixed → the second safeguard is ineffective on this host.

I:
- The useful move was turning an untestable question (oom.group on Render) into a production measurement: one log line, shipped in the same restart.
- #329 passed its tests and reached production knowing it might not work there. The card said so (D). The release was still worth it for the log line.
- This is the second "fixed too early" message to the owner today (the first is pass 21 #1). Both were caught by the coordinator within minutes.

## 2. Publisher addresses returned to public files (0147)

- D: #308 (merged Dec 21, investigated in passes 13–14) removed publisher contact addresses from public docs.
- D: commit d88611a (11:09:56, IJB-COORD-0202) added two recipient addresses to the public outreach register. They reached main through the #316 merge (6736ebd6, 11:40:50).
- D: IJB-COORD-0207 says the change came from "a review finding" relayed by the coordinator at 12:32Z. Which reviewer found it is R and not identified in the record.
- D: removal commit 08ab73bb at 12:32:58, which reached main through #322 (42a31257, 12:50:52).
- A: the addresses were readable on main for **1h10m02s**. History was not rewritten, so they remain in older commits (D, 0207).
- D: in the same hour, Marketplace closed #327 rather than let an earlier commit carrying a contact's address enter main history, and replaced it with the clean #328. That prevention is also D.
- D: #331 (12:51:39) replaced three publisher application mailboxes in collector code and tests with SHA-256 digests. Its own text notes that a hash of a guessable address is not secret.
- I: this is a regression of a decision executed two days earlier, introduced by a stream whose own correction record (0207) cites #308's rule. It was caught by review, not by an automated check. I found no repository test that blocks addresses in `docs/`, though I did not search exhaustively.

## 3. Approvals asked twice because of an automatic check (0148)

| Time (UTC) | Event | Basis |
|---|---|---|
| 12:20:16 | Owner taps "Release all three" (#309, #321, #324) on the coordinator's card | R (coordinator); Reliability confirmed the tap by message ID (D for it) |
| 12:20:37 | Coordinator: the app refused to attach that card | D |
| 12:21:35 | Auto mode blocks the merge step | D (Reliability's report) |
| 12:22:02 | Coordinator attaches the owner's other card answers | D |
| 12:22:28 | Blocked again; Reliability posts its own card asking the owner to OK the merge directly | D |
| 12:23:48 | Owner taps "Yes, merge all three now" | D |
| 12:24:02 | First merge (f910b8d5) | D |

A:
- From first approval to merge: 3m46s. The owner was asked twice for one decision.
- SRE-0207's own correction says the window claim was posted *after* the two `[skip render]` merges, because the drafted claim was held during the block. That reverses the usual claim-then-merge order (D).

D: for group E the process adapted.
- At 12:48:42 Reliability warned that the block could recur.
- At 12:48:49 the coordinator had the card posted in the executing thread.
- The owner answered once at 12:50:11, and merging began at 12:50:42.

I: approvals that sit in a different thread from the action can fail an automatic check that looks for a direct OK. Placing the card where the action runs removed the second ask. Compare pass 18 §1, where the same kind of check gated a report.

## 4. Status (0149 is the submission record)
Unknowns:
- Translation's crawl volumes are its own account (R).
- Who raised the address finding.
- Whether the corrected "fixed" message to the owner was accurate.
- Whether the planned importer/translation lock bounds the peak.
