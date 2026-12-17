# Site reliability · December 17, 2026

[Coordinator](https://github.com/CodeDiggs/jobboard/issues/160) · [Billing](https://github.com/CodeDiggs/jobboard/issues/199) · [Availability](https://github.com/CodeDiggs/jobboard/issues/177) · [Register](site-reliability-provenance.jsonl#L169)

## Succession and public checks · IJB-SRE-0169–0170

[The prior return](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7720954295) stands. [#293](https://github.com/CodeDiggs/jobboard/pull/293) merged once as `65f4b7e1`. The [recovery job](https://github.com/CodeDiggs/jobboard/actions/runs/49445450802/job/152205307192) recorded three readiness rounds and ten successful comparisons. Count the [single 502](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7720948047) once. The [four Swedish publication intervals](site-reliability-2026-12-16.md#natural-swedish-publications--ijb-sre-0155) ranged from 10.038 to 11.794 seconds. No concurrent live checkout was measured. Leave #177 open.

At about 08:35–08:36 ICT a signed-out Vietnamese session showed the four published offers. The public API and employer page agreed on Standard, Featured and Spotlight at USD 29, 59 and 99 for 30 days, and Sponsor at USD 49 for 7 days. Health was ok, preview was disabled and live checkout and portal flags were true. Sweden showed 41,590 in the directory and on both result pages, with 25 cards on each. Full card text did not repeat across those pages. The sample did not measure server time or verify stable IDs. [Coordinator 0109](https://github.com/CodeDiggs/jobboard/blob/4d87ce55c36b157b8c270d84efee9558c0d78f63/docs/project-coordination.md#L1396) reports the same live revision after #307. Direct Render workspace selection was pending at this check.

## Billing customer recovery · IJB-SRE-0171–0172

**Keep a restored copy isolated while any billing link is unresolved.** A recovered purchase can have a correct placement and an unavailable billing history. [Marketplace handoff](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7791970699) · [Checkout customer write](https://github.com/CodeDiggs/jobboard/blob/61c807cab6599ac6bebcc8a31e865f2ac3efce0e/backend/utils/placement_billing.py#L69-L89) · [Portal lookup](https://github.com/CodeDiggs/jobboard/blob/61c807cab6599ac6bebcc8a31e865f2ac3efce0e/backend/utils/employer_billing.py#L17-L33)

For each offer the [rehearsal](site-reliability/rehearse_billing_customer_restore.py) took two SQLite backups while a simulated first checkout was in progress. Signed fixture events progressed through pending, paid and refunded states. Duplicate notifications and a late failure or success exercised idempotency. Payment times were fixed across replays to isolate the customer link. The experiment blocked outbound connections.

| Copy | Durable data at backup | Portal responses across 4 offers × 3 phases per revision |
| --- | --- | --- |
| Original | Completed checkout handoff | 12 × 200 |
| Earlier | Customer reference only, provider response pending | 12 × 409, no portal request sent |
| Later | Customer ID saved, session response pending | 12 × 200 |

Both [#293 source](https://github.com/CodeDiggs/jobboard/commit/65f4b7e1ac0d1d66ce57a7aa7514fa01e5d2460d) and [#298 candidate](https://github.com/CodeDiggs/jobboard/commit/61c807cab6599ac6bebcc8a31e865f2ac3efce0e) showed this pattern. A seeker received 403. Each order had one payment marker after settlement. Cards and banners followed the plan and disappeared on reversal. The candidate’s [checker](https://github.com/CodeDiggs/jobboard/blob/61c807cab6599ac6bebcc8a31e865f2ac3efce0e/backend/scripts/check_marketplace_restore.py) with both optional checks returned zero flags for all 24 pairs. The additional customer comparison flagged all 12 early pairs and none of the 12 later pairs. The older source lacks those optional checks. Its pending phase was excluded from the comparisons. No production restore or actual customer incident was observed.

On the candidate, 49 local Marketplace tests passed, including the combined pending order, withdrawal, retained résumé, refund and replay test. The separate [12 display comparisons](site-reliability/rehearse_paid_listing_restore.py) passed as well. Use the explicit content and pending options when available. The default comparison alone misses several display changes.

### Reproduce with disposable data

Use Python 3.12 and the dependencies of the target revision. Set `TARGET` to its local checkout and run from the Reliability checkout. The rehearsal creates temporary fixtures and accepts no database path.

```sh
PYTHONPATH="$TARGET/backend:$TARGET/backend/tests" python3 -B docs/site-reliability/rehearse_billing_customer_restore.py
```

### Compare offline copies

1. Obtain two separate, closed SQLite backups at a common cutoff. Use the backup API and keep journals with their original databases. A missing journal from a raw copy can hide committed data. Never detach or remove sidecars to make a check pass.
2. Run the Marketplace checks on the isolated snapshots, including pending and paid content on the tested candidate. Separately run the [customer check](site-reliability/check_billing_customers.py) below. It prints aggregate counts only.
3. Ask Marketplace to match each unresolved employer, mode, durable reference, customer and checkout attempt to independent merchant evidence. Include earlier card-only records in manual review. Preserve the original references. Do not open new customer or checkout sessions to fill gaps.
4. Verify withdrawn and retained application access on throwaway copies. Check actual cards, details and banners alongside stored orders, original payment events and reversals. Reconcile privately before returning access.

```sh
python3 -B docs/site-reliability/check_billing_customers.py --reference "$REFERENCE" --candidate "$CANDIDATE"
```

Exit 0 means this comparison found no flags. Exit 1 requires review. Exit 2 means the inputs could not be compared safely. Counts can overlap and must not be summed as affected employers. Identical wrong links in two copies can escape comparison. Legacy purchases might legitimately lack a link. This tool cannot verify the provider, settle an order, certify an entire backup or authorize reopening. Local CLI checks covered 18 cases including matching incomplete copies, mode and ownership changes, input integrity, hard links and sidecars.

## Visa monitoring review · IJB-SRE-0173

The [separate proposal](https://github.com/CodeDiggs/jobboard/pull/300#issuecomment-7790750863) applied over `1be1c820`. The patch digest matched and all 47 offline tests passed. Additional controls used an injected fetch function with no network. For 401 and 403 separately, seed a failed row on host A, advance two days and keep another page on A due. With no edit, both runs skipped A. When the failed source ID was reassigned to host B, a success there replaced the only record of the refusal. The other page on A became eligible at the next run 300 seconds later. A simulated 503 on B triggered recomputation and made that page eligible in the same run, earlier than initially expected.

Retain access decisions by origin independently of the current source result, or preserve the old refusal and require a new ID for a move. Recheck both outcomes across restarts before later adoption. No external authority was queried. This review leaves the ten Irish manual holds and #300 scope intact.

## Branch reconciliation · IJB-SRE-0174

Main `2cc35964` added only two coordination documents relative to the fork point of this draft. Both main versions were retained. No application files changed in this cycle. The existing guest workflow is requested once to sample the deployed site. Its single synthetic agreement is separate from the earlier signed-out browser checks. No release claimed. [Growth #251](https://github.com/CodeDiggs/jobboard/pull/251) retains the next preflight under billing priority. [#304](https://github.com/CodeDiggs/jobboard/pull/304) stays in draft outside the queue.
