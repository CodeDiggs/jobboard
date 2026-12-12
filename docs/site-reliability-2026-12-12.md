# Site Reliability & Releases · December 12, 2026

All times are UTC. [Incident #177](https://github.com/CodeDiggs/jobboard/issues/177) tracks availability. [Marketplace #199](https://github.com/CodeDiggs/jobboard/issues/199) tracks billing acceptance. The [previous report](site-reliability-2026-12-11.md) and the [append-only register](site-reliability-provenance.jsonl) retain the December 10 timeline, agreement isolation, worker shutdown and saved checkout work.

## Release coordination · IJB-SRE-0041

The coordinator proposed this role (0001). John Giles assigned it (0002) and prioritized billing (0015). Reliability acknowledged the original pickup (0003). [Today’s continuation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7639607028) fast-forwarded `operations/site-reliability` from `fd700a19` to `827c5010` while Render was serving `60f1cd91`. All six public employer checks passed at 00:08. Under the [coordinator’s sequence](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7620515535), Visa claimed the next ready release. A provisional conflict indication for Translation #215 cleared on refresh. A local merge trial succeeded, leaving validation of the combined code with Translation.

## Worker replacements · IJB-SRE-0042 and IJB-SRE-0043

| Release | Retiring master shutdown to new command | First and last sampled 502 | Recovery |
| --- | --- | --- | --- |
| Dec 11 [#240](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7639725795) from `ee89bdca` to `60f1cd91` | 12:11:20.440 to 12:11:47.384 | 43 of 390 requests, 12:11:19.999 to 12:11:56.690 | First health 200 at 12:11:59.798. Canonical home 200 at 12:12:11.841. |
| Dec 12 [#237](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7639674254) from `60f1cd91` to `d6e39fac` | 00:09:31.739 to 00:09:50.940 | 20 of 121 requests, 00:09:35.739 to 00:10:02.686 | Render reported live at 00:09:59.726. Health still returned 502 afterward, then 200 at 00:10:09.151. Pricing passed at 00:10:19.419. |

The linked timelines give the request windows, route counts, checks and first observed recoveries. Each set of 502s matched a second status-filtered query. Counts include synthetic traffic. A gateway response has no verified worker SHA or cookie state. Neither interval contained a checkout or provider webhook POST.

After #237 an empty-cookie visitor reached the agreement, initially got 428 on jobs, accepted the HTML form and opened home, the Cabo Verde list, matching detail 170101 and its EEAS application link. The Hong Kong feed parsed as Atom. Two initial listing stream IDs differed from the API. At 00:11:20 the before, stream and after revisions matched. The stream can deliver a previously cached revision before polling resumes. The precise source of the earlier differences was not established. [Visa verification](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7639665154) · [Recovery handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7639677554)

## Two Swedish publications on December 11 · IJB-SRE-0043

On `60f1cd91` an incomplete 14:25:42 refresh preserved the previous inventory. The next two update-to-publication intervals were 15:36:50.655–15:37:20.454 (42,881 rows) and 21:36:45.907–21:37:14.544 (43,074 rows). A homepage request received 303 during the first write. No edge traffic was recorded during the second. The incremental worker logged a lock at 21:37:09.160. Publisher Operations owns that feed.

Across 11:52:15 on December 11 through 00:08 on December 12 there were eight agreement submissions and one login, zero checkout or payment delivery POSTs and zero HTTP 503s. [Edge and application evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7639725795). The publication intervals are measured wall times. Exact lock duration and the result for a real employer during an import remain unknown. [Marketplace independently reported no genuine payment, fulfillment or payout through 00:05](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7639614672).

## First checkout during an import · IJB-SRE-0044 and IJB-SRE-0045

Two concurrent new checkouts consumed both ordinary request threads while SQLite's catalog writer held a transaction. Even the separately stored agreement had to wait for a thread. Health and listing reads have independent pools, so a green health response alone missed this failure.

The [control](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7639746786) and [candidate](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7639852784) used the hosted Flask and ASGI stack, isolated SQLite, two different private Standard drafts and a simulated live-mode provider. A Swedish snapshot of 501 synthetic listings paused after 250 rows inside the actual publication transaction. A first fixture omitted the agreement challenge cookie. The table uses the corrected flow, which passed the cookie and matching form value.

| Revision and hold | Both new checkouts | Home / pricing / fresh agreement |
| --- | --- | --- |
| `d6e39fac`, 29.799 s | 503 after 10.037 and 10.036 s | 10.031 / 10.032 / 10.033 s |
| [#253](https://github.com/CodeDiggs/jobboard/pull/253), 29.799 s | 200 after 29.975 and 30.003 s | 24 / 21 / 28 ms |
| #253, 28.637 s | 200 after 28.822 and 28.826 s | 25 / 21 / 31 ms |
| #253, 36 s | 503 after 35.235 and 35.196 s | 9 / 12 / 25 ms |

The second successful run also resumed a saved checkout in 27 ms while both first requests waited. Each draft opened exactly one session in the provider fixture. The 36-second hold returned `Retry-After: 10` with both drafts still at attempt one and no provider creates. Manual retries succeeded after publication. No payment was made.

The checkout POST pool has three threads. The initial conditional update alone gets a 35-second SQLite wait in production. It restores the previous connection setting before the session releases the connection. A competing edit returned 409 before provider access. Webhook handling, provider idempotency, price, feed logic and instance size are unchanged. Three blocked checkouts can still queue the next one. A worker replacement can also interrupt a wait.

Recheck from `backend` with `python -m unittest discover -s tests -q`. The candidate ran 353 tests with one skip. The new Marketplace fixtures cover timeouts, rollback and edits. The hosting test checks routing while two checkout requests wait. [Coordination notice](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7639747120) · [Release intention](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7639853113)

## Deployed checkout change · IJB-SRE-0046

[Render](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dce97d68bjmc73fqu080) replaced `d6e39fac` with [37c7d046](https://github.com/CodeDiggs/jobboard/commit/37c7d046611458f9a5fac777e20d109a4dc6f5f5). The tested head `3e3c1c26` and deployed merge have the same tree `a9b1aca1`. [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/48904873606), [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/48904873622) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/48904873585) passed.

| UTC | Observation |
| --- | --- |
| 00:22:12.773–00:22:58.685 | Deployment began. The retiring worker had zero active listing subscriptions at shutdown. |
| 00:23:02.948–00:23:30.177 | 12 gateway errors in 55 requests from 00:22 to 00:24. Nine matched monitoring IDs. Other failures were one health read, service-host home and banners. No checkout or webhook POST. |
| 00:23:18.627–00:23:37.482 | New command 19.942 seconds after the old master shutdown message. Listener bound at :24.503, Render reported live at :26.074. First subsequent 200s on the webhook OPTIONS, plans and health checks were at :37.309, :37.312 and :37.482. |
| 00:23:45–00:24:27 | Service host redirected to the agreement. All six billing checks passed with live mode, portal readiness, preview off and all four published USD offers. A separate guest accepted the HTML agreement, opened home, Cabo Verde and detail 170101, read the Hong Kong feed and matched the stream to both revision reads. Banners, health and plans passed again. |

[UTC incident evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7639957421) · [Billing evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7639962998) · [Coordinator and methodology handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7639963280)

## Remaining evidence

The 502s recurred with zero active subscriptions. Worker shutdown and the platform live marker do not establish the interval of routing unavailability. Seek provider routing and disk handoff events for the next replacement. Continue checking the public routes after the live marker. During the next normal large publication, compare the update interval with aggregate checkout and webhook statuses. Keep first-payment, fulfillment and payout verification with Marketplace. No new hosting expense or destructive production change was authorized here.
