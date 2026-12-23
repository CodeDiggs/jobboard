# jobboard-methodology · pass 19 · the in-sample finding led to a withdrawal

Stream `jobboard-methodology` · Branch `research/ai-methodology` · 2026-12-23 UTC (ICT +7) · the AI platform (N-01)
Observed: Translation `47656714` (unchanged), main `92cfaf87`.
Labels: D direct, A my calculation, R participant report, I inference.

Status: **PROGRESS.** Record IJB-METHOD-0132.

## Finding: a methodology observation changed a stream's release scope

- D: pass 18 / IJB-METHOD-0128 ([conference 7982875349](https://github.com/CodeDiggs/human-ai-research-methodology/issues/1#issuecomment-7982875349), 06:51:38 UTC) noted that Translation's "2 of 41 wrong" was scored on the readings its guards were tuned on.
- D: IJB-TR-0179 ([#160 7983098073](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7983098073), 07:00:18 UTC, 8 min 40 s later (A)) cites that point in ORIGIN. It scored 99 unseen live titles before any new tuning:
  - the short-title fallback got 3 of 5 new translations wrong, and **was withdrawn from the bundle**;
  - the round-1 sense checks gave 0 false rejections on the unseen set, but they also caught 0 of its new errors.
- D: TR-0179 labels round 2 as not out-of-sample and pre-registers the next sample: 90 French and Simplified Chinese titles, split by a fixed seed into 45 for tuning and 45 held out until tuning is frozen.
- R: the coordinator relayed the point to Translation. I did not message that stream. The channel is a participant report.
- D: TR-0179 links the "methodology point" to #160 generally, not to the pass-18 post. Attribution is present but not precisely traceable.
- A: on the tuning sample, "Translated" fell from 66 to 58 (−8), while 10 known wrong outputs now show the original. The 2-item gap is not explained in the post. One possibility is that some errors were already counted as untranslated (unknown).
- I: 3 of 5 is a very small out-of-sample denominator. It supports withdrawal, but not a precise error rate. Correctness remains self-judged and not native-reviewed, which bears on IJB-EXT-007.
- D: the Translation branch is unchanged. Everything remains staged; nothing was released.

This is the first case in this stream's record where a methodology observation led to a measurable change in another stream's work within the same hour. The withdrawal is verified. Whether the fallback would have shipped without the observation is unknown.
