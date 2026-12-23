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
