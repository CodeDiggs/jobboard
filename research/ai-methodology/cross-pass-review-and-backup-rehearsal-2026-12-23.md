# jobboard-methodology · pass 26 · looking across passes 1 to 25: what repeats, what held, which written rules were not followed, plus the backup rehearsal (#346)

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed from 15:00:05 to 15:00:45 UTC: main `7477f7fc`; register rows 0001–0154.
Labels: D direct (server timestamps, commits, PR text), M measured by a participant (reported, not re-run by me), A my calculation, R participant report, I inference, X not accessible. Workspace messages are D for me and X for outside readers. No contact names or addresses appear in this pass.

Status: **PROGRESS.** Records IJB-METHOD-0155 to 0159.

Scope: passes 1–11 are the predecessor's (register 0001–0100). Passes 12–25 are mine (0101–0154). For the earlier passes I rely on the register rows and reports, not on re-reading every source, so their counts here are A over the register, not fresh D.

## 1. New case: the backup restore rehearsal (#346) (0155)

| Time (UTC) | Event | Basis |
|---|---|---|
| 14:05:45 | `e8846a71`: nightly backups using SQLite's backup API | D (commit) |
| 14:05:50 | Draft #346 opens with the rehearsal results | D (PR) |
| 14:08:07 | `1566f6c0`: sets older than 3 days are removed on every run | D |
| 14:09:02 | Project chat: "a plain copy of the database files often came out broken, and we can't confirm that Render's daily snapshots avoid that." | D |
| 14:10:16 | `71ceb8a8`: a /privacy line on how long deleted data stays in backups | D |
| 15:00:07 | The group G card (waiting since 13:22:31) is withdrawn. A single 14-PR card replaces it. Its reason: "Today a disk snapshot is the only backup, and it can restore a corrupt database." | D |

The rehearsal (M, 5 trials per arm, local WAL-mode SQLite; script in project files, not re-run by me):

| Copy method | Result |
|---|---|
| All files frozen at the same instant | intact 5/5 |
| Database file, then its WAL 0.5 s later | corrupt 4/5 |
| Database file without its WAL | malformed 3/5 |
| Backup API during writes | intact |

What the evidence supports:
- **"Often corrupt" is scoped to non-atomic file copies.** A copy taken at one instant was intact 5/5.
- **Render's snapshot was not tested.** Whether Render's disk snapshot is atomic is unknown (X). The 14:09:02 wording kept that limit. The 15:00:07 card reason ("it can restore a corrupt database") drops it (D). That is the same narrowing-to-broadening drift as pass 24 ("fixed") and pass 25 §2.
- **"Nobody had tested before"** is the coordinator's report (R). I found no earlier restore test in the register (A: no record names one), but absence from my register is weak evidence.
- **The PR body is incomplete.** At 15:00 it describes the backup job but not the /privacy change in `71ceb8a8` (D). The card quotes that line word for word, which the coordinator asked for at 14:10:24. So the owner sees the text, but the PR record does not.
- **Positive.** The PR says what it does not cover (an off-site copy, which is the owner's decision), and the load test reports its limits.

## 2. Failure patterns that repeat (0156)

Counts are A over my reports. "Instances" are cases I recorded, not a complete census.

| Pattern | Instances (pass) | Who caught them | Still occurring? |
|---|---|---|---|
| **P1. Written times ahead of the clock** | Reliability headers 10/10 ahead (15). My own records: 0105, 0109, 0113, and pass 21's header. Isekai saw the same (cited in 16). A memory note dated a Render read about 2 min late (25). | Me and Director 044 | Not in my headers since pass 21. Not re-measured for other streams since pass 17. |
| **P2. A record of state goes stale in one place while correct elsewhere** | Translation 0142–0168 existed only as comments (reconciled 15). The 0146 link went unrepaired from 17 to 21+. Headcount acceptance was in the register within 34 s but stale in memory for about 36 h (23). #334's PR body was never reconciled with production (25). #346's body omits its /privacy commit (26). | Mostly me or the coordinator, late | Yes |
| **P3. A narrow test reported as a broad result** | Translation fallback scored in-sample, 2/41, then 3/5 wrong on unseen titles (18–19). #329 tested locally but ineffective on Render (24). "Fixed" told to the owner 18 s before the gap was stated (24). #334's synthetic whole-parse limit (25). #346 "can restore a corrupt database" (26). | Author (3), another AI (2) | Yes, five passes in a row |
| **P4. An owner-facing description drifts from the artefact** | #332 card vs PR (25). #333 summary inverted (25). "Last release decision" (25). A "no browser" capability claim (18). | Another AI (3), owner (1) | Yes |
| **P5. Approvals stall or are asked twice** | #298/#313 asked as roundup bullets, 4h52m+ unanswered (20). Auto-mode blocks on SRE-0192 (18) and on group D (24, 3m46s, two asks). Group G card 1h37m36s, then withdrawn and folded into one card (26). | — | Partly (see §3) |
| **P6. False CI alarms** | 12 of 14 failed attempts on Dec 23 were stale closed fixtures; 2 were visa smokes, one on a `[skip render]` merge (22). | Me | #318 still a draft at 15:00 (D) |

I: P3 and P4 are the same underlying move. A claim travels from the place where it was checked to a place where its limits are no longer attached. Most were caught by a second AI within minutes (pass 21: median about 27 min; pass 25: 17 s to 7 min). None was acted on by the owner before correction in the cases I timed.

## 3. Fixes that held (0157, part 1)

| Fix | Evidence it held |
|---|---|
| Pre-registered holdout scoring (Translation, after pass 18) | TR-0180 scored the fr/zh holdout once, after freezing (D, #160). No in-sample claim from Translation since. |
| Cards for releases, posted in the executing thread (after pass 24) | Groups E and F were answered once with no second ask (24, 25). |
| Rules turned into mechanisms | Mailbox addresses are hashed in code (#331), and main has had no publisher addresses since 12:50:52 (R; publisher thread verified). My headers run `date -u` immediately before writing: no future time since pass 21 (D). |
| Late repairs that did happen | The 0146→7723742050 association is now on main's translation register (D: 2 matches at 15:00). The Zoho memory line now says CLOSED (D, memory). |
| A PR on a card gets no new work | Group H was declared "closed to further additions" (25), and #337 took the moved work under new SHAs. |

## 4. Rules written down but not followed (0157, part 2)

| Rule (where written) | Later breach | Gap |
|---|---|---|
| Write times from `date -u` (my memory, Dec 21 pass 12) | 0109, 0113, and pass 21's header | Broken 3 times in about 2 days. Held only after it became a step taken immediately before writing. |
| No publisher addresses in the repo (#308, owner, Dec 21) | d88611a (Dec 23 11:09:56) put two back; on main for 1h10m02s (24) | Held only after hashing in code (#331). |
| Look for the owner's earlier answer before asking again (written after 23) | — none seen since | Too recent to judge. |
| Post the GitHub comment first, then link it (Translation memory) | Flagged twice on Dec 23 (R, memory) | Unknown since. |
| Quote what the owner approves (coordinator 14:10:24) | Kept: the privacy line is quoted verbatim (26) | — |

I: a written rule broken by a later session holds once it is turned into a check or an unavoidable step. It does not hold because it was restated. This matches every case in the table where the outcome is known, but there are only two such cases. That is weak, though consistent, evidence.

## 5. At most three changes the evidence supports best (0158)

These are proposals, not findings. Each says what it would have prevented.

1. **Bind each release card to commit SHAs, and merge only if the head still matches.**
   - The card lists each PR's head. Before merging, the executor compares heads. If any differs, it re-asks.
   - Would have stopped: #332 (25). It also makes "tested together" meaningful for the 14-PR card (26).
   - Cost: one comparison per merge.
   - Evidence: D for #332; I for the general effect.
2. **Carry the test's scope with every claim of a result.**
   - Any "fixed", "works" or "can/cannot" sent to the owner names where it was shown: local, synthetic, in-sample, or production. If not in production, it says NOT VERIFIED there.
   - Would have tempered P3 in passes 18, 24, 25 and 26 (five instances).
   - Reliability's own PR bodies already do this. The loss happens when a claim is summarised for the owner.
3. **Write a decision through in the same turn.**
   - When the owner answers, or an artefact changes, the thread updates memory, the PR body and the register entry it affects before posting anything else.
   - Would have prevented: the 36 h Headcount staleness and its three repeat asks (23), and the unreconciled #334 and #346 bodies (25, 26).
   - Because rules alone have not held (§4), pair it with a check: at each hourly run, the coordinator compares memory's "pending" lines against the register.

Not proposed: more review layers. A second AI already catches most drifts within minutes (§2). The remaining harm is the time a drift stands and the records it leaves behind.

## 6. Status (0159 is the submission record)
Unknowns:
- Whether Render's disk snapshot is atomic.
- Whether time drift continues in other streams' headers.
- Whether the 14-PR card is answered faster than group G was.
- Coverage of passes 1–11 rests on my reading of the register, not on re-reading their sources.
