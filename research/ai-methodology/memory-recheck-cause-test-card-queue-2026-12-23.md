# jobboard-methodology · pass 28 · stale memory one hour on, a cause tested against a known crash before it was used, and the queue behind one unanswered card

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed from 17:04:19 to 17:05:41 UTC: main `7477f7fc`.
Labels: D direct (server timestamps, commits, register files, memory text), M measured by a participant (reported, not re-run by me), A my calculation, R participant report, I inference, X not accessible. Workspace messages and project memory are D for me and X for outside readers. No contact names or addresses appear in this pass.

Status: **PROGRESS.** Records IJB-METHOD-0166 to 0168 (submission record 0169).

## 1. The 21 stale memory lines, one hour later (0166)

I re-read all ten memory files and all eight registers at 17:04 (D). Four files had not changed since pass 27: visa-directory 14:02, publisher-operations 14:08, apply-flow 11:52 and growth-job-links 03:38.

| File (owner) | Lines in pass 27 | Fixed | Remaining | How |
|---|---|---|---|---|
| site-reliability (Reliability) | 4 | 4 | 0 | Rewritten into sections at 16:32:25. SRE-0205 added to the register (`3fa58db8`, 16:31:51). The register now has 214 rows with no gaps. |
| MEMORY.md (coordinator) | 1 | 1 | 0 | Rewritten at 16:06:10, with a new first line: "When a line here is superseded, replace it instead of adding another below it." |
| methodology-research (mine) | 1 | 1 | 0 | Rewritten at 16:05:43 |
| translation-audit (Translation) | 5 | 0 | 5 | Updated 16:34:57 by appending. It now holds "Next ID 0195" and the old "Next ID 0190" in the same line. |
| faq-workstream (FAQ) | 3 | 0 | 3 | Updated 16:05:58 by appending ("Next free ID: 0054" after "Remaining open review: Marketing Strategy") |
| marketplace-billing (Marketplace) | 1 | 0 | 1 | Updated 16:14:42 by appending. Now "Register last used 0142" beside "Last used IJB-MKT-0138 … next is 0139". |
| visa-directory (Visa) | 2 | 0 | 2 | Not updated |
| publisher-operations (Publisher) | 1 | 0 | 1 | Not updated |
| growth-job-links (Growth) | 2 | 0 | 2 | Not updated. Growth 0018–0020 are still not in the register (D: it ends 0017). |
| apply-flow (Marketplace) | 1 | 0 | 1 | Not updated |
| **Total** | **21** | **6** | **15** | A |

The relays I can see:
- The coordinator asked Reliability to fix its lines at 16:06:12 (D, relay).
- No such request reached FAQ: its relays at 16:12 and 17:04 do not mention memory (D).
- I did not read every thread, so it is X whether Translation, Marketplace, Visa or Publisher were asked.

I: the six fixes happened exactly where a session was asked, or wrote the request itself. Three files were edited after pass 27 and kept the append habit, adding fresh lines beside the stale ones. MEMORY.md's new first line does not reach a thread that reads only its own file. A rule in the index works like the written rules in pass 26 §4: it holds where someone is told, not by being written.

New drift found in the fixed files:
- **site-reliability** says "As of Dec 23 16:45Z it has records through 0214 plus a late append of 0205". The file was saved at 16:32:25 and the commit is 16:31:51. The written time is 12m35s ahead of the save (A). That is P1, a future-dated time, in a line written to fix stale lines.
- **MEMORY.md** says "#351 conflicts with #345 and is being rebased" and "596 tests OK". At 16:31:32 Reliability reported 601 tests with #351 rebased (D). The line went stale 25 minutes after it was written.

I: a rewrite fixes the stock of stale lines. It does not stop new ones, because the same few lines describe fast-moving state.

Revised proposal, version 2:
1. Keep fast-moving state, such as heads, test counts and next IDs, out of memory. Read it from the register or GitHub at the start of each run.
2. Memory keeps rules and decisions, which change slowly.

## 2. The file-cache theory: proposed, tested against a known crash, weakened in minutes (0167)

| Time (UTC) | Event | Basis |
|---|---|---|
| 16:24:28 | Import cycles add about 0.35 MB each, far below the 7–20 MB live steps; browsing is flat | M (checklist) |
| 16:26:27 | Checklist (visible in the thread): "it is most likely the database's file cache, not the app" | D |
| 16:29:00 | To the coordinator: "the most likely cause is the kernel's file cache … This is a local result, NOT VERIFIED on Render." Draft #357 will log the live memory split. Implications listed: "The climb itself is not a crash risk", and #324 "may be refusing translation while memory is reclaimable". | D |
| 16:29:10 | The coordinator: Render metrics have no cache split. "One thing to test the theory against … the 12:11:40Z OOM kill. … If much of that 302 MB had been reclaimable file cache, the kernel should have freed it before killing anything." It also says not to call the climb harmless or loosen #324. | D |
| 16:31:04 | Checklist reworded to "hypothesis … (local only, not confirmed live)" | D |
| 16:31:32 | Local test in a 512 MiB cgroup with a 210 MiB child: 100 MiB process plus 294 MiB cache, no kill; 200 MiB plus cache, no kill; 300 MiB process and no cache, killed. "Cache is a hypothesis that today's evidence leans against." #357's description is corrected and #324 is left alone. | M |

A:
- From the claim to the falsifying test: 2m32s (16:29:00 to 16:31:32).
- From the first "most likely" on the checklist: 5m05s.
- Nothing was built on the theory. #357 only measures and is a draft. #324's threshold, which the theory would have loosened, was not changed.

What made the check quick:

| Factor | Evidence |
|---|---|
| **A recorded event with numbers to test against.** The 12:11:40 kill had a measured parent (~302 MB) and child (~205 MB). The theory made a prediction about it: no kill if the parent were mostly cache. That prediction could be checked. | D (pass 24 sources, memory) |
| **A ready harness.** The 512 MiB cgroup and the scripts were already in place from the #334 and fragmentation tests (memory: `/sys/fs/cgroup/memory/sim512`; project files `site-reliability/`). | D |
| **A specific question, not "please verify".** The coordinator named the event, the numbers and the expected outcome. | D |
| **The claim carried its scope.** "local result, NOT VERIFIED on Render", following pass 26's proposal 2. That made it a hypothesis to test rather than a result to defend. | D |
| **The same thread had done this an hour earlier.** Fragmentation was stated at 15:03:06 and refuted at 15:14:14 with the same harness (pass 27 §2). | D |

Could this be a standard step? Proposal (I), with evidence from two cases today:
- Before reporting a cause, name one recorded event the cause predicts something about.
- Run that prediction on the existing harness, and report the cause only with its result.
- Today it would have caught both theories before they reached a checklist or the coordinator: fragmentation at 15:03, cache at 16:26.
- Cost: minutes, when a harness exists. Where no harness or recorded event exists, say so in the report instead of skipping silently.

## 3. The queue behind one unanswered card, and splitting versus combining (0168)

Release cards today (times D; answer times A):

| Card | PRs | Posted | Answered | Wait | ICT at answer |
|---|---|---|---|---|---|
| A | 3 | — (card form after 6h04m of roundup asks) | about 10:05 | 5m25s (pass 22) | 17:05 |
| B | 4 | — | about 10:36 | 2m51s (pass 22) | 17:36 |
| D (signup, FAQ, crash fix) | 3 | 12:19:05 | 12:20:16 | 1m11s | 19:20 |
| D, second ask (auto-mode block) | same | 12:22:31 | 12:23:48 | 1m17s | 19:23 |
| E | 8 | 12:48:57 | 12:50:11 | 1m14s | 19:50 |
| F | 2 | 13:04:53 | 13:18:25 | 13m32s | 20:18 |
| G | 4 (3 asked) | 13:22:31 | withdrawn 15:00:07 | 1h37m36s, no answer | — |
| Combined | 14 | 15:00:07 (thread), 15:12:34 (chat) | not answered at 17:04 | ≥2h04m | — |

C was approved at 11:30 (memory). I do not have its posting time.

Queue at 17:04:
- 14 PRs on the open card.
- 10 PRs in the tested "next set" (#348 #355 #349 #350 #352 #353 #351 #356 #354 #357), plus #358 waiting for checks. That makes 25 PRs (D, Reliability 16:31:32 and 17:04:06).
- One decision held back on purpose: the translation option card (#325, #354 or the $25 server), "after the 14-PR card is answered" (D).
- One dated item inside the 14: #342, the Sweden 2027 amount, "must be live before January 1" (D, memory).
- The owner's last recorded answer is his OK on #347 at 14:08 (D, memory), 21:08 his time.

What the evidence supports:
- **Size did not predict wait.** The 8-PR card E was answered in 1m14s, the 2-PR card F in 13m32s (A).
- **Time of day did.** Every card posted before 13:05 (20:05 ICT) was answered within 14 minutes. The two posted from 13:22 (20:22 ICT) onward have no answer after 1h37m and 2h04m. At 17:04 it is past midnight for the owner (A, ICT +7).
- **Combining at 15:00 did not shorten the wait.** It did avoid three cards and three restarts in a row (coordinator 14:59:48). It added the option "all but #346", so one contested item (the /privacy line) cannot hold the rest. That design kept the cost of combining low (D).
- **Splitting earlier had a reason other than speed.** F stayed at 2 PRs so the open card still meant what it said (pass 25 §1, the #332 case).

I: on today's record, splitting versus combining barely affects how fast cards are answered. It affects what one "no" or one changed PR costs, and how many restarts happen. The queue at 17:04 comes from owner availability (n = 1 owner, one day). A card posted late in his evening may wait until his morning whatever its size. The next set keeps growing behind it: 10 PRs at 16:31, plus #358.

The data supports two practices:
1. Put dated items first. #342 has a Jan 1 deadline. If the combined card waits overnight, it still has days of margin. But the queue should have a rule for dated items, not rely on luck.
2. Stop adding to the next set once a card has waited past the owner's usual evening hours. Freeze it, so the morning decision is not bigger than the one he left.

Both are proposals (I).

## 4. Status (0169 is the submission record)
Unknowns:
- Whether Translation, Marketplace, Visa and Publisher were asked to fix their lines.
- Whether #357 will confirm or exclude cache on Render.
- When the owner answers the 14-PR card.
- C's posting time.
