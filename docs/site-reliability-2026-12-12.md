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

## Publisher release preparation · IJB-SRE-0047

The first [#246 browser run](https://github.com/CodeDiggs/jobboard/actions/runs/48905582547/job/150407523975) could not find the Vietnamese title for Sint Maarten fixture 33. On the trial merge of `e0cd6d5f` with `95f0c14f`, the new source freshness condition hid the entire card. With no verification row or one 25 hours old, the SX list was empty and detail 33 returned 404. A current refresh restored the list and detail 200. Curaçao 34 remained visible in every case. On the same trial merge the 28.637 s publication hold still allowed two first checkouts to open in 28.790 and 28.793 s. The saved checkout resumed in 34 ms and the fresh agreement took 27 ms.

[Reliability reproduction](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7640037820) · [Cross-team handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640038092) · [Publisher’s fixture correction](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640078124). Publisher seeded the verification timestamp on its own branch. Production expiry logic and both language assertions were retained.

## Signed-out browser check · IJB-SRE-0048

At 00:29–00:30 on `37c7d046`, a signed-out browser with an existing agreement and Vietnamese selected opened the [Cape Verde link](https://ijoboard.com/?country=CV) from the homepage. The single card and detail showed the same translated EEAS trainee title. The Apply link pointed to the official delegation notice. Detail 170101 returned 200 at 00:30:07.130. The fresh agreement check was a separate session. No application was submitted. The 00:24–00:31:10 edge filter returned zero 502s or 503s and only three POSTs, all agreements.

The [corrected Translation run](https://github.com/CodeDiggs/jobboard/actions/runs/48906095855) passed on `615b6539`. The combined Publisher candidate `e69a51f7` differed from the previous trial tree only in the browser fixture and its provenance entry. The full backend run had 360 tests with one skip and no failures. [Evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7640102485) · [Handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640107744)

## Publisher replacement · IJB-SRE-0049

All [three synchronized checks](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640149880) passed on `e69a51f7`. Publisher [claimed the release](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640151883) and merged #246. [Render](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dce9d1h5efls738ji530) replaced `37c7d046` with `e27fe86b` on the same tested tree `a108a1d5`.

| UTC | Evidence |
| --- | --- |
| 00:34:14.090–00:35:00.585 | Deployment started. The retiring worker received TERM at 00:34:59.355 and two listing streams completed 200 at :59.469. |
| 00:35:03.217–00:35:52.223 | 36 HTTP 502s across 49.005 seconds in 113 requests over 00:34–00:36:20. Thirteen matched monitor IDs. Twelve local timeouts without response IDs were excluded. No checkout or webhook POST. |
| 00:35:36.796–00:35:56.803 | New command 36.211 seconds after the old master shutdown log. Listener at :42.836, Render live :49.892. Health passed at :51.176 and failed at :52.222. The last listing version failure was at :52.223. A Sint Maarten listing published at :52.341. Webhook OPTIONS, health and plans passed again at :55.607, :55.834 and :56.803. |
| 00:36:01–00:36:35 | Fresh agreement, home, banner reads, Cabo Verde list, detail and Hong Kong Atom passed. Seven EEAS posts published at :19.619. The stream matched the API at :27.095. The additional 25 edge records had no 5xx. |

Confirm recovery across multiple routes and repeated requests. A single successful health probe preceded a subsequent gateway failure. [Timeline and billing evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7640217791) · [Release handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640221079)

## Employer return after checkout · IJB-SRE-0050–0052

The original Reliability worker [resumed at `cadc3872`](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640495750) and moved the permanent branch forward to `a34f0f76`. On the serving `e27fe86b` at 00:48, all six public billing checks passed. The 00:38:39–00:49:15 edge review found two agreements, no checkout or billing webhook POST and no HTTP 500, 502, 503 or 504. The [coordinator gave the tested fix release priority](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640602424). These three entries reconcile the earlier worker's dated GitHub reports. The successor verified that both branch and main registers ended at 0049 before appending them.

In an isolated Chromium session with an existing synthetic employer and one private draft, load `/?view=employer&checkout=return`. Interrupt each request separately, restore service, and advance the browser clock in seven ten-second steps. The [original build](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7640572377) stayed impaired after 70 simulated seconds. Manual reload worked in all three cases.

| Interrupted read | Before #260 | [Candidate on b82293c3](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7640678031) |
| --- | --- | --- |
| Profile 502 | Valid employer session looked signed out | Same signed-in employer restored |
| Plans 503 | Guest and employer prices failed. Checkout missing | Prices and checkout control returned |
| Placements 504 | Placement error. Checkout missing | Private draft and checkout control returned |

The candidate delays successive retries by 5, 10, 15, 15 and 15 seconds plus request time. Only these reads opt in and only HTTP 502, 503 and 504 qualify. A control showed that a zero-height local font caused early visibility failures. The original worker retained the assertions and supplied process-local fonts. The build, scoped lint and checkout, placement and consent cases passed. The backend ran 360 tests with one skip. [Marketplace notice](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7640678271) · [Candidate handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7640678550) · [Regression](https://github.com/CodeDiggs/jobboard/blob/b82293c34eb40990bc4974754e4dfc77dc4857e9/jobboard-frontend/tests/marketplace_checkout.py)

## Succession and release of #260 · IJB-SRE-0053–0054

John Giles transferred the existing `jobboard-site-reliability` assignment to a successor after the originating conversation became read-only. The [successor acknowledgment and window claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7641538919) followed the prior worker's handoff. [#260](https://github.com/CodeDiggs/jobboard/pull/260) was open and directly based on `d4bfb935`. [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/48909655629), [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/48909655617) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/48909655592) passed on `b82293c3`. Production was serving `e27fe86b`. Only documentation differed from main. There was no queued replacement. The preflight at 01:42:46 passed all six checks. Published feed updates had completed at the last check. The NAV worker deferred a refresh after HTTP 401 at 01:38:16. The coordinator notice passed this to Publisher Operations without changing a credential.

The successor merged the verified head as [a15cb7b7](https://github.com/CodeDiggs/jobboard/commit/a15cb7b7c25840a3d412edf57dba85fdbc7c6544) and verified identical tested and merged trees, `1285ff67cacd411fea72e5c7174ab1f9866e7415`. The local Git client could read the repository but lacked push authentication. A non-forced GitHub ref update advanced the existing branch from the expected head. A subsequent fetch confirmed the result. [Render](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dceadl6q1p3s73c9n0u0) started one automatic deployment.

| UTC | Observation |
| --- | --- |
| 01:43:45–01:44:33.779 | Merge at 01:43:45. Deploy started at 01:43:48.048. The old worker published 1,113 NRW jobs at 01:44:23.125. TERM at 01:44:32.348, zero active listing subscriptions, ASGI shutdown at :33.015, retiring master shutdown at :33.779. |
| 01:44:38.274–01:45:09.193 | 13 gateway errors across 30.919 seconds in 60 distinct edge records between 01:43:25 and 01:45:40. A separate 502 query matched all 13. Four each on health, plans and webhook OPTIONS matched the monitor by request ID. The remaining GET was on the service-host homepage. All three POSTs were synthetic agreements. |
| 01:44:55.850–01:45:09.193 | Replacement command 22.071 seconds after master shutdown. Listener at 01:45:02.735, reported live at :08.737. Four 502 records followed that marker. The initial monitor setup timed out during connection establishment before obtaining a terms response. It had no edge response ID and is excluded. |
| 01:45:15.905–01:45:35.459 | First subsequent 200s on webhook OPTIONS at :15.905, health at :16.055 and prices at :17.046. All six billing requests succeeded. Three more rounds of these three probes succeeded on the continuing session, with no cookies sent to the webhook. |
| 01:45:26–01:45:50 | An independent guest received 303 for home and 428 on jobs, accepted via HTML and reached home, banners, the Cabo Verde list, detail 170101 with the same title and an official EEAS URL, and the Hong Kong Atom feed. The third listing stream revision matched the current API at :31.820 client time. The service-host home gave 303 at :50.524. |

Prices and terms matched Standard $29, Featured $59 and Spotlight $99 for 30 days, and Sponsor $49 for seven days. Checkout mode was live, checkout and portal flags true and preview false. The delivered `index-ZHVsQJzS.js` matched the local build byte for byte, SHA-256 `d8bca2852f81f764426012c1d9c302976074fd586203c5a3e6c451bdd71e521c`. The successor reran the isolated checkout and retry cases on that build. Recovery succeeded on the final allowed GET. Persistent failures stopped at six reads. Profile 401 and placement 429 each stopped after one request. A deliberately failed checkout remained the only POST and never reached the simulated provider.

Between 01:45:40 and 01:52:46 the additional request filter found zero 500, 502, 503 or 504 responses. The replacement's available one-minute samples through 01:54 peaked at 269,197,300 of 536,870,900 bytes (50.1%) and 0.13265 of 0.5 CPU (26.5% of the allocation). CPU samples for this worker start at 01:47. They do not cover peak startup. OPTIONS confirms route access. There was no provider checkout or delivery in the measured replacement window. The initial HTML request can still fail before client code runs. Neither the exact continuous outage nor customer impact is known.

[Incident evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7641599435) · [Billing verification](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7641604098) · [Window released to the coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7641604431)

## First checkout as an import worker retires · IJB-SRE-0055–0057

The [earlier 0056 rehearsal](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7641716640) and the larger follow-up below used isolated stores. For comparison the deployed DfE importer logged an update at 01:49:18.416 and publication of 5,493 vacancies at 01:49:22.315. There were no edge requests during those 3.899 seconds. The 01:45:40–01:54:45 production POST query was empty. The following timings describe synthetic traffic only.

**Restore control, 0055.** The successor ran Marketplace's [existing multi-process test](../jobboard-frontend/tests/marketplace_storage.py) with PostgreSQL 16.2 and psycopg 3.3.10 on loopback. Both workers enforced document sharing and withdrawal. The pre-withdrawal backup restored a readable copy of the withdrawn application. The later backup kept the withdrawal. A replacement key could decrypt neither surviving document. This repeats [Marketplace's earlier observation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7608106716). It establishes why restoring an old snapshot alone would be unsafe.

**Reproduction on a15cb7b7.** These steps describe the test harness. They use the same server code in both worker generations. No production snapshot, credential, employer, charge, or feed download was used.

1. Build the frontend. Copy the backend and public build into separate temporary folders excluding instance files, environment files, caches and databases. Run Gunicorn 27.0.1 with the [hosted ASGI and shutdown settings](../backend/render_gunicorn.py), binding each process only to loopback. Use [the hosted Flask factory](../backend/render_app.py), fresh signing and document keys shared across the pair, preview off and external collectors disabled. Keep the real LiveBoard wrapper. Use a temporary SQLite catalog and receipt store for sequential replacement, or Marketplace's disposable PostgreSQL cluster for overlap.
2. Register a synthetic employer through the agreed session. Seed one earlier Swedish job with external ID 0. Save a private US Standard draft at USD 29. Use a simulated live-mode provider that checks the amount and placement/attempt idempotency key, counts creations and returns a fixed session for retrieval. Keep all provider traffic local. Use the agreement flow on each fresh guest and reuse the original synthetic receipt and account token across the switch.
3. Run [publish_snapshot](../backend/utils/import_jobs.py) for `platsbanken` on a daemon thread in the stated worker. After flushing 250 rows, submit the first checkout once on the old process. Observe the conditional reservation statement via SQLAlchemy. Check fresh agreement, health, prices, homepage, profile, placements and the Swedish listing count during the write. Send TERM only to the retiring test master at the stated offset. For sequential runs start the second process after the first exits.
4. Check the replacement's order status, attempt number, stored session ID, public jobs and payment count. Explicitly open or resume twice and require one session creation across both workers. After a disconnect first inspect the saved state. Do not send a checkout automatically. For the large runs, compare source publication metadata, the active and total origin counts, the changed title of job 0 and the applicant API. An uncommitted edition must leave the previous complete view.
5. In the short fixture pause once for 29.799 seconds after row 250 of 501. In the large fixture generate 43,074 rows with distinct titles and 1,024-character synthetic descriptions. Run both at local speed and with each 250-row batch paced to the corresponding proportion of 29.799 seconds from row 250. Pacing is a controlled scenario based on the earlier production update interval. It does not establish actual lock time.

| SQLite fixture | TERM after row 250 | First checkout | Successor evidence before explicit follow-up |
| --- | --- | --- | --- |
| 501, single pause | After completion | 200, 29.889 s | 501 rows and one pending session |
| 501, single pause | 10 s | 200, 29.943 s | 501 rows and one pending session |
| 501, single pause | 1 s | Disconnected at 26.087 s | Prior job, draft at attempt 1, zero creates |
| 43,074, local speed | After completion | 200, 7.897 s | 43,074 rows and one pending session |
| 43,074, local speed | 1 s | 200, 7.178 s | 43,074 rows and one pending session |
| 43,074, paced | 10 s | 200, 29.891 s | 43,074 rows and one pending session |
| 43,074, paced | 1 s | Disconnected at 26.043 s | Prior job, draft at attempt 1, zero creates |

The early disconnects occurred when the retiring masters stopped 25.144 and 25.111 seconds after TERM. Gunicorn allows 25 seconds for shutdown. The initial [SQLite reservation](../backend/utils/placement_billing.py) can wait for 35 seconds. A shutdown can therefore interrupt the request while it waits. Explicit retries took 15 and 39 ms and opened one simulated session each. Subsequent resumes reused it. All SQLite runs ended with zero payments and no published employer vacancy.

**Correction to the experiment.** The first two unpaced 43,074-row checks expected one job because the old thread had emitted no completion marker. The API returned 43,074. A corrected run checked the actual committed database and API independently. Both reported 43,074 despite the absent marker. This also occurred in the paced ten-second case. A missing application log cannot by itself distinguish a rollback from a completed edition. The precise reason for the absent line is unverified.

## Placement continuity and refunds on isolated PostgreSQL · IJB-SRE-0058–0059

With PostgreSQL 16.2 and overlapping local web processes, the old worker opened a simulated checkout in 49 ms during the 501-row hold. Its own importer stopped before committing. Both processes saw the earlier complete edition, and the surviving process resumed the saved session twice with no duplicate. For the full-size run, start the importer on the **surviving** worker. Initiate checkout on the retiring worker, send TERM to its master one second after the first batch, and resume the session twice on the surviving worker. Use the local [signed test helper](../backend/tests/test_marketplace.py) with a fixture secret and send the identical completion twice while the Swedish publication is in progress. Check the active US listing and the previously committed one-row Swedish edition separately.

| Full-size run | Checkout on retiring worker | Two completion responses | Time from batch one to publication marker |
| --- | --- | --- | --- |
| First complete lifecycle | 200 in 52 ms | 200 in 141 and 4 ms | 47.243 s |
| Full repeat with restores | 200 in 65 ms | 200 in 65 and 28 ms | 51.979 s |

Each run produced one simulated session creation, one payment row and one US job despite duplicate completion. The API subsequently returned 43,074 Swedish vacancies. A locally signed refund and a late completion kept the payment reversed, the US public count at zero and job detail at HTTP 404. PostgreSQL and SQLite timings used different writer arrangements and local load. They cannot predict the speed or cost of a hosted migration.

In the second run create separate custom-format logical backups immediately before the refund and after the late completion. Restore each with `pg_restore --exit-on-error --no-owner --no-acl` into its own empty disposable database and start another loopback worker with the same synthetic keys. Verify all 43,074 imported rows, the original employer's session, one payment and one linked job.

| Restored state | Before reconciliation | After verification |
| --- | --- | --- |
| Before refund | Placement active, one visible US job | Apply the missing simulated refund, then replay completion. Reversed, zero visible, detail 404. |
| After refund | Reversed, zero visible | Same status, one reversed payment, detail 404. |

The first notification fixture passed a Flask-only `content_type` argument to the HTTP client and failed locally before transmission. Moving it to the Content-Type header preserved the signed bytes. The first extended restore used the same local path for a dump file and a worker directory and stopped before the restored app check. Separate directories fixed the problem. The final full rerun verified both restores.

### Release implications

- Check open release claims, the deployed revision, active imports and recent billing traffic before merging. When a large catalog write is active, defer the replacement until the edition commits. If the completion line is missing, compare committed counts, revision and representative public details before acting. The start of a build and the eventual worker shutdown are separate events.
- Check accepted prices, portal readiness, health, an unauthenticated webhook OPTIONS and guest access after replacement. Recheck across multiple rounds. A single 200 or the platform live marker can precede failures. Only repeat safe reads. If checkout is interrupted, inspect the saved status and retain the employer’s explicit action.
- Before restoring service on an older data copy, reconcile withdrawals, customer payments, reversals and placement visibility with authorized records. Never initiate a purchase to fill a gap. The rehearsal used fixture events on isolated data.
- The [attached disk limits overlap](https://render.com/docs/deploys#zero-downtime-deploys). Retain the existing storage until separately licensed editions, visa state, publisher locks, due times and cooldowns have cross-host evidence, production sizing and a recovery plan. [Earlier gaps](site-reliability-2026-12-11.md#local-rehearsal--ijb-sre-0014) remain open. John retains infrastructure and production data decisions.

[43,074-row experiment and correction](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7641807032) · [Billing restore handoff](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7641807359)
