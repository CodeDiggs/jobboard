# Site reliability · December 14, 2026

All times are UTC. This continues [the December 12 log](site-reliability-2026-12-12.md) and the [permanent register](site-reliability-provenance.jsonl) on `operations/site-reliability`. The original 112 lines, including reconciliation of 0050–0052, succession and [#260](https://github.com/CodeDiggs/jobboard/pull/260) recovery, have SHA-256 `d39f6ba477b2b2da681125dca3965d7bc8ff2664d293d6fe4457847a6547eca0`. John Giles retained billing priority. No new production checkout, provider test, account, source permission, storage change or expense.

## Production and the queue · IJB-SRE-0113

[Pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7686761434) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7686941098) · [Coordinator handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7686896595)

Main and the reliability branch started at `420e95d5`. The runtime still matched [deployment of #288](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcesg4mk1f9s73a7j40g), commit `d3b7f7b5`. The branch advanced without rewriting history through the documentation in #291 and #292 to `39a1ad9d`. No open Reliability PR or unaccounted deployment was found at intake.

Between December 12 22:28:31 and December 14 03:36:55, bounded request queries showed two unrelated 404 POSTs, no checkout or webhook delivery and no HTTP 500, 502, 503 or 504. The broad application log scan hit a tool rate limit. Narrow source queries succeeded. From December 13 02:00 to December 14 03:37, peak five-minute samples reached 0.0981 of 0.5 CPU and 371,040,260 bytes of 512 MiB. These samples do not exclude shorter spikes. [Marketplace separately reconciled the merchant and board](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7686823248).

The 03:37 run of `backend/scripts/check_release_recovery.py` matched 30/30 Render request IDs. A single synthetic consent was followed by public reads. Plans 4/3/4 ms, health 8/4/4 ms, webhook OPTIONS 5/3/3 ms at Render. Live checkout and portal flags were on and preview off. Standard $29, Featured $59 and Spotlight $99 covered 30 days, Banner $49 covered 7 days. The check does not submit a payment or exercise webhook signature processing.

Revision `b7964ea85dd7cc4d3b2aca1e` held. Two 250-code directories matched digest `4675209d9e61c78a`. Page totals agreed for NC 3, US 12,877, SE 39,704, BE 24,393, BN 0, sponsored GB 13 and employee-card plus housing CZ 509. Both unfiltered directory reads took 1,246 and 11 ms. The first Swedish page took 5,124 ms and still needs investigation.

### Natural Swedish catalog refreshes

| December 13 database message | Published | Rows | Elapsed seconds |
| --- | --- | ---: | ---: |
| 05:04:49.194 | 05:05:17.419 | 41,660 | 28.225 |
| 11:05:37.755 | 11:06:05.145 | 41,675 | 27.390 |
| 17:06:39.151 | 17:07:07.835 | 41,699 | 28.684 |
| 23:06:57.763 | 23:07:24.607 | 40,624 | 26.844 |

These are intervals between log messages. Actual lock duration and real first-checkout latency during these imports remain unknown. The longest interval leaves 6.316 s within the 35 s reservation timeout if the two start together and that entire interval blocks the reservation.

## First checkout during an existing catalog refresh · IJB-SRE-0114–0115

[Candidate #293](https://github.com/CodeDiggs/jobboard/pull/293) · [Code](https://github.com/CodeDiggs/jobboard/commit/314457bb8a67bdf4e9801064e20575749bc95c0e) · [Reliability observations](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7686979995) · [Queue request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7686993569)

The baseline called the ORM writer for every active listing even when nothing had changed. A new 501-row test on the original importer failed because it observed three batches for one edited title. The first comparison prototype checked every batch. With clustered edits, checkout on unchanged rows improved from 6.754 to 1.761 s, but a complete rewrite worsened from 7.048 to 9.761 s. For scattered edits the early comparison also slowed a rewrite from 6.754 to 7.488 s. The prototype was revised before submission.

After permission filtering and the SQLite refresh claim, the candidate reads stored origin and job fields, deadlines and exact secondary workplace and support sets in batches of up to 250. Unchanged rows remain present for the withdrawal calculation. New, reopened, changed and single-use inputs go to the normal writer. After a wholly changed batch the number of batches between comparisons doubles. Every intervening batch goes through the writer. Finding an unchanged row returns to checking each batch. No new schema, persistent hash, commit boundary, API retry, PostgreSQL comparison or incremental stream change.

### Reproduction

Use Python 3.11 or later with assertions, repository dependencies and the project test fixtures. The measurements used Python 3.12.16 and SQLite 3.53.1. Run from the repository root. The baseline is a full archive to retain shared data and locale inputs. Use a fresh temporary directory for it.

```sh
baseline=$(mktemp -d)
git archive 420e95d5 | tar -x -C "$baseline"
PYTHONPATH="$baseline/backend:$baseline/backend/tests" python docs/site-reliability/rehearse_checkout_refresh.py --size 40624
python docs/site-reliability/rehearse_checkout_refresh.py --size 40624
```

[The rehearsal](site-reliability/rehearse_checkout_refresh.py) preloads synthetic descriptions of 1,200 characters, employer, deadline and a secondary workplace for one in four jobs. Each case starts with the same catalog, a new synthetic employer and one new Standard draft. The importer holds the claim until the first conditional placement update starts. A guest can read prices during this hold and the mocked provider receives nothing until release. Each explicit action then sends exactly one customer and one session request with the expected session key. The script checks the revision, active totals, changed titles and absence of payments.

| First checkout in seconds, baseline → candidate | Unchanged | 406 scattered changes | All 40,624 changed |
| --- | ---: | ---: | ---: |
| Baseline run first | 8.363 → 1.162 | 7.955 → 1.653 | 6.948 → 9.280 |
| Candidate run first | 7.453 → 1.047 | 6.849 → 1.340 | 7.248 → 7.050 |
| Instrumented, baseline first | 6.962 → 0.745 | 6.853 → 1.238 | 6.848 → 6.548 |

With counters, publication after releasing the test barrier took 6.941 → 0.703, 6.790 → 1.140 and 6.770 → 6.475 s respectively. The writer received 0, 406 or 40,624 rows, versus 40,624 in every control. The full rewrite compared 1,750 rows in 0.016 s. Timings include system variability. The slower pair stays in the evidence. No reliable full-rewrite advantage or production speedup has been established.

The expanded backend run passed 381 of 382 with one optional pinned Mozilla model test skipped. The frontend build passed with the existing large-chunk warning. On `314457bb`, [Marketplace](https://github.com/CodeDiggs/jobboard/actions/runs/49208240444), [Translation](https://github.com/CodeDiggs/jobboard/actions/runs/49208240424) and [Visa](https://github.com/CodeDiggs/jobboard/actions/runs/49208240463) passed. Repeat current-head checks after intervening changes.

## First click, timeout and process replacement · IJB-SRE-0116–0118

[Billing evidence](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7686980311) · [Abrupt exit](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7687236585) · [Replica controls](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7687236819)

Install psycopg 3 and put local PostgreSQL binaries on PATH for dual-store tests. Use an unprivileged user and assertions. This run used a temporary PostgreSQL 16.2 cluster bound to loopback. These scripts create isolated fixtures. No merchant or customer data is needed.

```sh
python docs/site-reliability/rehearse_checkout_overlap.py --size 41951
python docs/site-reliability/rehearse_checkout_overlap.py --size 501 --store sqlite --hold-through-timeout
python docs/site-reliability/rehearse_forem_handoff.py
python docs/site-reliability/rehearse_refresh_exit.py
```

* The 501-row smoke on both stores passed. For 41,951 new jobs SQLite published in 8.691 s and a deliberately lost session response returned 503 in 8.567 s. PostgreSQL published in 39.704 s but returned the same induced 503 in 0.027 s. The latter can reserve independently of the catalog writer. A fresh explicit click on the replacement app recovered the same request key and body. Duplicate signed test completions yielded one payment and one job. Reversal removed the job.
* Holding the SQLite writer through the full budget returned 503 after 35.088 s, Retry-After 10 and zero provider calls. The draft stayed intact with no customer or payment row. The connection's normal 10 s busy timeout was restored. The next deliberate click exercised a separate lost-response case. No automatic checkout repetition.
* The [replica rehearsal](site-reliability/rehearse_forem_handoff.py) kept a builder journal outside the simulated database and file restore set. A missing or damaged journal, missing file and unacknowledged pointer all blocked the check. Repeating the identical acceptance was harmless. Replacing the pointer and file with withdrawn bytes at the current generation and timestamp fooled the previous generation floor. The independent digest rejected it. Restoring the journal too admitted the withdrawn vacancy. Generation 3 restored detail, attribution, licensed download and totals. This is a local failure model. Durable independent retention, recovery coordination and behavior after a successful check remain open.
* [Abrupt importer exit](site-reliability/rehearse_refresh_exit.py) stopped only a spawned child after 1,500 of 3,000 titles changed inside an uncommitted SQLite transaction. The observed WAL file was 4,593,832 bytes. The parent continued serving the last committed catalog and public prices. The pending explicit checkout returned 200 in 14, 23 and 18 ms from signaling the child across three trials. The latter two added an explicit HTTP transport guard in the child. A replacement app passed integrity and foreign-key checks with the previous catalog, revision and refresh claim. A later complete refresh published once. One fake customer and session per run, no payment. This does not model simultaneous loss of the checkout process or the Render disk transfer.

## Visa and Translation windows · IJB-SRE-0119–0121 and 0123

[Visa clearance](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687051198) · [Visa incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7687152578) · [Visa return](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687125175) · [Translation clearance](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687137063) · [Translation incident](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7687236819)

Visa requested a fresh bounded preflight because its worker could not confirm the Render workspace. At 03:56:23 UTC the only live version was #288, the last observed publication had finished, no billing write or competing claim was visible, two GitHub checks passed and the candidate was unchanged. The guest check matched 30/30, including all three billing rounds and all ten comparisons on revision `b7964ea85dd7cc4d3b2aca1e`. Visa claimed and merged its own work. Translation claimed only after Visa explicitly returned and the integrated `02b7fa31` had five passing checks, an idle deployment queue and no observed ongoing database or payment write. No manual deploy.

| UTC event | [Visa #287](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcfmifrbc2fs73ddef1g) | [Translation #281](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcfmlovlk1mc73av01lg) |
| --- | --- | --- |
| Automatic deploy | `af9a8575` at 03:57:51.254 | `38bc5f27` at 04:04:51.919 |
| TERM / master stopped | 03:58:34.273 / 03:58:35.275 | 04:05:36.844 / 04:05:38.253 |
| Next command / listener | 03:59:10.572 / 03:59:14.857 | 04:06:01.618 / 04:06:06.265 |
| Master stop to new command | 35.296 s | 23.365 s |
| Render live | 03:59:19.698 | 04:06:10.919 |
| Observed request window | 03:57:30–03:59:52 | 04:04:40–04:06:49 |
| HTTP 502 / distinct request IDs | 23 / 339 | 20 / 289 |
| First to last 502 | 03:58:37.844–03:59:25.090 | 04:05:43.993–04:06:11.645 |
| Observed failure span | 47.246 s | 27.652 s |
| 502 after live / matched SRE failures | 3 / 12 | 4 / 9 |
| Separate 499 records | 7 | 12 |
| Three recovered plan reads in ms | 4, 13, 4 | 3, 21, 80 |
| Three recovered health reads in ms | 5, 43, 5 | 7, 20, 4 |
| Three recovered webhook OPTIONS in ms | 3, 10, 68 | 4, 18, 3 |

Render log queries used eight seconds of padding and were trimmed to half-open intervals. Independent status-filtered queries agreed. Each deployment monitor made a single deliberate guest agreement and nine rounds of health, pricing and notification OPTIONS approximately 12 s apart. All 27 read IDs matched in each window. Counts include these probes, Visa's four failed Atom checks and other traffic. The span between observed failures does not measure continuous downtime or lost customers. On #287 successful responses overlapped late failures on the JavaScript bundle and listing version. The live marker alone cannot clear a window. In the two observed windows only consent or language writes appeared. No payment or webhook POST was observed. One-minute samples across 03:55–04:07 reached 0.1774 CPU and 397,119,500 bytes. Samples were discontinuous during replacement.

1. [Visa billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7687116691) and [public recovery](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687121515). The first 30 matched requests agreed numerically, but the revision changed from `9a1de8ddae041cb3fa4998e2` to `dd7e915bcfa9a585bddd2c37`. Treat that run as inconclusive. The next full sample ended at 04:00:39 UTC on the second revision throughout, matched 30/30 IDs, passed all ten comparisons and verified the four live offers three times. SE page one took 9,120 and 5,202 ms respectively.
2. [Translation billing](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7687236585) and [public recovery](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687231143). The fresh full sample through 04:06:59.974 held revision `df2c66feb461b7d430e6311b` throughout. All ten comparisons passed. The first log read matched 28/30. A later log query found the final health and plan requests, for 30/30 without repeating either. SE page one took 8,938 ms. Public availability and translated-title acceptance have separate owners.

## Signed-out market census · IJB-SRE-0122

[Publisher request](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687076066) · [All 250 codes and alternate routes](site-reliability/directory-2026-12-14.csv)

On #287 from 04:04:41–46 UTC the guest API and homepage remained at `df2c66feb461b7d430e6311b`. The directory returned 88 codes with positive counts and 45 additional codes with an available collection. The 133 distinct card links exactly matched that set. 117 were hidden. Chromium rendered the live application through a same-origin read relay with one guest consent, inspected at 1330 px and resized to 390 px. The final check excluded the long-lived listing event stream. Earlier API-only attempts found the same Brunei result, but the first browser launcher lacked its binary and the next relay blocked while waiting for the event stream to finish. Neither was used to claim rendered visibility.

The unfiltered API reported BN zero with no available collection. The homepage hid BN. Signed-out detail `/api/jobs/134846` returned HTTP 404, request `ec002a5b-cae8-40a4`. The public referral link survived. The CSV records returned counts, collection names, card membership, domestic flags and 615 board entries including repeated routes. It does not verify every external site or grant permission to import. Publisher owns the dated coverage baseline.

## Branch integration

[PR #293](https://github.com/CodeDiggs/jobboard/pull/293) incorporated #287 and #281 through the two-parent merge `a1e07939`. Git's local merge tree matched the GitHub tree. Relative to #281 only the importer and two test files changed before this evidence package. The complete integrated backend suite passed 383 of 384, with the same optional pinned-model skip. Publisher [confirmed no concurrent importer edit](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7687076066). No production effect is attributed to #293 before an authorized window, a verified live build and observed subsequent imports.
