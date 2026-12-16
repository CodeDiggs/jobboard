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
