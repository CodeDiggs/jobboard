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

## Live baseline and release queue · IJB-SRE-0061–0062

On [resuming the stream](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7648535356), the permanent branch and register agreed through 0060 at `e4e4647d`. Fast-forwarding to [3f0a8dec](https://github.com/CodeDiggs/jobboard/commit/3f0a8dec03e81962d357d763399465dbd2f9fec3) retained that prefix. Render still served #260. All six billing checks passed at 08:42:48–55, including prices, live mode and portal readiness (plans `aee4cac5-d98d-4b42`).

- From 02:00:10 to 08:41 there were no HTTP 500, 502, 503 or 504 records and one agreement POST. The 41,849-row Swedish write at 03:36:50.456–03:37:20.344 coincided with a database lock for the incremental worker at 03:37:03.823. No edge request occurred in that write interval. Across the five-minute samples CPU peaked at 0.06344 of 0.5 and memory at 331,636,740 of 536,870,900 bytes. These samples cannot resolve a 30-second peak.
- On Visa #262, [job 150553472915](https://github.com/CodeDiggs/jobboard/actions/runs/48949622066/job/150553472915) passed the Translation unit tests. Playwright installation stopped at a Microsoft Ubuntu package source with HTTP 403. Reliability requested a single job rerun. [Job 150566885128](https://github.com/CodeDiggs/jobboard/actions/runs/48949622066/job/150566885128) passed including the browser checks at unchanged head `29b36eb2`. [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/48949622082) also passed.

## In-flight checkout and a retiring SQLite writer · IJB-SRE-0063–0065

The [earlier disconnects](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7641807032) led to [#264](https://github.com/CodeDiggs/jobboard/pull/264). A first reservation can wait 35 seconds for SQLite, longer than the 25-second worker shutdown. The new [worker hook](../backend/render_gunicorn.py) supplies the listing stream's running check to hosted SQLite refreshes. [Publication](../backend/utils/import_jobs.py) checks it before claiming and at insertion and withdrawal boundaries. Raising out of the transaction rolls back the claim and flushed rows together. The [scheduler](../backend/utils/hosted_refresh.py) then returns without starting the next source or imposing a failure cooldown. No changes to Stripe calls, write retries, normal cadence, permissions, timeouts or database schema.

**Controlled comparison.** Use the preceding isolated Gunicorn setup with the production worker hook and the real bulk loop. Run only that loop, restrict its catalog to Platsbanken and substitute 41,849 synthetic Swedish rows with 1 KiB descriptions. Keep one previously published listing and stage the new rows before writing. Pace each 250-row flush to the corresponding fraction of 29.888 seconds after the first flush. Use one private USD 29 draft and one explicit checkout after the first flush. Observe the reservation statement before sending TERM. Read the previous catalog and detail as a fresh accepted guest while the write is held. Times below measure the original HTTP request, including time before TERM.

| Revision | TERM offset | First checkout | Master exit after TERM | State before replacement |
| --- | --- | --- | --- | --- |
| `3f0a8dec` | 1 s | Disconnected at 26.055 s | 25.140 s | Previous edition, draft, no provider call |
| `bf5e6708` | 1 s | Open at 1.148 s | 1.570 s | Previous edition, pending, one session |
| `bf5e6708` | 10 s | Open at 10.269 s | 0.666 s | Previous edition, pending, one session |
| `bf5e6708` | After response | Open at 29.939 s | Outside timing comparison | Full edition, pending, one session |

For each interrupted publication, independent reads confirmed the old title, one active row, revision 1 and refresh stamp 1. Restart with the same disposable store and synthetic keys. Verify the profile and saved placement, then explicitly open checkout twice. The control needed one new session after the disconnect. Both interrupted candidates retrieved the existing session twice. Each run produced one simulated customer and one session across all workers, zero payments and no public placement. The replacement importer published 41,849 active rows at revision 2 after each rollback. The uninterrupted control already had the full edition. Waiting through an ordinary long write can still be slow.

The new [Marketplace regression](../backend/tests/test_marketplace.py) failed on the starting code with six batches across two sources. The candidate rolled back after one flushed batch. The [withdrawal regression](../backend/tests/test_render_hosting.py) interrupted 250 deactivations out of 251, checked all 252 original rows and a subsequent complete publication, and verified that an already retiring worker did not claim new work. The local backend run executed 362 tests with one skip and no failures. [Incident evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7648668543) · [Billing evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7648672526) · [Coordination](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7648672699)

## Production recovery of #264 · IJB-SRE-0066–0068

[Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/48954545820), [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/48954545760) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/48954545829) passed on `bf5e6708`. The 5,490-row DfE and 397-row Queensland publications finished before the [window claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7648700036). Six preflight requests passed through 08:54:31. No billing write appeared in the preflight review. The merge tree matched the tested head. The SRE branch fast-forwarded to [81e03580](https://github.com/CodeDiggs/jobboard/commit/81e035800d2254dd4c35f4eb767e9dcdb100a397).

| UTC | Observation |
| --- | --- |
| 08:54:57–08:55:38.033 | GitHub merge and one automatic [deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcegnoh5efls738qe55g). The last observed publication before TERM completed 483 Moldova jobs. |
| 08:55:43.581–08:55:44.784 | One listing subscription. ASGI shutdown completed at :43.931 and the master stopped 1.203 s after TERM. |
| 08:56:27.224–08:56:37.780 | Replacement command 42.440 s after the master stopped, listener at :32.295 and Render live at :37.780. |
| 08:55:46.677–08:56:41.051 | 38 HTTP 502s in 138 unique edge records from 08:54:15 through 08:57:06, independently matched by a status filter. The 54.374 s span bounds observations. Three failures followed the live marker. |
| 08:56:39.466–08:56:46.979 | Health failed milliseconds before prices and webhook OPTIONS returned 200. Regions still failed at :41.051. All three probes returned 200 together at :46.954–.979 and in two subsequent rounds through 08:57:01. Regions returned 200 at 08:56:54.390. |
| 08:56:47–08:57:23 | All six billing checks passed. A new guest received the expected 303 and 428 gates, accepted once, reached the homepage, prices, banners and Cabo Verde detail 170101 with matching card title and official EEAS URL. Hong Kong Atom parsed. Stream and API revision matched at `98dd6e96a9c9833d86fc79b5`. The Render host root returned 303 to the agreement page. |

Exactly 22 failures matched monitor request IDs, eight health, seven prices and seven cookie-free webhook OPTIONS. The remaining 16 reads covered health (4), listing version (4), banners (3), streams (2), home (2) and regions (1). Request counts do not identify people or continuous downtime. There were three successful synthetic agreement POSTs and no other writes in the edge review. The served JavaScript matched the same local SHA-256 as #260. Plans receipt `31a4a3cd-f9de-4c33` confirmed live checkout and portal readiness, preview off, USD 29, 59 and 99 for 30 days and USD 49 for seven days. Webhook OPTIONS `c731714a-aea6-4c89` confirmed POST was advertised. No provider delivery, customer payment or checkout during a production import was observed here.

From 08:57:06 to 09:00:40 the additional request filters found no HTTP 500, 502, 503 or 504, POST, PUT, PATCH or DELETE. Through 09:00 the replacement peaked at 246,767,620 bytes (46.0%) in one-minute memory samples beginning 08:57 and 0.06090 CPU (12.2% of 0.5) in CPU samples beginning 08:58. Startup peaks remain unknown. [Incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7648741160) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7648741313) · [Release cleared](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7648741450)

[Feature scheduling](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7648789469) followed local clean merge trials against `81e03580`. Translation #215 and Visa #262 were behind by 108 and four main commits. The initial GitHub conflict indicators cleared. Publisher #265 was based on the release. In a separate archive of `bf201483` both new shutdown tests and all three Guinea tests passed. [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/48955198313) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/48955198346) also passed. Translation retains first opportunity when synchronized and tested. Visa follows when ready. Publisher can use the open window in the absence of either earlier claim. Growth #251 stays deferred.

## Publisher scheduling on separate workers · IJB-SRE-0069–0071

[Experiment and restore results](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7648801143) · [Runnable rehearsal](site-reliability/rehearse_refresh_schedule.py) · [Visa state model](visa-research/rehearse_postgres_state.py)

The 42.440 s between processes makes worker overlap worth testing. The attached disk still holds more than the main catalog. Before any storage change, test refresh exclusion and persistence of publisher limits. This rehearsal uses two local processes with separate working directories on one machine and a new loopback database. Directory separation models independent files. It does not reproduce network partitions, clock differences across hosts or infrastructure failover.

Run as an unprivileged user in a disposable environment with the repository requirements, psycopg 3.3.10 and the PostgreSQL 16 server and client tools on PATH. The two initial restore runs used PostgreSQL 16.2. No production connection or publisher credential is needed.

```sh
python docs/site-reliability/rehearse_refresh_schedule.py
```

1. **Existing scheduler.** Limit the real bulk loop to Platsbanken and replace collection with a synthetic 429 carrying 7,200 seconds. While one collector is held, a competing attempt in the same directory makes zero fetches. In a different directory it makes one. After release, the first directory honors the limit and a third fresh directory fetches once. These warnings are expected. A common catalog leaves the file lock and cooldown local.
2. **Shared model.** In a separate table use the database clock, independent bulk and frequent advisory locks, the owning database session and a generation number. A second bulk attempt fails while a frequent lock succeeds. A shorter delay cannot reduce the existing two-hour limit. Terminate the disposable writer with a four-hour extension uncommitted. The replacement obtains the released lock, retains two hours and skips even when its usual poll is due. After simulated expiry it claims once. An older generation cannot change the deadline. The next-poll time survives a clean disconnect.
3. **Restore.** Use `pg_dump -Fc` for the fixture schedule before the first claim and again during the open extension transaction. Restore each into a separate empty test database with `pg_restore --exit-on-error`. The older image permits a poll before the later deadline. The second retains exactly the committed two-hour limit and excludes the unfinished extension. Both comparisons passed twice.

Before any recovery from an older copy, reconcile newer publisher delays and due times alongside payment reversals and document withdrawals. A delay lost before the application records it is outside this test. The shared model has no production integration. The remaining work includes other pollers, the licensed Belgian edition, Visa history, application caches, sizing and full cutover and rollback trials. No production storage, infrastructure, credentials or expense changed in this rehearsal.

## Publisher release #265 · IJB-SRE-0072

[Publisher claimed the window](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7648828671) at 09:04:19 and merged [#265](https://github.com/CodeDiggs/jobboard/pull/265) at 09:04:51. Reliability confirmed the merge tree matched `bf201483`, monitored the [automatic replacement](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcegsd8jo6nc73c1hbeg) and fast-forwarded the permanent SRE branch to `5c7c5efd`. The offline scheduling and backup rehearsal passed again on this combined revision.

| UTC | Observation |
| --- | --- |
| 09:05:40.040–09:05:41.895 | TERM with one active subscription. ASGI stopped at :41.042 and master at :41.895. No observed interruption of a bulk publication. |
| 09:06:08.956–09:06:17.188 | Replacement command 27.062 s after master exit. Listener at :15.223, Render live at :17.188. |
| 09:05:41.123–09:06:23.898 | 51 observed 502s over 42.776 s in 142 unique edge records from 09:04:15 to 09:06:46. An initial tally of 50 missed a late jobs record. A repeat and a separate filter for 500, 502, 503 and 504 agreed on 51. Four failures followed the live marker. |
| 09:06:23.913–09:06:39.623 | Three clean rounds of health, prices and webhook OPTIONS. The jobs route returned 200 at :26.321. The first Guinea update published one listing at :31.019. Fresh guest checks passed through banners, Cabo Verde detail 170101, the EEAS application URL, Hong Kong feed and listing stream. Revision `7aa27fc5d884ec8c935a6d6f` matched the API. The service-host root returned 303 at :51.858. |

Five failures each on health, plans and webhook OPTIONS matched this monitor by request ID. Other traffic includes automated checks. The 09:06:17.712 Visa monitor warning concerned an upstream Vietnam source and is separate from inbound request counts. All four POSTs were successful agreements. No checkout or webhook POST appeared. The six billing checks at 09:06:25–32 verified the same live flags and offers as #264, including plans `64b8779d-76e8-426a` and OPTIONS `a489fad8-750c-4d7b`. Publisher owns the Guinea application result. [Timeline](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7648871839) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7648872015) · [Coordinator handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7648872160)

## Provider write recovery and billing release #270 · IJB-SRE-0073–0080

[Resumption](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652258861) · [Request evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652293544) · [Assignment](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652314007) · [Results](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652457908) · [PR #270](https://github.com/CodeDiggs/jobboard/pull/270)

The previous 72 records were intact. The release branch advanced from `0f0cd050` through the Publisher and coordinator records. From 09:09:20 to 13:14:40 UTC there was one agreement POST and no inbound 500, 502, 503 or 504. Platsbanken published 41,865 rows in 27.677 s at 09:36:46.266–09:37:13.944, with an incremental lock recorded at :56.728. No inbound request overlapped this transaction. Six public billing checks passed at 13:16. The 16 NAV 401 deferrals went to [Publisher](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652318797), which already had an acquisition support thread. South Africa DFAT returned 520 twice. EU Careers, USAJobs, Tonga and Brunei recovered. The Vietnam source alert went to Visa.

[Visa #262 clearance](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652318237) at 13:21 was conditional. During 35 clean rounds through 13:27:10 the service continued to run `5c7c5efd`. No runtime claim followed before the [billing notice](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652468975). Translation #215 had no new readiness announcement. Growth #251 remained deferred.

### Count sends independently of sessions

The browser and SDK can behave differently. On `a3930020` the first transport tests failed. Intercept Requests’ HTTP adapter below Stripe 17.1.0 using a test account, a synthetic placement and mocked HTTP responses. Keep the request key and body in memory only. Count the target operation separately from any preceding customer creation. The first and second columns below count attempts for a single employer action.

| Injected failure | Previous | #270 |
| --- | ---: | ---: |
| Customer 503 | 2 | 1 |
| Checkout 503 | 2 | 1 |
| Checkout read timeout | 2 | 1 |
| Checkout parameter conflict | 2 different bodies | 1 |
| Checkout 307 | 2 including the redirected request | 1 |
| Portal 503 | 2 | 1 |

The committed [transport tests](https://github.com/CodeDiggs/jobboard/blob/a43c92aba8739542b07e92454ca6df860ffd0380/backend/tests/test_marketplace.py) also cover 308. Run from `backend` with `python -m unittest discover -s tests -p test_marketplace.py -k stripe_transport`. They make no provider connection.

1. Disable automatic provider write retries and redirects. Saved checkout and paid-document retrieval retain one transient GET retry. Each new employer action preserves the customer or placement key as applicable.
2. Merely removing the second checkout POST failed the old-session recovery test. A parameter conflict now returns 409. A five-minute signed hint is limited to the exact endpoint, owner, placement, purchase attempt and Stripe mode. It has Secure, HttpOnly and SameSite Strict restrictions. A subsequent authenticated employer action may use the original card-only parameters under the original key. The hint is cleared on use. Invalid, stale and expired hints do not select that path.
3. Simulate a provider saving the session and losing the reply. The board stays pending without the session ID. First click produced one send and one stored session. Second click produced a cumulative two sends, one session and no payment. Third click issued only GET. In separate fixtures, duplicate signed completion produced one payment and one job. Repeated expiry left a private draft at attempt two.
4. The first full suite failed the Belize cache fixture. [Unchanged source reproduced it](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652406211) at monotonic 780 s and passed at 901 s because timestamp zero was still fresh before 900 s of uptime. [Publisher corrected the fixture](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652469520). The billing candidate ran 370 tests with one model skip. Merging Marketplace’s offline restore work [#269](https://github.com/CodeDiggs/jobboard/pull/269) added another passing test. [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/48980232838), [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/48980232815) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/48980232824) passed on `a43c92ab`.

### Replacement and recovery in UTC

[Release claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652510735) · [Render](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcekr30jo6nc73c5l1m0) · [Incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7652565786) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652565956) · [Handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652571091)

The merge at 13:35:06 produced `503220c1` with the exact tested tree. One automatic deployment followed. Between 13:15 and 13:36 the largest minute samples were 0.142 of 0.5 CPU and 333,881,340 of 536,870,900 bytes. The CPU sample at 13:36 was 0.00774. Samples do not exclude shorter spikes.

| UTC | Observation |
| --- | --- |
| 13:36:00.475–13:36:02.010 | TERM, two stream subscriptions, ASGI shutdown at :01.176, master exit. |
| 13:36:23.297–13:36:30.856 | Command started 21.287 s after master exit. Listener at :28.321. Render live at :30.856. |
| 13:36:01.354–13:36:31.073 | 29 HTTP 502s spanning 29.719 s in 150 unique edge records over 13:34:45–13:37:50. Six logged after the live marker. A repeated bounded read and error-only query agreed. Twelve monitor IDs matched, four each for health, plans and webhook OPTIONS. The only writes were two successful agreements. |
| 13:36:33.281–13:37:04.535 | Banners recovered. Three consecutive rounds of health, plans and webhook OPTIONS succeeded. The second and third rounds included slow plans and OPTIONS responses, up to 5.907 s. |
| 13:37:05–13:38:12 | A new client timed out on its first OPTIONS before a write. No matching edge response established its status. A subsequent six-step check passed. Plans `9be52ee8-599b-4d8b` and `2ecf2455-fc78-46a3` agreed. Guest gates, bundle, banners, Guinea 177238, Cabo Verde 170101, Belgian detail 2184030, Visa and Atom passed. Stream and API returned `2277ed61aee20488a1120c9e`. Three further read-only rounds passed. |

The public checks verified checkout and portal flags, live mode, preview off and the published USD amounts and durations. Neither the 502 count nor the isolated provider fixtures measure actual lost customers, charges or settlement. [Marketplace’s merchant observation](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652292025) was made independently through 13:15 UTC.

## Directory latency and separate collection rehearsal · IJB-SRE-0081–0082

[Isolated evidence](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7652631827) · [Belgian rehearsal](site-reliability/rehearse_forem.py)

Use the same unprivileged PostgreSQL 16 tools and Python requirements as the scheduling rehearsal. Run `python docs/site-reliability/rehearse_forem.py`. The script creates two app instances on one machine with one disposable loopback database and two independent Le Forem files. All jobs are synthetic.

1. An empty replacement reported healthy but returned 503 for the collection. Copying identical bytes with another modification time changed the public revision.
2. Keep the publisher edition constant and replace vacancy 1 with vacancy 2. Give the outdated file the corrected file’s modification time. Both apps now report the same public revision even though one still serves vacancy 1.
3. Verify a staged file against the current file hash supplied independently, restore its exact time and replace it atomically. A truncated candidate failed validation. A reader held across the swap kept its original view. Fresh requests saw vacancy 2, rejected the withdrawn and expired details and kept the distinct licensed download, credit and totals. A later attempt to restore the old file failed validation. This repeated after #271.
4. Require a trustworthy current manifest before any handoff. The trial does not distribute a manifest, simulate host failure or measure the production collection’s storage requirements.

For the latency trial, hold country and region requests at WSGI entry. The existing two ordinary request threads were occupied. With listing threads also held, the plans, OPTIONS and homepage group failed its two-second deadline. The candidate assigns only country and region GET/HEAD to a separate two-thread pool. A test helper rename briefly changed a dictionary lookup. The corrected suite ran 371 tests with one optional translation-model skip.

A second experiment used one private fixture per run, the real Flask-to-ASGI adapter and one signed completion. Hold both directory reads for 1.5 seconds. Start plans, completion, health and jobs together. On the current code only health and jobs finished during the hold. With isolated counts, all four did. Each run produced one payment record and one listing.

| Local milliseconds | Original 1 | Original 2 | Candidate 1 | Candidate 2 |
| --- | ---: | ---: | ---: | ---: |
| Plans | 1,532 | 1,536 | 44 | 14 |
| Signed completion | 1,564 | 1,546 | 68 | 34 |

These results establish a queueing mechanism. They do not identify the cause of the unmatched timeout. They say nothing about serving a request during the interval when there is no worker.

## Publisher release #271 · IJB-SRE-0083

[Clearance](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652587669) · [Publisher claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652637204) · [Render](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcekv7k9v7es73bkpjgg) · [Incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7652680198) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652680431) · [Handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652684160)

Publisher merged `6804cb15` at 13:43:56 UTC. Its tree matched `898a11c5`. TERM arrived at 13:44:44.890 with two stream subscriptions. ASGI stopped at :45.416, master at :46.220. The replacement command started 24.619 s later at 13:45:10.839. Listener at :15.609 and live marker at :16.997.

Between 13:43:40 and 13:46:05, 28 of 120 unique edge records returned 502. The interval ran from 13:44:45.600 to 13:45:20.373, spanning 34.773 s. Four followed the marker. Eight matched monitor IDs, including the failed first health request. A fresh read-only loop observed the root redirect and OPTIONS recover before health. Three clean rounds finished by 13:45:47.175. The only POSTs were four successful agreements. These 28 overlap the Publisher observations of the same event.

Three New Caledonia listings were published at 13:45:30.911. Six billing checks and an independent guest session passed by 13:46:00.725. The plan responses were `36734b5c-54bd-4190` and `0217c247-9713-46a6`. The list and stream revision was `4a82a91a3f37dd9ab6c850e1`. The Belgian collection count moved from 24,989 to 24,988 at the same 12:55:33.187 UTC edition, plus 77 ordinary jobs both times. The two samples alone do not explain the change. Directory and region reads reached 7.403 s and 6.886 s after startup.

## Protect pricing and notifications during directory counts · IJB-SRE-0084–0087

[Queue notice](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652728518) · [Release claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652758720) · [#273](https://github.com/CodeDiggs/jobboard/pull/273) · [Deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcel3568bjmc7386rt3g) · [Incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7652804608) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7652804813) · [Coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7652805006)

The repeated slow responses persisted after startup. At 13:51:38 UTC the previous runtime recorded two region requests taking 7.804 and 7.805 s. Plans and webhook OPTIONS took 3.595 and 3.587 s. Another pair at 13:52:30 took 2.240 and 2.239 s alongside 7.877 s region work.

Only country and region GET and HEAD requests now use a separate pair of threads within the existing web process. The [hosting test](https://github.com/CodeDiggs/jobboard/blob/cb7fda000f66de58cf9807d2fc66a96618c6187a/backend/tests/test_render_hosting.py) holds list, detail, country and region work, then checks plans, navigation and cookie-free webhook OPTIONS. With ordinary workers also held it checks dependent health in both available and unavailable states. On this combined source the two repeated 1.5 s local holds produced plans in 34 and 28 ms and synthetic signed completions in 53 and 44 ms. The corresponding original dispatcher took 1,569 and 1,611 ms for plans and 1,592 and 1,625 ms for completion. Each run recorded one fixture payment and one job.

The full backend suite had 373 passes including all 29 Marketplace tests. One optional test requires the Mozilla models. [Translation and hosting](https://github.com/CodeDiggs/jobboard/actions/runs/48981864500) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/48981864100) passed on `cb7fda00`. The merge at 13:52:18 produced `fa67115b` with the identical tree. Both disposable storage rehearsals passed there, including the expected failure cases for local locks, prior backups and stale Belgian files.

| UTC | Observation |
| --- | --- |
| 13:53:03.927–13:53:05.430 | TERM with two subscribers. ASGI shutdown at :04.611, master shutdown at :05.430. |
| 13:53:26.843–13:53:36.172 | New command after 21.413 s. Listener at :31.006. Render reported live at :36.172. |
| 13:53:04.676–13:53:39.906 | 32 HTTP 502s over 35.230 s. Thirteen matched SRE probes. Four were logged after the live marker. At :38.879 plans had already returned 200 while health and banners still failed. |
| 13:53:47.347–13:54:03.897 | The three rounds of plans and webhook OPTIONS took 5/22 ms, 3/3 ms and 3/3 ms. Health took 6, 4 and 4 ms. The first pair overlapped region and country work lasting 8.0–8.6 s based on logged end times and durations. |
| 13:54:04–13:54:42 | All six billing steps passed. Plans `a8e17dd5-df72-4633`, `a9b352f4-7048-43d6` and `f2b0e25d-090c-4fe5` agreed. The synthetic visits confirmed the gate, build, banners and details. The first extended probe failed locally by expecting Belgium’s combined count field on New Caledonia. A fresh visit using each route’s actual contract confirmed the directory and stream. |

The 250-market directory matched Belgium’s 25,066 combined jobs and the three New Caledonia IDs 177375, 177376 and 177377. The US regions route returned 52 entries. The Visa directory and Atom feed opened. API and stream both returned `066a11efb0b1fc0a83f1e8a3`. Three successful guest agreement POSTs and no payment write appeared over 13:52:00–13:54:49. No checkout, signed event or charge was submitted to production.

The first two minute memory samples on the new instance were 237,383,680 and 207,589,380 bytes of 536,870,900. CPU at 13:55 was 0.116 of 0.5. Monitor resource use through a full import. The latency samples involve different workloads and do not prove a general speedup. The country and region reads still need profiling. The separate worker replacement interval still interrupts service.

## Timestamp correction for #271 · IJB-SRE-0088

[Correction in the incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7652819138) supersedes only the #271 denominator in 0083. The raw response included health and banner successes at 13:43:39.893 and missed a successful job detail at 13:46:04.543. Retrieve a wider interval, deduplicate by record ID, then apply the stated start inclusive and end exclusive to each request timestamp. Seven seconds of padding on both sides and a separate union of three overlapping queries returned the same 119 IDs for #271. A later search starting at 13:53:40 also included two earlier failures already counted in #273.

| Release | UTC interval | Requests | 502s | Matched SRE failures | Observed span |
| --- | --- | ---: | ---: | ---: | ---: |
| #270 | 13:34:45–13:37:50 | 150 | 29 | 12 | 29.719 s |
| #271 | 13:43:40–13:46:05 | 119 | 28 | 8 | 34.773 s |
| #273 | 13:52:00–13:54:25 | 145 | 32 | 13 | 35.230 s |

The intervals measure the first to last observed failure, with automated probes included. Other workers may report these same events. Do not add the overlapping observations together.

## Billing and imports at handoff · IJB-SRE-0089

[Pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7659952450) on the existing stream. Main and the reliability branch reached `3aaccefe` through a fast-forward after the record-only #274. Render still served #273. From 13:58:10 to 21:09:30 UTC the checked request logs contained no POST, PUT, PATCH, DELETE or 500/502/503/504. Three plans reads took at most 31 ms. Three region reads took up to 7,426 ms and four country reads up to 4,563 ms. These small samples motivated direct comparisons.

At 15:37:06.572 the Swedish full publication began. The incremental updater reported a locked database at :22.049. The full edition published 41,951 listings at :35.650, a 29.078 s write. No edge request overlapped that write, so it could not establish first-checkout behavior. NAV logged 28 deferred refreshes with HTTP 401 between 14:09 and 20:55. The credential issue remains with Publisher and the owner. No credential was read or changed. Sampled five-minute highs were 0.072 of 0.5 CPU and 331,927,550 of 536,870,900 bytes. The live six-step readiness probe at 21:11 returned plans request `707eb659-87a9-48ad`.

## Visa and Translation replacements · IJB-SRE-0090 and IJB-SRE-0093

[Visa #262](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660192103) · [Visa billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660196772) · [Translation clearance](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660196501) · [Translation #215](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660261142) · [Translation billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660261362) · [Return to the coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660261546)

Visa and Translation each merged their own code once. Reliability observed both. The Visa merge tree matched the tested head. The Translation merge differed from its tested head only by the coordinator log in #276. For each incident, fetch with eight seconds of padding on each side and deduplicate by log ID. Then keep only timestamps at or after the start and before the end. Distinct request IDs also matched the row counts. These totals include automated checks, including probes by other workers. Count each deployment once across streams.

| UTC measurement | Visa #262 | Translation #215 |
| --- | ---: | ---: |
| Serving merge | [78a917ad](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcerifh5efls73e1qp1g) | [48f58127](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcernaqfngtc73en42j0) |
| Interval | 21:14:30–21:16:50 | 21:24:55–21:27:03 |
| HTTP 502s / requests | 33 / 266 | 87 / 314 |
| Observed failures | 21:15:22.55–21:16:17.508 | 21:25:47.120–21:26:39.935 |
| TERM | 21:15:22.315 | 21:25:45.059 |
| Master exit | 21:15:24.039 | 21:25:46.368 |
| Next command | 21:16:05.707 | 21:26:25.340 |
| Exit to command | 41.668 s | 38.972 s |
| Listener | 21:16:10.530 | 21:26:29.629 |
| Render live | 21:16:11.932 | 21:26:34.129 |
| HTTP 502s after live | 9 | 8 |
| Separate HTTP 499s | 2 | 19 |

All Visa failures were GETs. At 21:22 the JS bytes matched the built index bundle, the signed-out gate returned 303/428, and two further rounds passed for plans, banners, health and webhook OPTIONS. The first event-stream check stopped at the connection greeting and failed its assertion. A new client read through the first data frame and matched the ID and data to revision `2a4714e5e289b3c340035a14`.

On Translation, 39 matched probes included 17 of the failures, five plans GETs, six health GETs and six webhook OPTIONS. At 21:26:34.6 plans succeeded while health and OPTIONS returned 502. Three complete rounds passed at :43, :52 and 21:27:01. At Render, plans took 16/8/3 ms and OPTIONS 14/5/10 ms. A later plan check took 4.743 seconds end to end and only 7 ms at Render. A concurrent region request took 20.634 seconds and a country read took 16.146 seconds. The separate pool continued to serve billing. The 499s included eight country and three region requests. Their individual cancellation causes are unknown.

Both recoveries included live-mode readiness and portal flags with preview off, the four expected prices and durations, 250 markets, NC/GN/CV/BE listing pages and details, the separate Belgian collection, 14 of 250 visa guides including Norway, Atom and the listing stream. Belgium had 77 indexed plus 25,004 licensed listings. The Translation stream matched `9ad63f74885f3a5e725520d9`. The receipt POST in each independent synthetic visit was performed once. These checks did not send payments or real webhook events. The Translation team's [external source check](https://github.com/CodeDiggs/jobboard/issues/203#issuecomment-7660264019) and GitHub's failed live workflows remain distinct from guest and billing recovery.

## Regional lookup experiment · IJB-SRE-0091 and IJB-SRE-0094

[Candidate #277](https://github.com/CodeDiggs/jobboard/pull/277) · [queue](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660261546) · [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49028319995) · [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49028319922)

The first fixture concatenated numbers before taking the remainder. It collapsed distinct region labels. Discard that run. The corrected fixture uses parentheses around each remainder, and the measured SQL uses bound parameters after literal compilation left a placeholder. The test database contained 120,000 synthetic roles with 2,400-character descriptions, 30,000 secondary locations, 80,000 deadlines, inactive rows, aliases and benefit flags. Both SQLite 3.46.1 and 3.53.1 already pushed country constraints down to indexes on the old query in this environment. Splitting the union saved little. Forcing materialization increased the six-job NC query from under 1 ms to over 100 ms. A separate exclusion list for the country directory would have duplicated policy and its limited timing gain did not justify the risk. No change to country counts or caching.

The selected query asks whether an eligible job exists for each distinct indexed pair of country spelling and region. One statement covers primary and extra workplaces. It reuses the listing visibility query for current grants, source editions, active status, deadlines and freshness. Static regions and separate collections are unchanged. An eligible location elsewhere with the same name cannot qualify a hidden pair.

| Synthetic region route | Before median, ms | Candidate median, ms | Same response digest |
| --- | ---: | ---: | --- |
| US | 55.7 | 11.0 | yes |
| Sweden | 198.0 | 20.8 | yes |
| New Caledonia | 8.5 | 9.6 | yes |

Three local requests per route. The small-market difference was 1.1 ms in the slower direction. Two directory and two listing responses also retained their digests. Both SQLite versions returned identical sets on the SQL probe. These timings depend on data distribution, machine and concurrent load.

[Initial tested tree](https://github.com/CodeDiggs/jobboard/commit/b253c3274c244030f2585e1a99fb122d2ebf6150) on top of #215 ran 376 backend tests. All 29 Marketplace tests passed, with 375 passes overall and one optional Mozilla model test skipped. The independent ranking control used Marketplace fixtures, a single legacy US job and sequential simulated Featured, Spotlight and Standard completions. A newer ordinary row with a second location followed. The page returned Spotlight 3, Featured 2, ordinary 5, Standard 4, ordinary 1 exactly once. After all three refunds and late completions only 5 and 1 remained. Their regions persisted, while the three paid-only regions vanished. No live paid record was needed.

## Import, first checkout and a lost provider response · IJB-SRE-0092 and IJB-SRE-0095

[Billing report](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660233599) · [Reproduction](site-reliability/rehearse_checkout_overlap.py)

Use the project backend requirements and psycopg 3.3.10, with PostgreSQL 16.2 binaries on PATH for the second store. Run from the repository root as an unprivileged user with assertions enabled. The script creates temporary stores, a synthetic employer, a private Standard draft and a fake provider. It uses the hosted app configuration and replaces the HTTP adapter with a local responder. No production snapshot, payment credential or live card is needed.

```sh
python docs/site-reliability/rehearse_checkout_overlap.py --size 501
python docs/site-reliability/rehearse_checkout_overlap.py
python docs/site-reliability/rehearse_checkout_overlap.py --store sqlite --hold-through-timeout
```

After the first 250-row flush, start a reservation and verify that a reader still sees one older vacancy, the previous region and the old count. Hold the PostgreSQL writer until the checkout response arrives. On SQLite, confirm the reservation is waiting and release the writer. Lose the simulated response after one provider session request. Verify one customer send, one session send, attempt 1 pending, zero payment records and no automatic resend. Create a replacement app over the same store and verify the entire new snapshot with the additional location. Deliberately resume with the same session key and payload. A signed completion plus duplicate must create one payment and job. Refund and redeliver completion. Both app instances must return 404 for the withdrawn listing.

| 41,951 rows | SQLite write, s | SQLite first response, s | PostgreSQL write, s | PostgreSQL first response, s |
| --- | ---: | ---: | ---: | ---: |
| First run | 9.381 | 9.274 | 36.659 | 0.042 |
| Repeat on #277 | 8.706 | 8.570 | 33.981 | 0.022 |

The 503 is intentional in these runs. It measures time to a lost response, not time to complete payment. Both 501-row controls also passed. The writer durations include the controlled hold. These are two Flask application instances with new connection pools in a single process. Previous process retirement trials are recorded separately.

With the additional hold on SQLite, the unmodified reservation timed out after 35.056 s. The app returned 503 with a ten-second retry advisory, kept the draft at attempt 1, restored the normal ten-second database wait and sent zero provider requests. Publication took 43.839 s including that hold. A deliberate action after publication then exercised the lost-response scenario and the same recovery checks passed. No service or storage migration was performed.

## Brunei release · IJB-SRE-0096

[Priority](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660308452) · [Readiness](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660337963) · [Recovery](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660390527) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660390702) · [Coordinator handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660393944)

Publisher released the time-sensitive vacancy before the regional optimization. The [official notice](https://bruneidarussalam.highcommission.gov.au/bnei/employment.html) advertised the officer vacancy with a December 13 deadline. The external portal requested human verification. Publisher supplied the closing hour. No application was submitted. The deploy published one listing at 21:35:29.200. The public listing and detail for 134846 twice returned the deadline of December 13, 15:30 UTC.

[Render 8ac56194](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcerrkp42hec73flccag) received TERM at 21:34:57.837, master exit at :58.739 and the next command 23.190 s later at 21:35:21.929. Listener at :25.829 and live at :30.146. Between 21:34:00 and 21:36:00 there were 45 gateway errors out of 161 unique requests, nine matching our probes and four after the marker. First at 21:34:58.299, last at 21:35:35.575. The final revision GET failure followed a successful plan response by 125 ms. Three full rounds passed at :35, :47 and :59. The six-step readiness check passed with plans `c88e407d-936a-43fe`.

After adding Brunei to the local guest verifier I inadvertently used the last market's indexed total for the Belgian sum. The first assertion failed. I corrected it to keep the Belgian subtotal separately. The repeat matched 77 indexed plus 25,004 licensed jobs, both details, all three NC vacancies, GN, CV, BN, the exact JS, guest gate, visa directory, Atom and stream `fe463f6a0bc4c2aa18c1deb6`. The application needed no correction for this check.

## Combined region release and observed results · IJB-SRE-0097–0099

[Release claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660413419) · [Pull request #277](https://github.com/CodeDiggs/jobboard/pull/277) · [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49029142371) · [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49029142359) · [Recovery](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660464437) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660464633) · [Return](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660464814)

Combined `a29a24cc` included Brunei with only the [region route](../backend/routes/job_routes.py) and [its tests](../backend/tests/test_country_directory.py) changed. The full local run passed 376 of 377 tests with the optional Mozilla model test skipped. Both PR checks and the isolated paid-order control passed. After Publisher returned the window, a fresh live preflight passed with plans `a1038a67-e9f4-4d17`. The final check found 81 EU Careers listings published at 21:38:33.107. No open publication or payment write was observed. The guarded merge `3576a893` had the same tree `05101bb0e1f2ab38a1d117ea14afabcac9b4af45`. The permanent branch fast-forwarded to it.

[One automatic deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcertqe7bikc739p30l0) received TERM at 21:39:32.896, stopped the master at :34.098 and started the next command 27.146 seconds later at 21:40:01.244. The listener opened at :05.026. Render marked live at :06.184. The padded interval trimmed to 21:38:35–21:40:46 contained 200 unique requests and 42 HTTP 502s from 21:39:36.277 to 21:40:12.301. Nine matched our checks. Six occurred after the live marker. Four POSTs recorded anonymous agreements. No payment write appeared.

Three simultaneous rounds at 21:40:18, :30 and :42 returned HTTP 200. Render times were 3/2/3 ms for live plans, 4/5/5 ms for health and 2/4/4 ms for webhook OPTIONS. Six independent readiness steps passed with plan request `838e806c-67de-45b7`. Portal ready, preview disabled, USD 29/59/99 for 30 days and USD 49 for seven. One later plans check took 5.418 s end to end but only 3 ms at Render. The first memory sample was 240,918,530 bytes of 536,870,900. At 21:41:07.517 the Moldova publisher completed 481 rows. No additional observed 500/502/503/504 through 21:41:22.

### Matched comparison

Repeat SE, US, NC reads twice in that order, with one second between requests and directory, version and pricing checks between rounds. Record the Render request IDs. Compare the first 16 hexadecimal characters of SHA-256 over Python's default JSON serialization of each list. Check the first 20 ordered vacancy IDs for Sweden and the US and all three NC IDs. Three further rounds used US, NC, SE order, with a one-second interval, pricing and OPTIONS. All compared rounds on #279 and #277 returned revision `fe463f6a0bc4c2aa18c1deb6`. The numbers below are request durations at Render in milliseconds.

| Market | #215, earlier | #279, immediate baseline | #277, first pair | #277, follow-up | Regions | Region digest |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Sweden | 6,215 / 6,974 | 741 / 522 | 32 / 71 | 60 / 40 / 29 | 21 | `993f40c1a07e98da` |
| US | 7,390 / 3,654 | 538 / 626 | 1,463 / 20 | 21 / 20 / 43 | 52 | `13aa542fb6f2b2a2` |
| New Caledonia | 7,444 / 2,626 | 610 / 660 | 19 / 19 | 18 / 18 / 21 | 1 | `7dc01551ac3fe0b1` |

The paired six-request median fell from 618 to 26 ms. The slower first US read `934786df-eed9-4433` overlapped country requests lasting up to 3.201 s. Other cold country reads reached 3.284 s. The second US read took 20 ms. The follow-up nine ranged from 18 to 60 ms. Country directory reads for the matched visits took 9/9 and 11/14 ms. This small repeated sample cannot isolate hosting variance, concurrent requests, disk caching or the effect of a cold directory rebuild.

The 250-market directory, sampled result totals (SE 41,854, US 12,935, NC 3), region digests and first-page order for 43 jobs agreed. No paid job appeared in the sample. NC 177377, 177376 and 177375, Brunei 134846 with the stated deadline, Guinea, Cabo Verde and Belgium remained accessible. The fresh session verified the gate, JS bundle bytes, banners, 25,004 separately licensed Belgian jobs, 14 visa guides, Atom and matching stream. The final rehearsal script also passed the 501 and 41,951 controls on the combined source. The latter writes took 8.424 s on SQLite and 33.030 s on PostgreSQL, with the simulated loss at 8.271 and 0.027 s respectively.

The next operational work is to separate cold country counts from regional lookup costs and continue the storage handoff rehearsal. A [disk-backed deployment](https://render.com/docs/deploys#zero-downtime-deploys) still has a gap before the next process starts. None of the region results establishes continuous availability during that gap.

## Second startup with the regional query · IJB-SRE-0100

[Clearance](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660514003) · [Visa #280](https://github.com/CodeDiggs/jobboard/pull/280) · [Render d67ad30f](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dces1bd9el5s739nb2cg) · [Live workflow](https://github.com/CodeDiggs/jobboard/actions/runs/49030300419) · [Incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660566148) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660566354) · [Coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660566535)

Visa merged its tested code after the preflight. The eight intervening paths between the tested head and the merged tree were offline documentation and records. All 38 local country directory, mission and visa tests passed. The hosted guide contained both expected text markers and the exact merged release passed the live Visa workflow.

TERM at 21:47:12.919, master exit at :14.630, next command at :43.478, listener at :48.750 and live at :53.070. The 28.848 s before the new command remains part of the open incident. The padded interval trimmed to 21:46:15–21:48:28 included 27 HTTP 502s out of 244 distinct requests. Failures ran from 21:47:14.272 to 21:47:56.581. Twelve matched SRE checks, including four pricing probes and four webhook OPTIONS. After the live marker, root and revision GETs still failed. The last observed 502 followed the live marker by 3.511–6.118 s across the five deployments #262, #215, #279, #277 and #280. Timing depends on observed traffic.

Three fully green rounds followed. Plans took 7/19/4 ms, webhook OPTIONS 6/20/4 ms and health 9/23/6 ms at Render. All six readiness checks passed, including plans request `fb4d5643-1f98-4cbe`. The four agreement records and one visa language change were the only POSTs in the interval. No provider or payment action was initiated.

The worker published 158 Japanese jobs, 45 Edmonton jobs and three New Caledonia jobs, among other refreshes. The guest gate, bundle, banners, NC, GN, CV, BE, BN, Atom and stream `fb2bd75619a4db65ee390481` passed. US, SE and NC again returned the same region digests as #277. They took 47, 75 and 19 ms at Render on a new catalog revision. Retain repeated checks during later releases.

## Cold country reads and first checkout · IJB-SRE-0101–0104

[Continuation](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660670931) started at `30446c79` on main and the permanent branch. Render served #280, `d67ad30f`. The 21:55 check verified the four prices, durations, live checkout and portal, public preview off, employer view, health and webhook OPTIONS. A normal public test session writes a guest agreement. No Stripe, account or placement submission was part of the check.

### Country query

The earlier warm comparison undercounted the cost of accessing wide rows on disk. In the [controlled comparison](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660767185) the legacy demo exception required title and URL on a query that otherwise needed only location and ID from the job table. Resolving the exception separately still needed a second change. Without materializing the narrow result, the secondary join looked up wide rows again. That variant took 5,569 ms on a cold run despite reading only 143.06 MB. Materialization alone still read 511.42 MB. [The selected code](https://github.com/CodeDiggs/jobboard/commit/f107c716d6bba6799636a9e1138bf9e33c0a5823) limits both optimizations to country counts on SQLite 3.35 and later. The planner reported a covering scan of `ix_job_country_region` and a targeted Tokyo lookup. Regions retain #277's separate existence test.

Use the same synthetic file for both revisions. Create a disposable production-mode Flask test database, never point at live storage. Populate 120,000 jobs with 2,400-character descriptions, 41,951 SE, 12,055 US, 5,488 GB, six NC and the remainder DE. Use the corresponding open feeds, a current NC refresh, 37 regions, every 37th origin inactive, deadlines on IDs not divisible by three with every 13th of those IDs expired, another workplace for every fourth ID (US for multiples of seven and SE otherwise), and a sponsorship fact every tenth ID. Compare the sorted grouped counts from the SQLAlchemy query before licensed additions on `30446c79` and `f107c716`. Before each cold query request `POSIX_FADV_DONTNEED` on **that closed fixture's file only**, open SQLite read-only and measure the change in Linux `/proc/self/io` read_bytes around execution and fetch. Repeat on a new connection without discarding pages. File size 511,660,032 bytes. These are per-process physical read counters and cache advice, not a guaranteed cache state or a Render storage measurement.

| SQLite and selection | Cold ms, old → new | Warm ms, old → new | Cold MB, old → new |
| --- | ---: | ---: | ---: |
| 3.53.1 all | 1,160 → 690 | 303 → 275 | 511.42 → 18.71 |
| 3.46.1 all | 972 → 482 | 339 → 375 | 511.42 → 18.71 |
| 3.53.1 sponsored | 1,990 → 1,829 | 69 → 42 | 65.52 → 65.52 |
| 3.46.1 sponsored | 1,518 → 1,684 | 68 → 50 | 65.52 → 65.57 |

Both versions returned the same SHA-256 prefixes for sorted result rows, `6903cea2e288` unfiltered and `7f31bd684495` sponsored. The filter drives primary-key lookups. One filtered cold run slowed, as did one unfiltered warm run. Seven full response hashes matched, including both directory selections, three region lists and two paginated results. The synthetic fixture has no large Tokyo population. Production market distributions and licensed collection work can change the elapsed result.

The old request pool admitted two countries before the region picker. With one worker each, the region picker entered while both country requests were pending. A slow region can now queue another region. The total worker count stayed fixed. The 24 focused tests passed. Full backend discovery ran 378 with one optional Mozilla model skip. The older SQLite path was exercised by changing the reported version in a test, separate from the two actual engine runs above.

### Import and billing

[Production observation](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660767185) and [isolated check](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7660782588) use different clocks and sources. Platsbanken refreshed 21:59:47.018–22:00:13.868 with 41,974 rows. The incremental reader reported a SQLite lock at 22:00:09.755. No production checkout was observed during that overlap. The later full publication alone cannot establish stream catch-up. NAV reported 401 with backoff at 21:55:49 and 22:10:49. No credentials changed.

On the four-file candidate [the existing rehearsal](site-reliability/rehearse_checkout_overlap.py) published 41,951 synthetic jobs in 11.402 s on SQLite and 37.724 s on PostgreSQL. The deliberately lost first session response produced 503 in 11.365 s and 0.035 s respectively. Each saw one customer request and one session attempt before interruption. Only a fresh click resumed the same key and payload on the replacement app. One simulated payment and job survived duplicate delivery, then reversal removed visibility. SQLite write contention and the separate Render worker gap remain open.

## Replica readiness · IJB-SRE-0105

[Results](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660848011) · Run `python docs/site-reliability/rehearse_forem_handoff.py` with Python 3.11+, assertions, backend requirements, psycopg 3 and local PostgreSQL binaries on PATH as a non-root user. This run used a temporary loopback PostgreSQL 16.2 cluster. The builder alone supplied the expected file SHA-256, timestamp and generation. Two database connections modeled the writer and standby. The standby staged files without holding the row lock, then checked the same generation under a shared lock before atomic replacement.

1. With health 200 and a missing file, the Belgian collection returned 503. Readiness rejected it. Generation 1 exposed only vacancy 1.
2. Generation 3 withdrew vacancy 1 after the generation 2 file had been staged. Promotion rejected the superseded file, the late writer, a truncated file and a stale file with the correct timestamp. The old file survived the rejected copies.
3. During valid promotion an existing reader finished its original snapshot. Fresh detail, licensed export, credit, license and combined totals showed vacancy 2 alone. Both the withdrawal and expiration held.
4. Rolling the database pointer and file back together fooled the digest-only control. An independent minimum generation of three rejected the same rollback. The minimum was an input to the experiment. Designing a durable independent source and handling file loss during active service remain open. No production gate or migration was installed.

## Recovery verification and release of #288 · IJB-SRE-0106–0110

[Preflight](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7660848011) at 22:05 verified revision `879c17f913ba88c36dd8d24c`. The original test machine then disconnected. The attempted standalone paid-ordering run did not start there. GitHub and Render remained available. The [independent recovery check](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660952953) uses read-only repository permissions. It runs by explicit dispatch or an intentional `[verify public recovery]` prefix on the permanent Reliability branch. A rerun attempt skips the job. One test consent per deliberate run, no redirects, write replay, login, purchase, provider calls or webhook POST. It checks the unauthenticated gate and reads the employer view, published plans, health, OPTIONS and seven public samples. All prices, durations and public flags must match. A changing catalog leaves the comparison inconclusive even when the readings agree.

[Claim](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7660987046) followed #280 return, a draft #281, no other claim, fresh import, billing, deployment and head checks and passing [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49033018838), [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/49033018858) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49033018836) jobs. The [merge](https://github.com/CodeDiggs/jobboard/pull/288) tree matched `1ad010d2`. Render started [one replacement](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcesg4mk1f9s73a7j40g) on `d3b7f7b5`. TERM 22:18:39.038, master shutdown :39.940, next command :53.432, listener :57.265, live :58.382. The command gap was 13.492 s. A homepage GET still returned 502 at :58.615. From 22:17:47 through 22:21:00 exclusive, padded then trimmed logs contained 63 distinct requests, 57 HTTP 200s, three 303s, two expected 428s and that one 502. Sixty requests were the two post-release checks, both **after** the live marker. The only writes were two test agreements. The replacement was lightly sampled. One observed 502 does not show that availability improved during the gap.

| Public check, Render ms | Revision | Directory pair | NC / US / SE regions | SE page one | Plans | Webhook OPTIONS |
| --- | --- | ---: | --- | ---: | --- | --- |
| [#280 control](https://github.com/CodeDiggs/jobboard/actions/runs/49033013158/job/150821227779) | `36f4a7a514b50b75035904c1` | 3,905 / 12 | 21 / 41 / 55 | 6,288 | 2 / 4 / 4 | 6 / 3 / 3 |
| [#288 startup, failed revision gate](https://github.com/CodeDiggs/jobboard/actions/runs/49033562540/job/150822997997) | `7cac86a4ff1a2455340dbed3` → `92631af488bd2e18f2d4b8da` | 3,007 / 771 | 25 / 19 / 24 | 2,722 | 3 / 3 / 4 | 4 / 2 / 2 |
| [#288 subsequent sample, passed](https://github.com/CodeDiggs/jobboard/actions/runs/49033683208/job/150823382956) | `c8b5ebd46c37a4a0150ae0b4` | 767 / 10 | 18 / 18 / 27 | 836 | 5 / 3 / 4 | 3 / 4 / 4 |

All 90 request IDs across those three runs matched Render. The three 250-code count hashes were `7e2d2a3a0520f9da`, `a63d7848b9b10336` and `e118e6dcb66c89f4` for unfiltered, sponsored visa and employee card with housing. Counts for NC, US, SE, BE and BN were 3, 12,935, 41,855, 25,081 and 1. Belgium comprised 77 indexed and 25,004 licensed. GB sponsored 13 and CZ combined 509. The seven ordered page hashes and three region hashes also matched. The ten comparisons all agreed in each run. Only the first and third runs held a single revision. These timings reflect different cache, catalog and load conditions. In particular the Swedish page is a separate query. No causal speedup claimed from these samples.

After restoring the working environment from the permanent branch the [handoff control](site-reliability/rehearse_forem_handoff.py) passed again. In an isolated Marketplace fixture, the two promoted plans preceded a newer ordinary vacancy. Refunding the three paid plans and replaying late completion left two ordinary jobs. Directory and page totals agreed before and after. The frontend build passed with the existing large-chunk warning. [#177 findings](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7661045020) · [#199 billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7661049972) · [Window returned](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7661053272) · [Updated order for #281, #287 and #251](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7661015494).

## Independent controls on the restored machine · IJB-SRE-0111–0112

[Billing timeout](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7661110995) · Run `python docs/site-reliability/rehearse_checkout_overlap.py --store sqlite --size 41951 --hold-through-timeout` in the isolated environment. The real reservation wait expired after 35.060 s with 503, Retry-After 10 and zero provider calls. No billing customer or payment existed, the draft remained and the 10,000 ms busy timeout was restored. The deliberate hold extended publication to 42.806 s. A fresh click after lock release reached the simulated provider and lost its response in 0.024 s. Only explicit recovery used the same session key and payload. The replacement app, duplicate completion, single payment and job and reversal checks passed.

[Country read control](site-reliability/rehearse_country_reads.py) · Use Linux, the pinned requirements and a disk-backed working directory with at least 600 MB free for the temporary database. Use full trees for the previous and current application. No production settings or data are needed. From the repository root run the following commands with the same Python interpreter. The previous tree is extracted under a new temporary directory.

```sh
previous=$(mktemp -d)
git archive 30446c79 | tar -x -C "$previous"
PYTHONPATH="$previous/backend" python docs/site-reliability/rehearse_country_reads.py
PYTHONPATH=backend python docs/site-reliability/rehearse_country_reads.py
```

Partial archives failed on missing language JSON and then the Visa stylesheet. A fixture under memory-backed `/tmp` gave 0 MB for both, unusable as a cold disk comparison. The script now uses a temporary directory under the working directory, syncs only the fixture and reports a warning for a zero read counter. With the separate production-style test agreement database the main fixture again occupied 511,660,032 bytes. On the replacement machine using SQLite 3.53.1, the old and new unfiltered cold queries took 708 and 412 ms and read **511.42 and 18.71 MB**. Warm times were 314 and 277 ms. Sponsored selection took 1,607 and 1,358 ms cold, 59 and 40 ms warm and read 65.52 MB cold on each. Both pairs matched the earlier digests. Treat filesystem, engine, cache and publication policy as experimental inputs.
