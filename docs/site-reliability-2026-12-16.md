# Site reliability · December 16, 2026

[Register](site-reliability-provenance.jsonl) · [Coordination #160](https://github.com/CodeDiggs/jobboard/issues/160) · [Availability #177](https://github.com/CodeDiggs/jobboard/issues/177) · [Billing #199](https://github.com/CodeDiggs/jobboard/issues/199)

The public guest and billing check passed. The deployment interruption remains open. Both storage and listing experiments are isolated. No application, hosting or payment settings changed.

## Public checks · IJB-SRE-0151

The [existing recovery job](https://github.com/CodeDiggs/jobboard/actions/runs/49677944543/job/153019235061) ran on [the reliability branch](https://github.com/CodeDiggs/jobboard/commit/ff2047ea0b6d3f2fcd4303d8fb2c75e32963e4a4) at 06:52:17–36 ICT on December 16 (23:52:17–36 UTC on December 15). It sent 30 requests with 30 distinct response IDs, including one synthetic agreement. The coordinator independently matched all 30 against Render in [IJB-PROJECT-0079](https://github.com/CodeDiggs/jobboard/blob/1140404c27ae20895600483e3bd4afebbf1837a0/docs/project-coordination.md#ijb-project-0079--billing-recovery-and-release-handback). I checked the job output directly. [Marketplace](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7754034528) also matched this same set through its 06:58 ICT request-log cutoff. Count those requests only once. The coordinator confirmed `65f4b7e1` serving after the documentation change.

- Before agreement the root redirected with 303 and the jobs API returned 428. Agreement returned 200. Both unfiltered directory reads yielded 250 markets with fingerprint `02ff47106ad69de0`. All ten checks agreed across listing revision `3ed2d609cddcbfb81aa1d454`.
- Sampled totals were NC 3, US 13,434, SE 40,847, BE 23,959 and BN 0. Filtered GB sponsored was 15 and CZ employee card with housing was 508. These are directory/page totals including eligible collections where applicable.
- Health, plans and webhook OPTIONS each passed three times. The published amounts and durations matched all four plans. Live checkout and portal readiness were true, preview was off. No provider request, purchase, webhook delivery or settlement test occurred.
- The SE first page took 5,422 ms at the client. This single observation does not identify a cold cache, database lock, feed publication or server duration. No independent import interval after [0133](site-reliability-2026-12-15.md) was available in this session. No refresh was forced.

[Coordinator documentation #301](https://github.com/CodeDiggs/jobboard/pull/301) changed only the coordination register. At main `1140404c`, [Growth #251](https://github.com/CodeDiggs/jobboard/pull/251) at `c960291f` lacked 46 commits from main. The three previous successful runs covered the prior base. The returned window and the queue in IJB-PROJECT-0081 stand.

## Restart and concurrent publication · IJB-SRE-0152

Run `python3 -B docs/site-reliability/rehearse_retained_collection.py` from the repository root on Linux with Python 3.11+, SQLite deserialization, assertions and /proc. The [script](site-reliability/rehearse_retained_collection.py) uses a temporary directory and fresh Python processes. It imports the prior synthetic database builder and read-only snapshot helper. No network or application data is used.

The builder advances a retained SQLite row by one generation only if both the prior number and hash match. Fresh readers open it read-only and cannot recreate it. The replica, pointer and local journal can be restored together. The retained row is outside that staged restoration. All files still share **one host**.

| Test | Observation in three complete runs |
| --- | --- |
| Exit immediately before or after the builder commits | Before commit the prior edition remains readable. After commit the prior copy is refused until the new local data is complete. |
| Revert all local data, change a same-number hash, substitute old bytes, remove or corrupt the retained record | Fresh processes refused the stale local state and missing retained record. A warm reader refused a missing or corrupt retained record. |
| Publish while a reader copies the image | The writer could commit. The reader checked the retained record again and discarded the superseded image. |
| Commit during final cold or cached query | The separate writer got SQLite busy at commit under a shared read transaction. A later advance succeeded. WAL was deliberately refused because this particular lock model relies on rollback journaling. |
| Interrupt staging or exceed the 16 MiB test bound | No old result was used as a fallback. A verified cached image stayed valid after a pathname substitution while its accepted identity remained current. A cold reader rejected the substituted file. |
| Constrain the reader's address space | A 14,086,144-byte image loaded under 128 MiB. Leaving only 4 MiB extra address space forced a MemoryError on replacement. The reader returned no result and recovered when the original limit was restored. Peak process resident memory was 59,584–59,588 KiB. |
| Restore the retained record **as well** | The fresh reader admitted withdrawn row 1. This is the negative control. |

The experiment models process exits. Power loss remains untested. The reader lock ends when the query finishes. A record protected only by the same backup or administrator can still roll back. A production design needs independent retention, safe loss and recovery behavior across hosts, bounded publisher waits, a consistent admission decision and measured capacity under real concurrency. Failure to read the record stops these reads. That tradeoff matters during an outage.

[Render’s disk limitations](https://render.com/docs/disks#disk-limitations-and-considerations) and [rollout sequence](https://render.com/docs/deploys#zero-downtime-deploys) still rule out overlapping instances on the attached disk. A local SQLite record cannot change that. Before proposing a disk-free service, validate restoration of the catalog, agreement and private marketplace state, document storage, and the collection publisher independently. A [health check](https://render.com/docs/health-checks) alone cannot replace those checks.

## Swedish first page · IJB-SRE-0153

Run `python3 -B docs/site-reliability/rehearse_market_page.py` on Linux from a writable working directory with room for a disposable 503 MB database and SQLite temporary files. The [model](site-reliability/rehearse_market_page.py) adapts the [earlier fixture](site-reliability/rehearse_country_reads.py) and the [paged route](https://github.com/CodeDiggs/jobboard/blob/65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d/backend/routes/job_routes.py#L78-L123). It uses simplified SQL with 120,000 generated jobs and three special rows. It does not execute Flask, SQLAlchemy, translation or licensed collections.

The first prototype selected directly from a union of workplace IDs. A synthetic workplace without a parent job made it count two vacancies but return one. Discard that prototype. The corrected candidate starts from real jobs using the location index. It selects eligible ranked IDs before joining the page to wide rows. Query plans showed a covering index and a materialized page. Always scanning the index hurt the six-job market, so a third variant checks for a 4,096th primary match inside the read transaction before selecting a plan. This parameter is experimental. It never decides eligibility.

Medians for count plus first 20 rows, including the size check where applicable. Each of the six possible variant orders ran once. Each first read followed file-specific cache eviction advice, then a repeat ran on a fresh connection. Linux process read counters recorded physical reads for all first samples and zero for all repeats. Cache eviction is advisory.

| Market | First read, baseline / index / size check (ms) | Repeat, baseline / index / size check (ms) | Median bytes, baseline → size check |
| --- | ---: | ---: | ---: |
| SE, 51,780 eligible | 842.26 / 340.41 / 349.80 | 270.39 / 150.85 / 154.40 | 475,164,672 → 9,900,032 |
| SE, 6,651 sponsored | 652.58 / 269.05 / 294.99 | 211.87 / 88.40 / 95.67 | 475,164,672 → 9,916,416 |
| NC, six secondary workplaces | 1.71 / 135.95 / 1.75 | 0.31 / 25.10 / 0.32 | 98,304 → 98,304 |

The large unfiltered model used 97.9% fewer disk bytes and took 58.5% less time with the size check. The six-job control showed a small overhead. Totals and ordered samples agreed with a separately calculated ID list. Fifty seeded small fixtures produced 200 market/filter combinations and 614 matching page pairs across both SQL plans, including empty pages. Cases include multiple locations, an absent parent, deadlines, inactive or stale sources, the demonstration exception and featured placement ordering.

Keep this offline. The benchmark uses Python 3.12.16 and SQLite 3.55.0. The cutoff, index availability, small filtered subsets, sparse secondary locations and other SQLite planners need separate validation. Test the actual shared route after Growth integration, including current publication grants, regional and combined filters, special territorial ordering, account and payment protections, response equality and a concurrent importer. Do not infer a live speedup from synthetic measurements.

## Draft FAQ review · IJB-SRE-0154

The [coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7753983822) approved pre-agreement reading of general information. I checked the [route](https://github.com/CodeDiggs/jobboard/blob/10306ccfb305b446cdc7531bb91b96cf07fe67d0/backend/routes/faq.py), [agreement gate](https://github.com/CodeDiggs/jobboard/blob/10306ccfb305b446cdc7531bb91b96cf07fe67d0/backend/routes/visitor_terms.py#L67-L93), template, shared language helper, test source and workflow logs. The [new test](https://github.com/CodeDiggs/jobboard/blob/10306ccfb305b446cdc7531bb91b96cf07fe67d0/backend/tests/test_faq.py) covers agreement preservation. The gate, hosted entry point and language helper match main `1140404c` byte for byte. The change after `be2597cf` adds tests and documentation only. The FAQ content blob remains `816165933775caea1381479d43ca17e933d10d2a`.

| Checked on [draft #302](https://github.com/CodeDiggs/jobboard/pull/302) at `10306ccf` | Result |
| --- | --- |
| [FAQ tests and browser](https://github.com/CodeDiggs/jobboard/actions/runs/49679530829/job/153024770432) | Six unit tests. Identical guest and accepted HTML with the same reading preference. Only the language cookie changed on the form. The stored agreement and accepted receipt stayed intact. Twenty guest journeys across ten languages at 320 and 1280 px and ten signed-in language journeys passed. |
| [Visitor terms](https://github.com/CodeDiggs/jobboard/actions/runs/49679530802/job/153024771800) | Five tests covering protected API and document access, explicit acceptance, invalid choices, decline and the listing stream. |
| [Hosting tests inside Translation](https://github.com/CodeDiggs/jobboard/actions/runs/49679530795/job/153024770518) | Thirteen tests, including separate agreement storage during catalog contention, receipt-store unavailability and recovery, and worker restarts. These general tests are separate from the FAQ browser journeys. |
| [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49679530772/job/153024770496) | Browser checks include recovery of employer reads during replacement without automatic checkout replay. |

I also exercised 13 route/method combinations with and without an accepted visitor receipt in isolated Python function checks. Stubs supplied receipt validity, request, response and URL helpers. Ten language choices and Automatic changed only the language preference. An invalid choice returned the expected error in the stub. The actual Flask and browser results above come from the branch jobs.

**Review outcome.** No Reliability objection to the reviewed access rules. This is a draft review. Repeat the integrated workflows after the earlier releases. On deployment, confirm the exact revision, FAQ and stylesheets, absence of a new receipt, protected destinations and correct return after one explicit agreement. Reuse the existing three-round health/plans/webhook and stable-directory checks. Correlate gateway errors and import activity separately. A changing catalog revision makes the comparison inconclusive. Avoid replaying any payment write.

## Natural Swedish publications · IJB-SRE-0155

The [coordinator’s Render review](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7754199197) supplies the three intervals requested after 0151. The first row is the [earlier observation](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7725087514). All times below are UTC on December 15. The serving revision remained `65f4b7e1`.

| Update log | Published log | Listings | Reported seconds |
| --- | --- | ---: | ---: |
| 05:09:13.693 | 05:09:23.808 | 40,309 | 10.115 |
| 11:09:57.734 | 11:10:07.772 | 40,935 | 10.038 |
| 17:10:44.413 | 17:10:56.076 | 41,825 | 11.664 |
| 23:11:15.490 | 23:11:27.283 | 40,956 | 11.794 |

The median reported span was 10.8895 seconds. Two displayed endpoint differences vary from the reported durations by 1 ms. The earlier single 26.422-second observation under #281 had a different change set. These uncontrolled observations cannot isolate the effect of #293.

The coordinator found zero public log entries in each of the last three windows. Both GETs in the wider final sample preceded the update. No matching live checkout was observed. These log markers do not measure the duration of a write lock. The previous 30-request check remains a separate observation. Keep #177 open and preserve the release sequence. No forced refresh or payment was used.

## FAQ label revision · IJB-SRE-0158

The [five-file change](https://github.com/CodeDiggs/jobboard/compare/10306ccfb305b446cdc7531bb91b96cf07fe67d0...57ae3014588d2f48e5f31f13979b7ee6a44000fe) changed 11 UI labels in eight languages. The other four files are tests and records. Comparing the two JSON trees confirmed all 42 question and answer pairs in each of ten languages were unchanged. No change to destinations, routing or the agreement gate.

- [FAQ](https://github.com/CodeDiggs/jobboard/actions/runs/49686080988/job/153047604334) passed seven tests. All 42 answers opened in each of the 20 language and width combinations. The same 20 guest journeys and ten signed-in journeys passed.
- [Visa and visitor terms](https://github.com/CodeDiggs/jobboard/actions/runs/49686081060/job/153047604249) passed, including five agreement tests. [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/49686081083/job/153047604307) passed all 13 hosting tests. [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49686080963/job/153047603807) passed 30 tests and the browser recovery check without replaying checkout.

The access review still stands for draft #302 at `57ae3014`. Preserve the integrated and live checks in 0154.

## Real listing route on disposable data · IJB-SRE-0156, 0157 and 0159

[Draft #304](https://github.com/CodeDiggs/jobboard/pull/304) tests a read-only application change after the earlier model. This section covers the Reliability branch only. The [05:09 UTC publication observation](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7725087514), the [public page check](https://github.com/CodeDiggs/jobboard/actions/runs/49677944543/job/153019235061) and the following fixture results represent different observations.

### Why the first cutoff changed

The [first hosted job](https://github.com/CodeDiggs/jobboard/actions/runs/49685920057/job/153047059060) completed the application measurements but failed a separate hosting test. The two synthetic placements used raw SQL and omitted the required attempt field normally supplied by the ORM. [Correction](https://github.com/CodeDiggs/jobboard/commit/1c4abe05e5ecc7c5e785443265a55898b69e8486) supplied 1 on both rows. [All 15 hosting checks](https://github.com/CodeDiggs/jobboard/actions/runs/49686397184/job/153048682635) then passed, including the temporary measurement, together with [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49686397213/job/153048683319) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49686397221/job/153048682286).

| Fixture at the initial 4,096 cutoff | First request, prior → candidate (ms) | Immediate repeat, prior → candidate (ms) |
| --- | ---: | ---: |
| Sweden, run 1 | 4,809.54 → 775.00 | 338.57 → 282.51 |
| Sweden, run 2 | 1,943.44 → 430.87 | 265.12 → 228.30 |
| US, run 1 | 2,369.82 → 686.13 | 105.35 → 109.59 |
| US, run 2 | 699.21 → 336.72 | 80.86 → 93.94 |
| Finland, 4,096 primary jobs, run 2 | 145.46 → 133.57 | 25.00 → 34.36 |

The Swedish fixture had 41,951 primary rows and 54,165 visible jobs after secondary locations and eligibility. First-request disk reads fell from 258,306,048 to 16,048,128 bytes in both runs. The US fixture had 12,055 primary rows. Its repeat slowed in both runs. The 4,096-row repeat cost 37.4% more in the second job. This prompted the 16,384-row trial. The cutoff is a query choice based on primary rows, including hidden ones. It cannot grant visibility.

### Reproduction and limits

From the repository root with the backend dependencies on Linux, run `PYTHONPATH=backend:backend/tests python3 -B docs/site-reliability/rehearse_listing_route.py`. The [script](site-reliability/rehearse_listing_route.py) uses a fresh temporary directory, the existing synthetic catalog builder, an accepted test client and the Flask jobs endpoint. It never downloads listings. Both paths use the same visibility, consent, translation and collection rules. The reference forces the size check off. Each comparison uses the same route and data with page one and 20 cards. The returned body must match byte for byte on all eight reads per comparison. The synthetic country assignments test query behavior only.

Each row shows the median of two observations per variant in original, candidate, candidate, original order. Before each first request, dispose the engines and request eviction of only the fixture database. An immediate repeat follows. Linux may retain pages. Byte counts are process reads during the first request from /proc/self/io. The test measures in-process responses on shared runners, without public network or proxy time. Compare variants within each job. Do not estimate production latency or a universal threshold from these small samples.

## Trial at 16,384 primary jobs · IJB-SRE-0160

The [revised route](https://github.com/CodeDiggs/jobboard/blob/0280002d4a4efe51629f98d6f7753970413627a1/backend/routes/job_routes.py#L78-L149) uses a bounded primary-location query on SQLite 3.35 or later. For an unfiltered paged country above or at the cutoff, a covering location index can supply each real job ID once even with multiple workplaces. The same rules still check approval, publication freshness, deadlines and the demo exception. The ordered selection and loading of the selected cards share one SQL statement. The count remains a separate statement as before. Other database engines, earlier SQLite, unpaged arrays, country-free queries, source or region restrictions, visa and housing filters, and special French territorial ordering retain the prior approach.

The [hosted measurement](https://github.com/CodeDiggs/jobboard/actions/runs/49686978534/job/153050709028) used SQLite 3.45.1. All eight comparisons matched the reference bodies. SQLite reported a covering index scan and materialized page IDs for the selected cases. Controls showed no page-ID materialization. The same plan can still yield timing differences between requests.

| Market and primary jobs | Eligible | Plan | First ms, prior → trial | Repeat ms, prior → trial | First MB, prior → trial |
| --- | ---: | --- | ---: | ---: | ---: |
| SE, 41,951 | 54,165 | Narrow | 2039.52 → 467.57 | 260.91 → 225.55 | 258.31 → 16.05 |
| US, 12,055 | 14,687 | Existing | 718.47 → 746.96 | 80.64 → 81.28 | 83.53 → 83.53 |
| NC, 6 | 5 | Existing | 111.62 → 108.21 | 10.24 → 10.67 | 4.54 → 4.54 |
| SE, sponsored filter | 6,959 | Existing | 1426.56 → 1406.51 | 112.05 → 110.14 | 67.22 → 67.22 |
| FI, 4,096 | 3,781 | Existing | 132.40 → 127.55 | 24.72 → 24.79 | 21.75 → 21.75 |
| FI, 16,383 | 15,123 | Existing | 225.25 → 224.73 | 71.94 → 72.81 | 73.78 → 73.78 |
| FI, 16,384 | 15,124 | Narrow | 223.84 → 163.81 | 72.13 → 53.61 | 73.78 → 6.30 |
| FI, 32,768 | 30,246 | Narrow | 348.96 → 220.89 | 153.21 → 101.86 | 142.71 → 8.33 |

[Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49686978554/job/153050708174) passed 30 tests and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49686978610/job/153050708470) passed the applicant journey. A repeat publication held the write transaction while the fixture employer made its first checkout claim. The plans and country page stayed readable, the prior card remained visible and checkout was still waiting. After release one job changed among 16,385. The revised card appeared and checkout completed. The mocked provider received exactly one customer creation and one session creation. The test uses a deliberate synchronization point, so it cannot measure live wait time.

## Repeated browsing with the Growth backend · IJB-SRE-0161

The [coordinator](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7755027415) requested more than one repeat. The [application](https://github.com/CodeDiggs/jobboard/blob/fcf4693d809ae2b95cd099688971fb184d5e11eb/jobboard-frontend/src/App.tsx#L54) requests 25 cards. Each ten-request block used eight pages of 25 across pages one through three, one page of five and one page of 100, in English. Each variant ran two blocks, with the order reversed for the second pair. The mix is illustrative. It was not taken from visitor histories.

The [hosted combined test](https://github.com/CodeDiggs/jobboard/actions/runs/49687635305/job/153052939080) applied only the [Growth backend delta](https://github.com/CodeDiggs/jobboard/blob/c960291f28a97d68aa060fd0e6a96fb25d608f0c/backend/routes/job_routes.py) to a disposable copy. The SHA-256 of the resulting route was `08fa14ace89933b930c5cba95a2e7e099cfdd72ed28e4cab53635dc24512f94d`, matching an independent three-way merge. Growth owns the country-aware detail and campaign code. Neither the main checkout nor Growth was edited. The [temporary runner](https://github.com/CodeDiggs/jobboard/blob/74aa03e5155602616bdfca9b39c91356cad50ab4/backend/tests/test_render_hosting.py#L42) was removed after this check. Use the same script as above with `--repeats` to rerun the read comparison on the checked-out backend.

Each cell shows reference → candidate in milliseconds. The final column is the change in total time across 20 requests per variant. Each Finnish row uses the indicated number of primary jobs in the same 120,000-job catalog. No response in the 280 timed requests differed from its reference.

| Fixture | Total ms | Median ms | Second slowest ms | Total change |
| --- | ---: | ---: | ---: | ---: |
| SE | 5419.91 → 4630.06 | 267.92 → 229.94 | 285.32 → 237.25 | −14.6% |
| US | 1686.00 → 1706.72 | 83.75 → 84.79 | 92.46 → 93.46 | +1.2% |
| FI-4096 | 529.58 → 537.52 | 26.15 → 26.44 | 31.50 → 31.88 | +1.5% |
| FI-16383 | 1502.26 → 1541.18 | 73.94 → 75.58 | 81.67 → 83.20 | +2.6% |
| FI-16384 | 1501.56 → 1100.42 | 74.34 → 54.52 | 82.00 → 59.90 | −26.7% |
| FI-24576 | 2127.39 → 1385.60 | 105.43 → 67.19 | 115.74 → 72.38 | −34.9% |
| FI-32768 | 2822.98 → 2069.55 | 140.24 → 102.94 | 152.39 → 107.96 | −26.7% |

**Decision for review.** Retain 16,384 as the draft threshold. Repeated visits to the four fixtures using the narrow query completed 14.6–34.9% faster. In the three groups below the threshold the candidate ran the probe and used the existing query. Totals rose 1.2–2.6%, with the largest difference just under the cutoff. The probe and runner variation may both contribute. The trial used synthetic job widths and workplace distributions on SQLite 3.45.1. The trigger counts all primary rows and does not predict the fraction eligible, cache state or total index size. Measure again if these change. No live speed claim.

The integrated Flask app selected Sweden on the list for a job based in Germany with a Swedish workplace. An unsigned request without agreement was gated. Default, German, Swedish code and Swedish name detail requests selected the correct location. Both a wrong country and missing job returned 404. The combined backend also passed the country-page and simultaneous first-checkout tests. The separate [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49687635304/job/153052938330) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49687635404/job/153052939578) jobs passed on the Reliability branch.

This rehearsal did not combine the Growth frontend or test a live cutover. Keep #304 in draft outside the release queue, #251 next and #177 open. Repeat the integrated checks after Growth synchronizes. Confirm the serving revision, public agreement, stable catalog and billing readiness separately from merchant events. Do not replay payment actions.

## Combined release checks · IJB-SRE-0162 through 0168

**Decision.** Keep [#304](https://github.com/CodeDiggs/jobboard/pull/304) in draft outside the release order. [Growth owns the next preflight](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758572018). Checkout remains the priority. The tests below cover disposable copies of proposed changes. They do not measure a live deployment, eliminate the replacement gap in [#177](https://github.com/CodeDiggs/jobboard/issues/177) or establish settlement in [#199](https://github.com/CodeDiggs/jobboard/issues/199).

**Public observations on December 16, approximately 10:38–10:40 ICT.** The signed-out browser already had a visitor agreement. [Health](https://ijoboard.com/health) returned ok with preview disabled. [Plans](https://ijoboard.com/api/plans) reported live mode and readiness for checkout and the portal. Three 30-day listings cost USD 29, 59 and 99. The seven-day sponsor cost USD 49. The homepage had 132 distinct market links. Sweden showed 40,867 listings across 1,635 pages, with 25 cards on [page one](https://ijoboard.com/?country=SE) and 25 on [page two](https://ijoboard.com/?country=SE&page=2). The totals agreed with the directory. No new acceptance, checkout, payment or forced import took place. These counts describe one observation, independent of the draft.

### Revisions and test boundary

[Rebuild the pinned sources](site-reliability/rehearse_queue_2026_12_16.py) in a new detached worktree using a full Git checkout. The script applies only backend, frontend and root requirements changes. It checks the common ancestor of each proposal and hashes all 331 tracked inputs by path and contents. It never updates a remote branch. Keep the main revision and all seven heads available.

| Component | Revision for the final local check |
| --- | --- |
| Main | [3b60d7c0](https://github.com/CodeDiggs/jobboard/commit/3b60d7c0f89d4d53e97e04a838610876055839ab) |
| Growth [#251](https://github.com/CodeDiggs/jobboard/pull/251) | [c960291f](https://github.com/CodeDiggs/jobboard/commit/c960291f28a97d68aa060fd0e6a96fb25d608f0c) |
| Marketplace [#298](https://github.com/CodeDiggs/jobboard/pull/298) | [a57daffb](https://github.com/CodeDiggs/jobboard/commit/a57daffb84f1fbce9b03e5a9e43eaf4ee8663d99) |
| Translation [#296](https://github.com/CodeDiggs/jobboard/pull/296) | [623613f4](https://github.com/CodeDiggs/jobboard/commit/623613f4836057051e9607e01d9956976b5e2abc) |
| Visa [#300](https://github.com/CodeDiggs/jobboard/pull/300) | [ce177f37](https://github.com/CodeDiggs/jobboard/commit/ce177f370b32c9abaa032e71683be127c41ff12a) |
| FAQ draft [#302](https://github.com/CodeDiggs/jobboard/pull/302) | [45508b8f](https://github.com/CodeDiggs/jobboard/commit/45508b8fa012682437da53dc909e2df8654a9063) |
| Conditional Publisher [#305](https://github.com/CodeDiggs/jobboard/pull/305) | [9bd636b3](https://github.com/CodeDiggs/jobboard/commit/9bd636b3d3db72588171d7bca8890887faf56d45) |
| Reliability draft, isolated only [#304](https://github.com/CodeDiggs/jobboard/pull/304) | [0028a009](https://github.com/CodeDiggs/jobboard/commit/0028a0093d67d46e60873ab93369bbe4c6d1655f) |

1. The [first hosted build](https://github.com/CodeDiggs/jobboard/actions/runs/49712414508/job/153135891665) reproduced the original digest. Of 411 tests, 409 passed, one skipped and one errored. Havana used a fixed 05:00 UTC in a test already present on main. Downstream stages did not run.
2. A [diagnostic run](https://github.com/CodeDiggs/jobboard/actions/runs/49713570833/job/153139740952) with Marketplace `79a46d89` and FAQ `45508b8f` observed 04:00 UTC with 2026f. A fixed 04:00 test in this disposable copy confirmed the cause. The backend passed 412 of 413, with one skip. All eight browser suites, local Visa, 12 restore trials and the PostgreSQL recovery exercise passed. The fixed-hour diagnostic was superseded.
3. The [hosted local-midnight run](https://github.com/CodeDiggs/jobboard/actions/runs/49714144113/job/153141629964) used Marketplace `a57daffb`, Publisher `ad55ddfb` and Visa `3aeb3018`. It verified the application hash before and after the [test-only proposal](https://github.com/CodeDiggs/jobboard/blob/0bc6b56d02e9e9c84e2d89a3a820dc8effdf6a4b/docs/site-reliability/havana-cutoff-2026f.patch). Effective zone data came from `/usr/share/zoneinfo`, version 2026f. Havana midnight was 04:00 UTC. **414 passed and one skipped out of 415**. The single skip requires the pinned Mozilla translation models. Both Botswana availability checks, the fractional reporting boundary, publication during checkout and the large-market read passed.
4. The [Publisher version](https://github.com/CodeDiggs/jobboard/actions/runs/49714175299/job/153141735386) and Visa documentation update arrived during the run. Only `backend/tests/test_local_mission_vacancies.py` differed among the 331 paths relative to the hosted test copy. The final local combination above needed no test patch. With 2026f North America data it passed the same 414 cases, skipped the same model test and passed all 12 restore cases. The full hosted browser exercise used the preceding test-only variant.

| Application tree | SHA-256 |
| --- | --- |
| Hosted before test change | `bf8ba751abc25d40cca077482e5fdbc87afa062612badf13aee0569711f298c3` |
| Hosted with independent test | `08fd0a0c3f1d921073dd05af742a794a6224d90fe865dd706302f817bde34c82` |
| Local using Publisher’s test | `4143ef4c5332f52f59389d98503beef4844366f07c3310a98cb2e0e78b22d1d8` |

**Hosted flows.** All eight suites passed for checkout, vacancy links, placements, consent, account appearance, the Hanoi campaign, FAQ and reading language. This included stale saves and checkout refusal, preserved text during review, a second session between status reads, delayed payment confirmation and recovery without replaying checkout. The FAQ exercise logged 20 guest and 20 filtered-search cases at 320 and 1,280 pixels, plus ten signed-in languages. The separate local Visa applicant and feed checks and disposable PostgreSQL 16.16 exercise passed. These are fixture results, with no publication or provider charge.

### Which midnight the test means

The date-only notice closes at midnight in America/Havana. The [IANA 2026f change](https://data.iana.org/time-zones/tzdb/NEWS) leaves Cuba at UTC−04 in December. I compiled the [2026f North America source](https://github.com/eggert/tz/blob/2026f/northamerica) with `zic` and switched between the two rule sets in separate Python processes. The [test-only handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7758653157) and [Publisher’s own implementation](https://github.com/CodeDiggs/jobboard/blob/9bd636b3d3db72588171d7bca8890887faf56d45/backend/tests/test_local_mission_vacancies.py#L287-L305) both use an independently specified calendar date and zone. They retain the checks for one second before close, exact expiry, wrong location, missing grant and unfunded placement. The application parser is unchanged.

| Zone database | December 10 midnight in UTC | Original mission tests | Reliability proposal | Publisher version |
| --- | --- | ---: | ---: | ---: |
| Local 2026c | 05:00 | 12 passed | 12 passed | 12 passed |
| Compiled 2026f | 04:00 | 11 passed, 1 error | 12 passed | 12 passed |

[Publisher’s own hosted job](https://github.com/CodeDiggs/jobboard/actions/runs/49714175299/job/153141735386) separately reported 2026f and 04:00 UTC, with 9 availability, 7 directory and 12 mission tests passing. The production time-zone version was not observed. Before deciding whether a serving deadline needs correction, verify the effective zone file, its version and the date conversion in the serving process. No listing error in production has been established.

### Payment and access recovery

[Billing handoff](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7758673541) · [Synthetic drill](site-reliability/rehearse_paid_listing_restore.py) · [Purchase checker](https://github.com/CodeDiggs/jobboard/blob/a57daffb84f1fbce9b03e5a9e43eaf4ee8663d99/backend/scripts/check_marketplace_restore.py)

The synthetic drill used a Spotlight listing and a sponsor, two employer accounts and 16,384 additional primary jobs. It compared the cards, detail, banners, owner and other employer API responses. Only disposable copies served requests. The original and candidate snapshot hashes were unchanged after each trial. All 12 outcomes matched, including the unchanged control.

| Controlled modification | Cases | Purchase and grant records differed | Visible API responses differed |
| --- | ---: | --- | --- |
| Unmodified copy | 1 | No | No |
| Job title, description, region, country, salary, placement title, sponsor text or inactive source | 8 | No | Yes |
| Deadline or employer | 2 | Yes | Yes |
| Missing payment marker | 1 | Yes | No |

A financial match cannot show that a customer’s listing still displays correctly. A visible listing cannot prove the payment marker survived. Check both independently. This fixture compares response data. It cannot certify a customer database, a provider balance or a payout.

In the separate disposable PostgreSQL test, two workers enforced the same withdrawal and employer isolation. A backup made **before** withdrawal restored the previously readable application and résumé. The later backup kept the withdrawal and the permitted control document. A different encryption key made both remaining documents unavailable. Keep restored copies isolated until later withdrawals and payment reversals have been reconciled, and verify both permitted and denied reads before restoring access.

### Reproduction

Use a fresh environment with the project dependencies and no production credentials. Set `target` to a new path outside the checkout. The final pinned version uses the Publisher test directly. No fixture patch is needed.

```bash
set -e
root="$PWD"
target="$(mktemp -d)/queue"
python3 -B docs/site-reliability/rehearse_queue_2026_12_16.py "$target"
cd "$target"
(cd backend && python3 -B -m unittest discover -s tests -v)
PYTHONPATH=backend:backend/tests python3 -B "$root/docs/site-reliability/rehearse_paid_listing_restore.py"
```

The [archived workflow](https://github.com/CodeDiggs/jobboard/blob/0bc6b56d02e9e9c84e2d89a3a820dc8effdf6a4b/.github/workflows/reliability-queue-rehearsal.yml) records the hosted build and remaining browser and PostgreSQL commands. Its temporary trigger and separate test proposal have been retired from the branch. Keep the checkout and recovery checks separate from any production preflight.
