# Site reliability · 2026-12-23

Stream `jobboard-site-reliability` · Branch `operations/site-reliability` · Main `92cfaf87`

## Deployment downtime analysis · IJB-SRE-0189

Three cutovers were measured from Render logs (read by the coordinator session) and, for the last two, by polling `/health` from this environment.

| Phase | Dec 22 env save | #311 (Dec 23) | #251 (Dec 23) |
|---|---:|---:|---:|
| SIGTERM → old master down | 1.5 s | 1.8 s | 1.6 s |
| Old master down → new start command | 31.0 s | 31.4 s | 36.2 s |
| Start command → gunicorn listening | 4.3 s | 5.6 s | 3.7 s |
| Listening → Render "live" | 2.2 s | 1.4 s | 5.1 s |
| Last 502 after "live" | — | 2.4 s | 2.7 s |
| Client-observed 502 run | not measured | ≥38.5 s | ≥48 s |

**Cause.** The service has a persistent disk. Render's documentation says: "Adding a disk to a service prevents zero-downtime deploys" and "Render stops the existing instance before bringing up the new instance" (https://render.com/docs/disks). About 31–36 s of each outage is this platform swap, which the app cannot shorten. Application boot is 4–6 s. Graceful shutdown is under 2 s.

**What lives on the disk** (`/var/data`): the SQLite catalogue, accounts, billing and applications database; the public translation cache; and the Le Forem collection store. The Le Forem store sits next to the database file. On a non-SQLite database, `utils/forem.py` falls back to `instance_path`, which is ephemeral on Render.

**Billing exposure.** Stripe retries webhook deliveries that fail (https://docs.stripe.com/webhooks/process-undelivered-events), so a 502 webhook is delayed, not lost. A checkout started during the window fails visibly and the employer must retry. Neither the #311 nor the #251 window saw any webhook or checkout traffic.

### Options

| # | Option | Downtime effect | Cost | Main risk | Needs |
|---|---|---|---|---|---|
| 1 | Release at quiet hours, batch releases, no ad-hoc Render env saves | Same 40–50 s, fewer users affected | $0 | Relies on discipline | Process only |
| 2 | Frontend retries idempotent GETs on 502/503/504 for up to ~60 s with a "reconnecting" notice. Never auto-retry checkout POSTs. | Hides the window for people already on the site. A fresh page load still fails. | $0 | Retry storms if unbounded; must not replay writes | Code release through the queue |
| 3 | Cloudflare (already in front) serves a branded "updating, retrying" page with `Retry-After` on origin 502/503, via a Worker or custom error page | Visitors see a clear notice instead of Render's error page | $0 within Workers free limits, otherwise from $5/month. Custom error page plan pricing NOT VERIFIED. | Edge logic must never cache private or agreement-gated responses | John's Cloudflare access |
| 4 | Trim app boot (imports, start-up work) | At most about 5 s saved | $0 | Low value | Code release |
| 5 | Move data off the disk to Render Postgres, then remove the disk. This enables zero-downtime deploys and more than one instance. | Removes the outage | About $19/month (0.5c-1g; the $6 0.1c-256mb plan is likely too small for about 147k vacancies). About $1.25/month disk saved. | Large migration: SQLite-specific paths (#304), Le Forem store and translation cache need new homes, overlapping old and new instances would run duplicate refresh loops (needs a single-writer lock), all restore rehearsals must be redone on Postgres | John's approval and spending; multi-week work |
| 6 | Run refresh loops in a separate Render background worker | None by itself | $7/month | Only possible after option 5 (a disk cannot be shared) | Option 5 first |

**Recommendation.** Adopt 1 now. Build 2 as the next small reliability change. Offer 3 to John if he wants a clearer visitor message. Treat 5 and 6 as a strategic decision for John, worth it only when traffic or revenue makes about $26/month and the migration risk worthwhile. No setting was changed and nothing was purchased.

## Detection gaps · IJB-SRE-0189

1. **Coverage loss** (47 markets vanished unnoticed): addressed by PR #312, a three-hourly coverage watch that fails on sharp drops in visible markets, per-collection markets or vacancies. Workflow only, no runtime change.
2. **Sources failing to refresh while old listings remain**: not visible from outside. Proposal: each refresh loop records its last success, consecutive failures and last error class in process memory, and a small `/health/sources` endpoint returns those aggregates (no URLs or secrets). The coverage watch then flags any source with no success for more than 24 h. This is an app change and will go through the release queue.

## Combined release rehearsal and memory · IJB-SRE-0192

Report: https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7980031735

- The remaining queue merges onto main `92cfaf87` with two small conflicts. The #313/#298 test-file conflict is resolved by keeping both sides. The #305 overlap with the #311 fix has since been resolved by Publisher (`3106c80`).
- On the combined tree `e1b8e70`: 443 backend tests OK, build OK, and 10 browser and rehearsal scripts passed. `faq_browser.py` also fails locally on #302's own head, which points to a local browser-version difference (NOT VERIFIED).
- Proposed batches: A is #298 + #313, B is #296 + #300 + #302, C is #305. #312 needs no restart. Use `[skip render]` on every merge except the last in a batch.
- Memory peaked at 416.5 MiB at December 20 11:02 UTC, about 6 days after the last restart. It starts at about 188 MiB after a restart and rises in steps during large imports. There were no out-of-memory lines. Monitor only.
- At December 22 17:56:11 UTC, `database is locked` delayed a Swedish publication. Whether this overlapped a checkout is NOT VERIFIED.

## December 22 database lock · IJB-SRE-0193

Render logs (read-only, read by the coordinator) cover December 22, 17:40–18:05 UTC. The only "database is locked" line between December 16 and 23 appeared at 17:56:11.815 UTC.

What was blocked: the Swedish change stream's own `UPDATE source_refresh`, which waited on the Platsbanken bulk publication. That publication ran from 17:56:00.57 to 17:56:14.18 and published 45,838 listings.

- No billing, placement, plan or account request arrived in the window.
- No 5xx responses and no "Storage is temporarily busy" responses.
- `/health` returned 200 throughout.

No user was affected. A checkout write landing during a publication of about 13.6 s could still wait up to the 10 s SQLite timeout and then receive the retryable 503 (the #293 finding). This remains a measurement gap, because no live checkout has been observed during a publication.

## Release group A runbook: #298, #313, #312 · IJB-SRE-0198

Prepared 2026-12-23 08:5x UTC while production served main `92cfaf87` (#251, process start 03:30:51 UTC). Not started: it needs John's own approval in the thread or on #160.

**Pinned heads.** Stop if any head moved, and redo the checks for that PR.

| PR | Branch | Head | Restart | Hosted checks |
|---|---|---|---|---|
| #312 coverage + freshness watches | `claude/project-thread-2s2k49` | `f4432dd` | none (workflows and scripts only) | visa green |
| #298 marketplace, billing, applicant accounts | `feat/paid-placements-and-applicant-accounts` | `b3647225` | yes | marketplace, translations, visa green |
| #313 90 s read retry | `claude/release-read-retry` | `9ad9c891` | yes | marketplace, translations, visa green |

There is no schema change in #298 or #313: `models.py` is unchanged, and #298 writes only to tables that already exist. The whole group causes one runtime replacement, which means about 40 to 50 s of 502s on the disk service.

### Before
1. Confirm John approved this group.
2. Post a claim on #160 naming the window, the three heads and "one replacement at the end".
3. Make sure no other replacement is running. In Render, the latest deploy must be `live` and there must be no pending environment save. The coordinator checks this.
4. Baseline:
   - `curl -s https://ijoboard.com/health` and note `uptime_seconds`.
   - `python3 -B backend/scripts/check_billing_release.py --expect live` must exit 0, showing live, ready, and 29/59/99/49.
   - Run `backend/scripts/check_market_coverage.py` and note visible and vacancies. At 08:52 UTC these were 124 visible and 146,295 vacancies.
5. Ask the coordinator for Render logs from the last 15 minutes: any `POST /api/placements/*/checkout` or `POST /api/billing/webhook`. If a checkout is in flight, wait for it to finish.

### Merge order
Every merge except the last carries `[skip render]` in the commit message, so Render ignores it.
1. **#312.** Merge commit, message `Merge #312 coverage and source freshness watches [skip render]`.
2. **#298.** Merge commit (keeps the Marketplace branch history), message `... (#298) [skip render]`. Confirm Render recorded `commit_ignored` and did not deploy. If Render deploys anyway, go to "After" now and treat #313 as a separate release.
3. **Bring #313 up to date.** On `claude/release-read-retry`, `git fetch origin main && git merge --no-edit origin/main`. The only conflict is the tail of `jobboard-frontend/tests/marketplace_checkout.py`. Resolve it by keeping both:
   - in the `if __name__ == "__main__":` block, keep all of main's `run_browser_case(...)` lines, then add `run_browser_case(exercise_applicant_reads_during_replacement)`;
   - keep all of main's `print(...)` lines, then add #313's line `print("Passed applicant résumé and application reads recovering after a 45-second replacement with no writes.")`;
   - drop #313's three older print lines, which main's lines replace.

   Then run `npm --prefix jobboard-frontend run build` and `python jobboard-frontend/tests/marketplace_checkout.py` (all cases must pass). Push with a normal merge commit and wait for the hosted marketplace, translations and visa checks to go green. This was rehearsed on Dec 23 05:52Z and 07:51Z: the combined tree passed 445 and then 454 backend tests, and the browser suites passed.
4. **#313.** Merge commit with no skip tag. This is the single deploy.

### During the replacement
Poll `/health` every 2 s from the moment of the merge until three consecutive 200s with a new `uptime_seconds`. Record the first and last 502. The expected outage is about 40 to 50 s.

### After
1. The coordinator confirms in Render that the live deploy commit is the #313 merge and its status is `live`.
2. Run `check_billing_release.py --expect live`: exit 0 with the same four prices.
3. Run `check_release_recovery.py` (one synthetic agreement, then public reads).
4. Run `check_market_coverage.py`: visible within 5 and vacancies within 20% of the baseline.
5. The coordinator scans Render for 5xx responses in the 15 minutes after `live`. Anything other than the cutover 502s blocks closing.
6. Check that the hosted visa smoke run on the merge passed. If it failed only on cutover 502s, re-run it once.
7. Post the results to #160 with the provenance fields. Put any outage numbers on #177 and any billing differences on #199. Then return the window.

### Rollback
These triggers apply within 2 hours: any check above fails, checkout or portal readiness turns false, the webhook route stops advertising POST, or there is a new 5xx pattern.
1. **Preferred, if John approves:** in the Render dashboard, roll back to deploy `dep-dclk05u7bikc73b476fg` (`92cfaf87`). That is one more replacement (about 45 s). Main is left unchanged, so the next merge redeploys the new code. Pause merges until it is fixed.
2. **Code rollback:** on main, revert the #313 merge and then the #298 merge (`git revert -m 1 <merge>`) in one push with no skip tag. That is one replacement. #312 can stay, because it doesn't touch the runtime.
3. Because there is no schema change, rows written by #298 stay readable by `92cfaf87`. Do not delete any rows during a rollback.
4. Never make a real payment or refund to test a rollback. Use the synthetic checks only.

## Release group B runbook: #296, #300, #302, #314 · IJB-SRE-0199

Prepared on 2026-12-23 from about 09:53 to 10:04 UTC. Group B starts only after group A has been released, checked and its window returned, and only with John's own approval. Production was still serving `92cfaf87` (uptime 22,926 s at 09:52:58Z). The billing check passed (live, ready, 29/59/99/49). Coverage at 09:53Z: 124 of 250 markets visible, 146,608 vacancies.

**Grouping.**
- B is #296 + #300 + #302 + #314, with one restart.
- #315 is stacked on #296, so it stays out of B and goes in its own later window. Translation asked for this. It merges cleanly after #296.
- C is #305 + #304.

**Pinned heads.** Stop if a head moves, and redo the checks.

| PR | Head | Hosted checks | Status |
|---|---|---|---|
| #296 translation corroboration | `47656714` | translations, visa, multilingual-syntax green. **guest, source and exact-eeas red.** | ready |
| #300 visa guidance | `b4349ffb` | translations, visa green | ready |
| #302 FAQ | `f2cbf024` | translations, visa, faq, marketplace green | draft |
| #314 source freshness | `f2664554` | freshness, translations, visa green | draft |

**What must be true before starting**
1. Group A is live and checked. Write down its Render deploy ID here as the rollback target.
2. **#296's red checks** are live audits against production listings, and those fixture listings have since left the board (IJB-TR-0173). The code checks are green. Either Translation replaces the fixtures and the checks go green, or John accepts the three red live audits in writing for this release.
3. **#302:** the FAQ thread applies its staged patch (`ijb-faq-0027-topic-link-template.patch`, rev. IJB-FAQ-0030) to the branch. The hosted `faq` check on the pinned Chromium must pass on the new head. John has approved the opening; the impersonation question stays out. Then the PR is marked ready.
4. #314 is marked ready.
5. Post a claim on #160 with the window, the pinned heads and "one replacement at the end". No other replacement or environment save may be pending. Run the same baseline as group A (health, billing check, coverage, any checkout or webhook in the last 15 minutes).

**Rehearsal: group A, then B, without #309.** Order: main `92cfaf87` + #312 + #298 + #313 (with the known test-tail fix) + #296 + #300 + #302 + #314, then #315.
- #296, #300, #302, #314 and #315 all merge clean. Tree `8e5246b`.
- 461 backend tests OK (1 skipped). Build OK.
- Browser suites pass: account_appearance, hanoi_campaign, marketplace_checkout, marketplace_consent, marketplace_placements, reading_language and vacancy_links.
- faq_browser passes with the staged FAQ patch (Chromium 158 locally).

**If #309 lands in #298 before group A, the rehearsal changes.** #309 is at `d4147f82`, opening browsing and gating apply links. On the full tree (all twelve PRs) I found the following:

| Where | What happens | Fix |
|---|---|---|
| Group A, #313 update | `ApplicantAccount.tsx` conflicts | Keep #309's `getHandoffs` read and add `gatewayReadDelay` to both reads: `useResource(getApplications, identity, undefined, gatewayReadDelay)` and `useResource(getHandoffs, identity, undefined, gatewayReadDelay)`. `getHandoffs` is a GET, so it is safe to retry. |
| Group B, #302 | `App.tsx` footer conflicts | Keep #309's `{!user && <span>…accept the Terms of Use…</span>}` line, then #302's nav with the `/faq` link first. |
| Group B, #302 | `test_faq.test_public_read_only_and_agreement_unchanged` fails: `/boards/visas` returns 200, not 303 | The FAQ thread updates the test to the open-browsing rule. |
| #315 | Nine `i18n/messages/*.json` files conflict | Both sides only append keys. A key-level union gave 620 keys in each file with no clashes. Don't hand-edit. |
| Group C, #305 | `listing_sources.json` conflicts | Merge per key. Keep #305's source changes and #309's `apply_gate` fields. Then ask Publisher and Marketplace whether the new `spainexterior` and `eeasdelegations` sources should carry `apply_gate`. Today they would keep open links, unlike the EEAS entries they replace. |
| Group C, #305 | `test_partner_availability.test_botswana_collection_needs_a_current_local_result` expects 428 and gets 200 | Publisher updates the test. |
| Group C, #304 | `test_render_hosting.test_large_country_pages_match_existing_cards_and_skip_filtered_searches` expects 428 and gets 200 | Reliability updates its test after #309 lands. |

With those three test updates outstanding, the twelve-PR tree ran 496 tests with 3 failures, all caused by the gate change, and the build passed.

**Merge order.** Use merge commits. Every merge except the last carries `[skip render]`.
1. #300 `[skip render]`.
2. #314 `[skip render]`.
3. #302 `[skip render]`.
4. #296 is the deploy.

Confirm that Render recorded `commit_ignored` after steps 1–3.

**During the replacement:** poll `/health` every 2 s, as for group A.

**After**
1. The coordinator confirms the Render deploy commit is the #296 merge and the status is `live`.
2. Billing check with `--expect live` exits 0. Run `check_release_recovery.py` and `check_market_coverage.py` (within 5 visible and 20% of vacancies).
3. Check the new parts:
   - `GET /health/sources` returns `status` and `checked` > 0. Expect some stale entries straight after the restart until the refresh loops run; recheck after 2 hours.
   - `GET /faq` returns 200 in English and one other language.
   - The Iceland page on the visa directory renders.
   - A translated Swedish or EEAS title from #296's fixtures shows the corroborated territory.
4. The coordinator scans for 5xx in the 15 minutes after `live`. Run the hosted visa smoke on the merge; re-run it once only if it failed on cutover 502s.
5. Post the provenance report on #160, with any outage on #177. Then return the window.

**Rollback** (triggers as for group A):
- With John's approval, use a Render rollback to the group A deploy ID recorded above.
- Or revert the four merges in reverse order (#296, #302, #314, #300) in one push. That is one replacement.
- No group B PR changes the schema. #296 changes only translation logic and its caches, so after a rollback, stale translations are regenerated by the old code. Delete no data.
