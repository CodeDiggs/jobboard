# C03 failure timing reconstruction — IJB-EXT-PROV-0031

Inputs:
- Archived GitHub Actions job 148835453530 (run 48453515018, push, head `ea165aef2402eeb35fd75c0c69193b594ce82f65`). Log timestamps were parsed by the reviewer (A).
- The Site Reliability & Releases incident timeline, #177 comment 7604984314 (2026-12-11 00:11:25Z). The worker reconstructed it from Render logs, which the reviewer cannot access (R).
- `render.yaml` at `b242a5a30c97747e0829086de4cf9c9222a36db2`: `plan: 0.5c-512mb`, `numInstances: 1`, attached `disk` (5 GB) (D).

## Language blocks in the job (reviewer parse)

| Order | Language | First record (UTC) | Last record (UTC) | Records |
|---:|---|---|---|---:|
| 1 | vi | 02:04:48 | 02:04:59 | 7 |
| 2 | en | 02:05:15 | 02:06:20 | 5 |
| 3 | cs | 02:06:36 | 02:07:26 | 5 |
| 4 | de | 02:07:41 | 02:08:24 | 5 |
| 5 | es | 02:08:40 | 02:09:37 | 5 |
| 6 | fr | 02:09:53 | 02:10:58 | 5 |
| 7 | ms | 02:11:07 | 02:11:24 | 5 |
| 8 | ja | 02:11:31 | 02:12:03 | 5 |
| 9 | zh-Hans | 02:12:10 | 02:12:37 | 5 |
| 10 | zh-Hant | 02:12:44 | 02:13:05 | 5 |

## Failures against the release transitions

| Failure class | Count | When recorded (job log) | Worker-reconstructed hosting events (R) | Reading |
|---|---:|---|---|---|
| Unexpected deployed translation revision/language | 7 (all vi) | 02:04:48.6 to 02:04:59.2 | #170: previous release `65c672a8` serving; old worker TERM 02:04:58.321; replacement live 02:06:32 | The first language block ran before the new release was live. The concentration in Vietnamese is an artifact of test order. |
| Detail HTTP 502 (#170 window) | 6 (en ×5, cs ×1) | 502 retries 02:04:59.5 to 02:06:25.8; failures recorded 02:05:15 to 02:06:36 | 502s sampled 02:04:59.363 to 02:06:35.911 (55 responses) between old-worker stop and replacement start | Inside the single-instance restart gap |
| Detail HTTP 502 (#172 window) | 2 (es, fr) | 502 retries 02:09:21.5 to 02:09:43.5; failures recorded 02:09:37 and 02:09:53 | #172: old TERM 02:09:14.651; new Gunicorn 02:09:48.887; live 02:09:52; 502s sampled 02:09:16.855 to 02:09:58.070 (46 responses) | Inside the second restart gap |

All 15 failures in C03 coincide with release transitions. None is a recorded content defect.

The job's HTTP helper retries 502/503/504 for about 15 s (5 s, then 10 s). Each restart gap lasted about 41 to 97 s, measured from the sampled first to last 502.

Limits:
- The hosting timeline is participant-reconstructed from logs the reviewer cannot read.
- The parse covers one job.
- No conclusion is drawn about other releases or about user impact.
