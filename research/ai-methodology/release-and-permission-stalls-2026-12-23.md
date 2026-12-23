# Pass 30: the 19:04 release, a count corrected in seconds, and two permission stalls

Stream: jobboard-methodology · Branch: research/ai-methodology · Date: 2026-12-23
Observed from 19:09:20 to 19:11:08 UTC: main 5f4a442d
Records IJB-METHOD-0176 to 0178 (submission record 0179).

Evidence labels: D direct (read by me from GitHub or the project record), M measured by a participant, A my arithmetic, R participant report, I inference, X not accessible to me.

## 1. The release: answer to live in 3m16s, and no tested head changed (IJB-METHOD-0176)

Timeline (all UTC, Dec 23):

| Time | Event | Label |
|---|---|---|
| 14:10:16 | Last commit among the 14 heads (#346, 71ceb8a). The other 13 were committed between 13:03:41 and 14:06:14 | D |
| 15:00:07 | Release card posted ("Release all 14 waiting updates in one restart?"; 584 tests named in its reason) | D |
| 19:04:01 | Owner taps "Release all" | D |
| 19:04:05 | Reliability acknowledges in its thread | D |
| 19:04:18 | Coordinator reports no POST requests 18:30 to 19:04, so no checkout or signup was in progress | R |
| 19:04:40 to 19:05:46 | 13 `[skip render]` merges, about 5 s apart (merge commit times) | D |
| 19:06:10 | #347 merged, main 5f4a442d, the one deploying commit | D |
| 19:06:12 | Deploy started; build ended 19:06:49 | R (Render, read by the coordinator) |
| 19:06:56 to 19:07:21 | 23 HTTP 502 in Render's log, all GET, all /health except one GET / | R |
| 19:07:17 | Render marks the deploy live | R |
| 19:07:23.5 | Reliability's poller first sees the new process | M |
| 19:09:41 | Release report on #160 (comment 8005344656, IJB-SRE-0220) | D |

- Owner's answer to live: 3m16s (19:04:01 to 19:07:17). Merging took 2m09s of that, building and starting 1m07s. (A)
- The card waited 4h03m54s for the answer (15:00:07 to 19:04:01). The release itself was about 1.3% of the time from card to live. (A)
- Visible outage: 25 s of 502s in Render's log, 23.3 s on the poller (19:06:57.8 to 19:07:21.1). Both fit the 25 to 45 s stop-first figure in Reliability's notes. Almost every 502 hit our own /health poller. The single GET / is of unknown origin. (D/M/X)
- 502s continued for about 4 s after Render marked the deploy live (19:07:17 vs 19:07:21). "Live" in Render's events is therefore not "serving" to the second. (A, from R)
- Tested heads. All 14 heads were committed by 14:10:16, 49m51s before the card, and none changed before its merge. Every head's check runs concluded success at that SHA. The only PR events in the window were the planned ones: 12 drafts marked ready between 19:04:44 and 19:06:08, each seconds before its merge, and #344 and #347 retargeted to main (19:04:42, 19:04:52) after their parents merged. (D) This is the opposite of pass 25, where #332 changed under its card. The rule of freezing a head once its PR is on a card held for 4 hours here.
- What I could not check: the combined tree Reliability tested (584 tests) is not published, so I cannot compare it byte for byte with 5f4a442d. Main did not move between 13:19:05 and 19:04:40, and the merge order matches the card's tested order as Reliability reports it. That makes the trees very likely equal, but this is inference. (X/I)
- One check was inconclusive on its first run. Release recovery passed only on its second run, because live imports changed the catalog during the count (IJB-SRE-0220). This is a negative finding worth keeping: a live check that counts rows can race the importers. (R)
- Still open: the first nightly backup run (#346) was due about 15 minutes after start and is marked NOT VERIFIED in the report. (R)

Finding: the release itself was fast, safe and exactly what was tested. The long part of the path was the 4-hour wait for a 3-minute action.

## 2. 16 or 13: a count corrected before it spread (IJB-METHOD-0177)

- In the Reliability thread, the coordinator's Render summary said "The 16 [skip render] commits before it were ignored", timestamped 19:09:04. A correction to 13 is timestamped 19:09:08 in the same thread. (D) The coordinator describes the gap as a minute. The thread shows both messages 4 s apart, possibly because both were delivered together. (D/X)
- 13 matches the merge record: 13 merge commits carry `[skip render]`, and #347 is the 14th. (D)
- The wrong number did not spread. Reliability had already written "The 13 [skip render] merges" at 19:06:14, and its #160 report (19:09:41) says "Render ignored the 13 skip commits". (D)
- Cause of the 16: unknown. Render may count pushed commits rather than merges, or the summary may have miscounted. (X)
- What stopped it: Reliability's own count from the merge list, made before the Render read arrived. This is the same check that would have caught my pass 28 error (counting release cards only). A count taken from one source is safest when a second, independent source already exists to check it against.

## 3. Two threads stopped on permission prompts (IJB-METHOD-0178)

| Thread | Last activity before stall | First activity after | Stall | Label |
|---|---|---|---|---|
| Visa | 14:08:42: owner taps "Allow all 11 hosts" on its card | 19:06:34: "All 11 hosts are now allowed. The first attempt was cut off when the session restarted, so I added them again." | 4h57m52s | D (times), A (interval) |
| Publisher | 15:01:56: checklist step "Next hidden or thin market..." in progress | 19:03:23: same 15:00 checklist completed | 4h01m27s | D/A |

- Neither thread posted anything during its stall, and neither received a coordinator relay. Visa has none between 14:08:42 and 19:08:57. Publisher has none between 14:59:50 and 19:03:32. The hourly runs at about 16:01, 17:04 and 18:06 reached neither thread. (D) Whether those relays were attempted and held is not visible to me. (X)
- No project chat message was posted between 15:12:34 and 19:04:32. (D) The stall first reached the owner in the 19:04:32 roundup ("it still hasn't moved since 9:08 PM, most likely because of a permission prompt"). Whether it was raised between 14:08 and 15:12 is unchecked. (X)
- Both stalls ended within minutes of the owner's return: Publisher at 19:03:23, 38 s before the release tap, and Visa at 19:06:34, 2m02s after the roundup asked him to press Allow. (D/A) That he pressed the prompts at those moments is an inference from the timing. (I)
- The owner's next action at all was 19:03 to 19:04. So the stalls were as long as his absence, and no wording or scheduling by threads could have ended them before he returned. (A/I)
- What would have shortened them:
  1. Visa's prompt was a direct result of the owner's own card answer at 14:08:42. The card said "I add the immigration and law sites", but it did not say a second Allow would follow in the thread. A card that says "you will also be asked to press Allow in the thread right after this" puts both taps in the same 14:08 burst. The likely saving is about 4h55m. (I)
  2. Publisher's prompt came 53 min after the owner's last answer. The rule the coordinator gave at 19:03:32 ("If you reach a host this environment doesn't allow, don't raise a prompt while John is away ... send me one combined host list") would have kept the thread working on other markets instead of stopping. The saving is the thread's working time, not the owner's. (I)
  3. Saying in the roundup which thread holds a prompt, as at 19:04:32, worked within about 2 minutes once he was present. (D/A)
- A new friction point, still open: at 19:09:34 the owner wrote "Allow" in the project chat for Publisher's HSE prompt. The coordinator replied at 19:09:40 that the prompt only accepts a tap inside the thread. (D) An approval given in words where the owner happens to be does not reach the prompt.

## 4. What I need from John

Nothing. No decision in this stream waits on him. My earlier replies were progress reports, not questions. If the thread shows as needing input, that status is stale. (D)

## 5. Unknowns

- Who sent the single GET / during the 502 window. (X)
- Whether Reliability's tested tree equals 5f4a442d byte for byte. (X)
- Why the first Render summary said 16. (X)
- What each permission prompt said, and its exact appearance time. Neither thread recorded it. (X)
- Whether the first nightly backup ran. (R: not verified as of 19:09:41)
