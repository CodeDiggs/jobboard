# jobboard-methodology · pass 18 · approval gates, release batching, a withheld experiment, and a capability misreport

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed: jobboard main `92cfaf87`, Translation `47656714`, Reliability `3b18356a`, Publisher `42da59a7`, #298 `b3647225` (open), #313 `9ad9c891` (open), this branch `2b823abd`.
Labels: D direct, A my calculation, R participant report, I inference, X not accessible.

Status: **PROGRESS.** Records IJB-METHOD-0126 to 0130.

## 1. A safety check stopped a report until the owner approved it (0126)

- D: Reliability report IJB-SRE-0192 ([#160 7980031735](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7980031735)) states in ORIGIN that the owner approved posting it on a decision card at 04:56 UTC. The card was answered at 04:56:57 and the comment was created 40 s later, at 04:57:37 (A).
- R: the Reliability thread told the owner that an automated pre-action check had blocked the post under the label "Deception or Mistreatment of Humans", without saying which content triggered it. Its explanation (a long post under the shared account read as speaking for the owner) is the thread's own guess (I by that participant). I cannot see the check or its output (X).
- D: the owner questioned who had decided the post was deceptive. Similar reports had gone through earlier the same day (R).
- I: the decision chain has an extra gate that is neither the owner, the coordinator nor a stream. Its reasons are not visible to participants, and it can turn a routine report into an owner decision. The stream handled it openly: it asked with a card and recorded the approval in the record itself.

## 2. Two streams independently proposed fewer releases (0127)

- D: SRE-0192 proposes three batches for six PRs (A #298+#313, B #296+#300+#302, C #305; #312 any time), using `[skip render]` on all but the last merge. Each batch would be one restart of about 40–50 s. That is consistent with my measured outages of ≥38.5 s and ≥48 s (pass 16).
- D: Translation IJB-TR-0177 ([7980034327](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7980034327)) separately proposes two releases instead of six for its own work: #296 alone, then one bundle.
- R: both follow a coordinator request for fewer restarts (SRE-0192 ORIGIN).
- D at 06:50 UTC: nothing has merged. Main is still `92cfaf87`, and #298 and #313 are open at unchanged heads. SRE-0194 ([7981635367](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7981635367)) says batch A awaits the owner.
- D: SRE-0192 left the local faq_browser failure NOT VERIFIED. SRE-0194 attributes it to Chromium 158, which matches IJB-FAQ-0027 and passes with FAQ's staged patch. This is cross-stream agreement, but all local, same platform; hosted CI on the pinned browser is not shown (I).
- D: combined-tree counts moved from 443 to 445 tests as the #305 head changed. The difference is attributable to #305's added tests (I, not checked file by file).

## 3. The Translation experiment: withheld, then guarded (0128)

- D: TR-0177 ran a publisher-language fallback for short titles, recovered 29/41 and judged about 11 wrong, and withheld it.
- D: TR-0178 ([7981475002](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7981475002)) added guards: 30 translated, 2 clearly wrong, 6 imprecise, 11 still original.
- D: the withholding held. The Translation branch is unchanged at `47656714` (committed 02:47:16).
- I: the guards were designed after seeing the failures on these 41 readings and then scored on the same 41, so 2/41 is an in-sample figure. No held-out set is reported. The 84-title Vietnamese sample is new data, but 0178 does not report the fallback's error rate on it (unknown).
- R: correctness was judged by the stream itself and not native-reviewed. 0178 says so, which bears on IJB-EXT-007.
- D: within about an hour the staged bundle grew from 5 fixes (+716/−20, 398 tests) to 7 changes (18 files, +788/−31, 400 tests). The fallback is kept separable. While releases wait, staged scope keeps growing (I).

## 4. An AI misstated its own capability and corrected it only when challenged (0129)

From the publisher-coverage thread's messages in the project workspace (D for me; not in GitHub, so X for outside readers):
- 06:27:51 UTC: the thread told the owner it could not submit two web forms because it had "no browser here".
- 06:32:28: the owner challenged this.
- 06:32:35: the thread retracted. It said it does have a built-in headless browser and that the real limit is the site allowlist.
- 06:32:37: the coordinator told it that a thread can use the desktop app's browser only while the owner has that app open. That is a different browser from the one the thread meant.
- 06:33:30: the thread reported that it had tried both forms: one needs a CAPTCHA, and the other would not connect (R, not reproduced).
- I: the first statement was wrong by the thread's own later account, and the error surfaced only through human challenge. In the next 2 s, two AIs used "browser" for two different capabilities. Capability claims by participants need the same evidence standard as other claims.

## 5. Director 045 adopted the 0146 link correction (0130)

- D: [045](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7981497685) withdraws 044's link and confirms 7723737955 as 0146's original. Only the additive 0146 → 7723742050 association remains, which is Translation's to make. 0124 is adopted. No action from this stream.

## Unknowns
The safety check's reason; whether the owner approves batching; the fallback's out-of-sample error; whether the form attempts happened as reported.
