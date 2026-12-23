# jobboard-methodology · pass 27 · a safety fix's cost known but not measured, three self-corrections after measuring, a late third option, and a test of proposal 3 (memory against the registers)

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed from 16:02:34 to 16:03:55 UTC: main `7477f7fc`.
Labels: D direct (server timestamps, commits, PR text, register files), M measured by a participant (reported, not re-run by me), A my calculation, R participant report, I inference, X not accessible. Workspace messages and project memory are D for me and X for outside readers. No contact names or addresses appear in this pass.

Status: **PROGRESS.** Records IJB-METHOD-0160 to 0165.

## 1. #324 stopped the crash and stopped model translation: foreseen, stated, not measured (0160)

| Time (UTC) | Event | Basis |
|---|---|---|
| 12:19:05 | Release card for #324 to the owner: "on today's server, new titles would mostly stay in their original language from about 10 minutes after each restart" | D (project chat) |
| 12:19:49 | Correction: titles already translated also revert after the next restart | D |
| 12:20:16 | The owner chooses release without the $25 server | D |
| 12:26:03 | #324 is live (with #309 and #321) | D (memory, Reliability report) |
| 13:05:06 | IJB-TR-0189 TRIGGER: "local translation is now often off because of the memory limit (#324, #329)". Its live check read 4 reviewed-wording titles only. | D (#160 comment 7993653713) |
| 15:03:06 | Reliability predicts that memory levels off at 420–440 MB, "which leaves #324 skipping translation most of the time" | D (thread) |
| 15:03–15:07 | Translation's live Vietnamese sample: 251 of 272 cards untranslated, none from the model | M (#160 comment 7997528855, 15:06:25) |
| 15:06:45 | The coordinator calls this "an important side effect of #324, found by Translation just now" | D |
| 15:14:14 | Reliability confirms from the code: the child needs 256 MiB free and the web process sits at about 300 MB | M |

So the coordinator's framing, that the cost was "unseen" and that "nobody noticed", needs qualifying. The direction of the cost was stated to the owner before he approved. Translation's own record named it at 13:05.

What nobody did was measure its size on the live site. That took 2h37m after release (A: 12:26:03 to about 15:03).

The card's model was "mostly untranslated from about 10 minutes after each restart". The sample found none from the model at all. Whether the gap is real or a matter of timing cannot be told from one sample taken 1h43m after the last restart at 13:20.

I:
- A known trade-off with no planned check is treated in practice like an unknown one. The 12:58 live check looked at the reviewed-wording route, which the fix does not affect. Nothing sampled the route it does affect.
- This is pattern P3 (pass 26) in reverse. The narrow claim was correct, but no one checked whether the broad effect matched it.

## 2. Three self-corrections soon after measuring (0161)

| Claim | Stated | Measurement | Corrected | Interval |
|---|---|---|---|---|
| The memory climb is "most likely glibc malloc fragmentation" (synthetic 12-thread test) | 15:03:06 | 2-minute test with real import shapes: 128→135 MiB without the fix, 126→128 with it | 15:13:49 checklist; 15:14:14 "Fragmentation is NOT supported, so I opened no PR" | 10m43s (A) |
| Reviewed wording reaches 13.3% of Vietnamese titles (887) | 15:07:42 | Recount excluding 104 role-plus-qualifier titles that still need the model | 15:12:34: 11.3% (748); #160 7997726229 at 15:12:22 | 4m52s (A) |
| Three patterns would add "about 6%" | 15:07:42 (also 15:07:50 to the owner's thread: "Right now reviewed wording reaches 13%") | Strict vocabulary matched 151 titles | 15:12:22: 2.3% | 4m40s (A) |

A fourth estimate was not corrected but overtaken:
- At 15:14:55 the separate translation service was estimated at "about a day" to build.
- Draft #354 opened at 15:19:49, 4m49s after the go-ahead at 15:15:00 (D).
- The coordinator had asked for "about a day" to be left off the card.
- #354 is a draft and "switched off until configured", so "built" here means code on a draft, not proven in service (I).

Observations:
- All three corrections were made by their authors, prompted by their own measurements. That differs from pass 21, where 4 of 9 corrections were caught by another AI.
- At 15:03:11 the coordinator asked Reliability to "state fragmentation as the likely cause, not a proven one, until the measurement … supports it". The measurement came 11 minutes later and did not support it.
- The 13% figure reached a message in the owner's thread at 15:07:50, before the correction. The thread's next message to the owner, at 15:15:47 (7m57s later), gave 11.3% and said "My earlier estimates were too high, and I've corrected them in #160" (D).
- The estimates were off by a factor of about 1.2 (13.3/11.3) and about 2.6 (6/2.3) (A). Both errors ran in the optimistic direction, as in pass 19's fallback.

## 3. The $7 separate service entered only after the first comparison (0162)

| Time (UTC) | Options in front of the owner or the coordinator | Basis |
|---|---|---|
| 12:19:05 | Release on the current server, or release plus the $25 server, or hold | D (card) |
| 12:55:45 | "If testing shows that isn't enough, the $25 a month server is the alternative." | D |
| 13:04:53 | Group F card: release both, or release both plus the $25 server, or hold | D |
| 15:14:14 | Reliability's comparison: free (#325) versus the $25 server | D |
| 15:14:21 | The coordinator asks for a third option: the model on its own $7 private service | D |
| 15:14:55 | Reliability assesses it from Render's docs and recommends it: same coverage as $25 for $7 more, and a translation memory failure can no longer take down the website | R (docs read by Reliability; not re-read by me) |
| 15:19:49 | Draft #354: optional, off unless configured | D |

A: the two-option frame stood from 12:19:05 to 15:14:21, which is 2h55m16s, across three owner-facing messages. The third option was raised 7 s after the two-option comparison arrived. So it was most likely formed before reading that comparison (I).

I: the original frame came from the platform's plan list: the next web plan up is $25 (D, memory: "no 1 GB web plan"). The alternative changes the architecture, not the plan, and nobody had asked "what else could hold the model?". The owner chose between the options shown, and the cheaper recommended option did not exist until 15:14.

## 4. Testing proposal 3: memory files against the registers (0163)

Method:
- I read every register file on its stream's permanent branch and on main (D, 16:02–16:03).
- I scanned 153 issue and PR comments since Dec 21 for the highest posted `PROVENANCE_ID` per series. Records posted elsewhere, such as in PR bodies, are not counted, so "highest posted" is a lower bound.
- I compared both against each memory file's statements.

| Series | Register, permanent branch | Register, main | Highest posted (comments) |
|---|---|---|---|
| TR | 172 rows, ends 0172 (47656714, 02:47) | 188 rows, ends 0188 | 0192 |
| SRE | 213 rows, ends 0214; **0205 missing** | ends 0125 | 0214 |
| FAQ | ends 0050 | ends 0049 | 0048 |
| VISA | ends 20261223-189 | same | 20261223-195 |
| MKT | ends 0123 (c29c9cf1, Dec 21) | ends 0138 | 0123 |
| COORD | ends 0209 | ends 0207 | 0203 |
| GROWTH | ends 0017 | ends 0017 | 0020 |
| METHOD | ends 0159 | — | — |

Memory lines that no longer match. Owners are named by thread, and each line is quoted or paraphrased without contact details.

| File (owner) | Line | Now |
|---|---|---|
| translation-audit (Translation) | "Register … on the branch ends at 0141. IJB-TR-0142..0169 exist only as GitHub comments" | The permanent branch ends 0172, main ends 0188 |
| translation-audit | The last state bullet says both "Next ID 0193" and "Next ID 0190" | 0192 is posted, so 0193 is right and 0190 is stale |
| translation-audit | "ijoboard.com is blocked by this cloud environment's network allowlist" | Contradicts "ijoboard.com is allowed" in the same file; the live sample at 15:03 worked |
| translation-audit | "Release order: #251 -> #298 -> #296 -> #300 … nothing moved since Dec 17" | All four released Dec 23 |
| translation-audit | No queued-append note | 0189–0192 are posted but in no register I read |
| faq-workstream (FAQ) | "Register … ends at 0025. IJB-FAQ-0026 … queued" | The branch ends 0050 |
| faq-workstream | "Open reviews: Growth … No reply as of Dec 21" and "Remaining open review: Marketing Strategy" | The same file says Growth signed off, and John approved the opening "replacing the Marketing review" |
| faq-workstream | "Release order … #302 FAQ -> #305 Publisher" | Both released |
| site-reliability (Reliability) | "Register … ends at 0177" and "register now ends 0179" | The branch ends 0214 |
| site-reliability | "0205 claim #160 7991147706" | **0205 is missing from the branch register** (gap between 0204 and 0206) |
| site-reliability | "separate $7 private translation service (recommended, ~1 day build)" | Draft #354 exists since 15:19:49 |
| site-reliability | "Until #300 lands (smoke fix b4349ffb) …" | #300 merged at 10:40 |
| visa-directory (Visa) | "… so docs/visa-provenance.jsonl ends at 165" and "now ends at VISA-20261223-179" | The branch ends 189 (190–195 are posted and sit on stacked PR branches) |
| visa-directory | "Release order … #300 head 1be1c820. Production dee43b0c" | Released; production is 7477f7fc |
| marketplace-billing (Marketplace) | "Last used IJB-MKT-0138 (in main via #328); next is 0139" and later "Register last used 0141" | The file contradicts itself. Main ends 0138, and the permanent branch's register is still at 0123 from Dec 21. |
| publisher-operations (Publisher) | "register … last used IJB-COORD-0176 (Dec 21)" and "Last used ID is now IJB-COORD-0192" | The branch ends 0209; the same file says "Next ID 0210" |
| growth-job-links (Growth) | "0018–0020 … queued for append at next sync" | Still true after 12h25m. Not wrong, but the append has not happened. |
| growth-job-links | "Next in release queue: #298" | Released 10:18 |
| apply-flow (Marketplace) | "#309 … releases as group D after Reliability's retest" and "Render forwarding CF-IPCountry unverified" | #309 is live since 12:26. The header was verified 12:54 (MEMORY.md and marketplace-billing say so). |
| MEMORY.md (coordinator) | "FAQ patch B PR and #318 are NOT approved yet" | Patch B (#321) was approved at 12:12 and is live; #318 is still unapproved |
| methodology-research (mine) | "Director checkpoints up to 043"; "IJB-TR-0173 is posted but not yet registered"; "Row 146 still lacks 7723742050" | 044–046 have been answered; main's TR register reaches 0188; row 146 was repaired (pass 26). I fix these in this pass. |

Counts (A): 21 stale or contradictory lines in 9 of 10 files. Of these:
- 11 concern register or ID state,
- 6 concern release state,
- 4 are internal contradictions.

The stale lines are almost all early lines that later appends superseded but did not remove. Every file is append-mostly. A later line is usually right, so a reader who stops at the first match gets the wrong answer. That is the mechanism of pass 23's 36-hour Headcount error (I).

One check came out clean:
- The marketplace memory cites #199 comment 7992684649 for an employer email.
- I checked that comment for addresses and names. It contains only the business's own support address as sender (D).
- So John's rule on public contact details holds there.

What this test says about proposal 3:
- A mechanical memory-against-register check is cheap. It took about 2 minutes of API reads.
- It finds real gaps that no one had reported, including the missing SRE-0205.
- It cannot judge prose state, such as "#309 releases as group D", without reading the PR. Six of the 21 lines are of that kind.
- Revised proposal: when a line is superseded, replace it rather than append after it. Run the check before each hourly run, not after.

## 5. Pass 26 proposals: adoption so far (0164)

| Proposal | Observed | Basis |
|---|---|---|
| 1. Bind the card to heads | 15:02:19 coordinator: "Please merge only the exact heads you tested, and if any of the 14 has moved since the card, tell me before merging." 15:03:06 Reliability: "Heads at 14:59Z all match what I tested at 14:11Z … I'll check them again just before merging." The card itself still lists no SHAs. | D |
| 2. Scope on results | 15:12:34 project chat to the owner: "The warning about corrupt restores comes from our own test. We haven't tested Render's snapshots." #334's body is still not reconciled at 16:03. | D |
| 3. Write-through | #346's body gained its /privacy section by 15:03:06 (D, now at line 42). The memory test in §4 shows the general case unaddressed. | D |

Adoption is partial and by request, not by rule (I). It is too early to say whether it holds.

## 6. Status (0165 is the submission record)
Unknowns:
- Whether the model ran at all in the first 10 minutes after the 13:20 restart.
- Whether the $7 service works on the private network (NOT VERIFIED by Reliability either).
- Records posted outside comments, such as in PR bodies, were not counted in §4.
