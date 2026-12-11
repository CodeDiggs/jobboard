# Employer listings, advertising, and applicant accounts

On December 11, 2026 the hosted board completed a private Stripe sandbox purchase, invoice, portal visit and full refund. [Dated transaction and retry evidence](#hosted-stripe-purchase-and-refund-on-december-11-2026)

## Offers

One-time purchases in USD start when the board confirms a paid Stripe Checkout Session. The employer dashboard at `/?view=employer` is also the advertiser dashboard.

| Offer | Introductory price | Term | Placement |
| --- | ---: | ---: | --- |
| Standard | $29 | 30 days | A direct job listing with applicant management |
| Featured | $59 | 30 days | A direct listing labeled as sponsored above standard results in the same search |
| Spotlight | $99 | 30 days | A featured listing and a banner opening its job details |
| Sponsor banner | $49 | 7 days | A text banner with an HTTPS destination and an optional country audience |

Worldwide directory visitors see all current paid banners in rotation. Country pages show worldwide sponsors and placements for that country. The board fills unsold space with CodeDiggs, Truth Tables Lab, and SageStatus. Advertising uses local templates. Rotation has manual controls, pauses during interaction, and starts paused for visitors who prefer reduced motion.

Employers can save and edit drafts before checkout. Opening checkout locks the creative and purchase details. The saved terms and price carry through checkout. `JOBBOARD_STANDARD_CENTS`, `JOBBOARD_FEATURED_CENTS`, `JOBBOARD_SPOTLIGHT_CENTS`, and `JOBBOARD_SPONSOR_CENTS` override the defaults for future drafts. The upper and lower price limits are 99,999,999 and 50 cents.

## Stripe implementation plan

CodeDiggs sells its own ad space to employers and advertisers. The employer chooses a placement on the board and pays CodeDiggs through a server-created Stripe Checkout Session. Each order covers exactly one term from the offers above. Applicants use the board for free. Any future subscription would require separate renewal terms and employer enrollment.

Flask takes the amount from the saved placement and reconciles signed payment events against it. Stripe generates the paid invoice and hosts the employer's invoice history. A dedicated customer for each employer keeps purchases on this board together. Stripe metadata contains opaque billing or placement identifiers. Application and résumé data stays on the board. [Checkout](https://docs.stripe.com/checkout) · [Stripe Billing customer portal](https://docs.stripe.com/customer-management)

## Configure payments

1. Set the HTTPS frontend origin in `PUBLIC_APP_URL`. Configure the server with the Stripe secret key in `STRIPE_SECRET_KEY` and the endpoint signing secret in `STRIPE_WEBHOOK_SECRET`. Start with Stripe test-mode credentials.
2. Register the public **backend** URL ending in `/api/billing/webhook` for `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.async_payment_failed`, `checkout.session.expired`, `charge.refunded`, and `charge.dispute.created`. Use the signing secret for this specific endpoint and mode. For local testing, `stripe listen --forward-to localhost:5000/api/billing/webhook` supplies a separate signing secret.
3. From `backend/`, run `flask --app app setup-billing-portal` with the sandbox key in the environment. Set `STRIPE_BILLING_PORTAL_CONFIGURATION` to the returned configuration ID. The command reuses the board's invoice-history configuration. Repeat in live mode when ready to sell. New purchases use a dedicated Stripe Customer for each employer and mode.
4. Open an eligible draft in an employer account and complete checkout with a Stripe test card. Check **Invoice or receipt** on the placement and **Billing history** in the dashboard. A production server records sandbox purchases as **Test payment** and keeps them private. Development databases allow testing public placement ranking and expiry. Test full refunds and delayed settlement before switching to live credentials.

Stripe hosts checkout and supports eligible payment methods selected in the merchant Dashboard. Each purchase uses the saved USD price and duration. The board requests an itemized paid invoice after payment. The invoice and payment carry the internal placement ID for reconciliation. Stripe charges a separate fee for post-payment invoices in live mode. Earlier purchases with no invoice can open their Stripe receipt. The signed-in employer can also open Stripe Billing's customer portal for invoice history. [Paid invoices](https://docs.stripe.com/receipts#paid-invoice-receipts) · [US Checkout pricing](https://stripe.com/us/pricing) · [Customer portal](https://docs.stripe.com/customer-management/integrate-customer-portal)

A delayed payment keeps the draft locked until Stripe confirms settlement. A signed payment failure or checkout expiry unlocks the draft for another attempt. Closing the browser or returning to the site leaves Stripe's payment decision intact. The publishable key is unnecessary for this server-created, Stripe-hosted redirect.

A saved draft and a browser return from Checkout carry no publication rights. The server verifies the paid session, amount, USD currency, attempt, and placement identity. Delivery retries reuse the purchase and listing. Full refunds and opened disputes end the placement, including when the notification precedes fulfillment. Partial refunds preserve the placement. Employers can end a placement early. Closing a placement does not issue a refund. The dashboard retains the purchase record and submitted applications. [Stripe Checkout fulfillment](https://docs.stripe.com/checkout/fulfillment) · [Stripe webhook signatures](https://docs.stripe.com/webhooks/signature)

## Accounts and private documents

1. Choose **Job seeker** for free résumé storage and direct applications, or **Employer or advertiser** for placements. Under **Account recovery**, generate and save a one-time code. A password reset consumes the code and ends existing sessions. Logging out ends the current session.
2. Applicants can upload, replace, download, and delete their profile PDF. The limit is 5 MiB and 30 pages. The upload processor rebuilds the PDF pages, drops annotations and document-level actions, and rejects password-protected documents. Document bytes are encrypted in the private database.
3. Applying to a direct listing requires explicit consent to share the applicant’s name, email, and a résumé copy with that employer. The copy stays as submitted when the profile résumé changes. Withdrawing deletes the submitted copy and ends employer access through the board. Files already downloaded by an employer are outside the board’s control. Imported vacancies continue to use their publisher’s application path.

## Server storage and public launch

Use a durable database and set `JOBBOARD_ENV=production`, `JWT_SECRET_KEY`, and `RESUME_ENCRYPTION_KEY` on every worker. Generate a Fernet key with the installed Python library (`Fernet.generate_key()`) and save it in the hosting secret manager. Back up the encryption key separately from the database. Replacing the key without migrating existing ciphertext makes earlier documents unreadable. In development a private key is generated once in the ignored instance folder. Production document operations require an explicitly configured key.

Where the historical default SQLite database exists, the first unconfigured local start uses SQLite backup to copy it into the ignored `instance/jobboard-private.db`. Explicit database URLs keep the original data and add tables in place. If the deployment uses SQLite, mount its instance directory on persistent storage and use the same database for the web and refresh processes.

Japan’s existing launch review now also covers direct applications, résumé storage, and sharing with employers. The applicability of its recruitment-information notification to CodeDiggs is still open. [Japan launch review](source-coverage.md#japan-launch-review) · [Ministry guidance](https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/boshuujouhouteikyou.html)

## Render deployment

The root `render.yaml` configures the existing `codediggs-jobboard` Oregon web service with 0.5 CPU, 512 MB of memory and one 5 GB persistent disk. The web instance costs $7 per month and the disk costs $1.25 per month at current rates. React and Flask share one HTTPS origin. `/health` checks the database. Approved feeds populate the disk on startup. New editions and job changes continue importing while the site is closed. The hosted application sends public listing changes to open browsers. [Feed intervals and coverage](source-coverage.md) [Render pricing](https://render.com/pricing) · [Persistent disks](https://render.com/docs/disks)

The service keeps SQLite at `/var/data/jobboard.db` and uses two independent Render-generated secrets for sessions and résumé encryption. Back up these keys separately from the database. Keep the existing disk and secret values when redeploying. The optional free preview uses `JOBBOARD_PUBLIC_PREVIEW=true` and requires running `python -m utils.preview_catalog` from `backend/` in the build with that flag set. It accepts public searches only.

The primary custom domain is `ijoboard.com`. Render adds a `www` redirect when the root domain is registered. In Namecheap Advanced DNS, point the `@` A record to `216.24.57.1` and the `www` CNAME to `codediggs-jobboard.onrender.com`. Verify both names and their certificates in Render. [Render’s Namecheap guide](https://render.com/docs/configure-namecheap-dns)

The Blueprint enables `JOBBOARD_JAPAN_PUBLISHER_APPLICATIONS_ONLY`. Applicants can open original Japanese listings without signing in. Employers can draft direct listings for Japan. Direct listing checkout and direct applications for those jobs await the filing review. Standalone sponsor banners can still link to external sites. [Publisher permission contacts](permission-contacts.md) · [Japan launch review](source-coverage.md#japan-launch-review)

### Activate Stripe on the hosted service

1. Open the live Render service's HTTPS URL. In Stripe Workbench, add an event destination on that origin at `/api/billing/webhook`. Select the six events listed under **Configure payments** above. Choose events from your own account.
2. In Render, enter `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, and `STRIPE_BILLING_PORTAL_CONFIGURATION` on the service's **Environment** page and deploy the saved changes. Use values from the same Stripe account and mode. The Render-generated `RENDER_EXTERNAL_URL` supplies checkout returns, or set `PUBLIC_APP_URL` to the verified custom HTTPS origin. Store replacement secrets directly in the hosting environment. [Stripe key management](https://docs.stripe.com/keys-best-practices)
3. Check that `/api/plans` reports `checkout_ready` and that **For employers** offers checkout for an eligible draft. Complete the Stripe test-mode purchase, verify delivery and refund in the dashboard, then switch both secrets to the live configuration when ready. The board accepts drafts and runs its house banners while the merchant connection is pending.

[Stripe event destinations](https://docs.stripe.com/webhooks) · [Render persistent disks](https://render.com/docs/disks)

## Verification on December 11, 2026

The Marketplace, Accounts & Billing worker maintains the permanent branch `feat/paid-placements-and-applicant-accounts` and the [dated provenance register](marketplace-provenance.jsonl). Times below are UTC. [Coordinator proposal](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7572477488) · [Pickup following John Giles’s assignment](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7604978833) · [First results on #160](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607320746)

### Résumé access

The browser and Flask API used two synthetic job seekers, two employers and two active direct listings in a temporary SQLite database. Only the listing eligibility was seeded. Registration, consent, PDF processing, download and withdrawal used the board’s normal routes.

| Step | Job seeker A | Employer A | Employer B |
| --- | --- | --- | --- |
| Upload first profile PDF | Can download the profile file | Empty applicant list, employer profile download returns 403 | Employer profile download returns 403 |
| Check consent and replace the PDF before submitting | Must agree again to share the new file | Applicant list stays empty | Can read its own independently submitted application |
| Submit with fresh consent | Application appears in My account | Receives name, email and the agreed two-page PDF | Cannot open A’s roster or download the copy, including from B’s own listing |
| Replace the profile after submission | Has the new three-page profile PDF | Submitted copy remains byte-for-byte identical | Its own applicant’s copy remains accessible |
| Withdraw | Keeps the current profile PDF | Applicant list becomes empty and the previous download returns 404 | Its own applicant and copy remain available |

On baseline `44da2d2`, subsequently reproduced on `754b70b`, the checkbox remained checked after an in-form replacement. Candidate `3977b44` binds consent to the selected version, user and job. A replacement requires a fresh check. The test also compares the bytes before and after a later profile change. Files an employer already downloaded remain outside the board’s control. [Browser regression](https://github.com/CodeDiggs/jobboard/blob/3977b444b063b76b35808a91810bde5191411684/jobboard-frontend/tests/marketplace_consent.py) · [Candidate](https://github.com/CodeDiggs/jobboard/commit/3977b444b063b76b35808a91810bde5191411684)

**Hosted profile check, 00:15–00:16.** On release `b242a5a` a synthetic seeker uploaded and downloaded one-page and two-page PDFs in sequence. The employer could not use the profile download, and its private draft had zero applicants. The test removed the last profile PDF and confirmed its download returned 404. Full submission and withdrawal were exercised on the isolated direct listings. [Render deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdbk6eq1p3s73c672s0)

### Employer checkout

On `b242a5a`, after the ordinary visitor agreement, the production plans API returned `checkout_ready=false`, `checkout_mode=null`, `billing_portal_ready=false` and `public_preview=false`. At 00:21, Chromium displayed the real signed-in employer dashboard for an eligible US Standard draft. **Edit draft** and **Save changes** were enabled. **Open checkout** was disabled. The invoice and billing-history controls were absent. The API saved and edited the draft, returned 503 for checkout and the portal, and returned 404 for its unpaid payment document. The same private draft saved in Japan with the direct-listing hold and was returned to the US for the UI check. [Plans](https://ijoboard.com/api/plans) · [Employer dashboard](https://ijoboard.com/?view=employer)

The Render service’s direct environment inventory omitted `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` and `STRIPE_BILLING_PORTAL_CONFIGURATION`. The inventory excludes environment groups. A fresh provider transaction requires a working Stripe sandbox connection, a signing secret for this endpoint and a same-mode portal configuration. Credential values, billing settings and prices were untouched.

| Payment evidence | Result |
| --- | --- |
| Local Flask/SQLite tests with a simulated Stripe provider | Two opens reused one test Checkout Session. Six concurrent deliveries for a $29 Standard order produced one payment record, one employer placement and one direct job. Only the owner could obtain its invoice/receipt and portal destinations. In the production-mode fixture a paid test order stayed private, then reversed on a full-refund event. The Japan hold and imported publisher Apply route also passed. [Marketplace tests](https://github.com/CodeDiggs/jobboard/blob/3977b444b063b76b35808a91810bde5191411684/backend/tests/test_marketplace.py) |
| Previous Stripe sandbox transaction | PR #8 records the $29 purchase, retry, actual invoice, employer portal and full test refund. [PR #8](https://github.com/CodeDiggs/jobboard/pull/8) |
| Current hosted provider transaction | Blocked by hosted readiness. Today’s evidence covers the actual draft experience and a local payment simulation. No new Stripe invoice, portal session, charge or refund was created. |

### Release verification at 02:19 UTC

[PR #196](https://github.com/CodeDiggs/jobboard/pull/196) merged at `c6e9274b2476d589dd124b2cdc17034a68bc3968`. Marketplace, Translation and Visa CI passed. Checkout logs show that CI tested the candidate on top of the reliability release `1f0e434`. The merged Git tree matched the tested tree. On that merged revision the full local backend suite completed 329 tests with one skip. [Marketplace CI log](https://github.com/CodeDiggs/jobboard/actions/runs/48696509886/job/149684955247) · [Translation CI](https://github.com/CodeDiggs/jobboard/actions/runs/48696509873) · [Visa CI](https://github.com/CodeDiggs/jobboard/actions/runs/48696509631)

Render marked the release live at 02:18:43 UTC. At 02:19:10 the public HTTPS origin served the new JavaScript and the same CSS as the tested build, both byte-for-byte. Chromium ran those downloaded assets against the merged Flask application in a disposable database with the two independent employers. The old deployed bundle had retained the checked box in the same harness. The new one cleared consent, passed the complete access and withdrawal journey, and left the other employer’s applicant available. [Render deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdlqa60tbcc73d79fi0) · [Test source on the deployed revision](https://github.com/CodeDiggs/jobboard/blob/c6e9274b2476d589dd124b2cdc17034a68bc3968/jobboard-frontend/tests/marketplace_consent.py)

| Public asset fetched | Production revision | SHA-256 | Observed result with isolated accounts |
| --- | --- | --- | --- |
| `index-DU6pE86M.js` at 02:15:12 | `1f0e434` | `35f535edab055d9d33438954637dd7b56934f78f1bc593a73e61cb98c73bc073` | Checkbox stayed checked after replacement |
| `index-ysGe4S2m.js` at 02:19:10 | `c6e9274` | `2d013174eda430f58113b5a22246d7cfa0d7ed64455e2d69cf85215e99550e8b` | Fresh consent required and two-employer lifecycle passed |
| `index-pOC9uX8f.css` at both checks | Both releases | `c2df931384dc2ff85fe0dc45a828c7d400765a42e8650c9bdf8d71a2fd8e4430` | Stylesheet matched at both checks |

The production plans endpoint still returned `false / null / false` for checkout readiness, mode and portal readiness at 02:19:10. The open coordinator item is a working **test-mode** merchant connection for the deployed backend and its invoice-history portal. A fresh Stripe-hosted purchase, invoice, portal session and full test refund can then be checked with a private placement. The original signed-in draft observations remain in the [first report](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607320746).

### Employer dashboard and private document recovery

On December 11, Reliability requested a marketplace check on two isolated app instances sharing a disposable database. John directed the coordinator to continue handling Stripe setup. Marketplace took the dashboard and recovery checks on its existing branch, starting at `3589216`. The runtime code on the website at pickup was `64c788e`. [Reliability handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607863361) · [Marketplace pickup](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7607912193) · [Merchant owner action](https://github.com/CodeDiggs/jobboard/issues/199)

Two Chromium sessions represented the applicant and the hiring employer. A second employer had a separate listing and a consenting applicant. The hiring employer’s Applicants panel was empty before submission. After submission, **Refresh** displayed the agreed name, email and PDF. The download matched the submitted profile bytes. Replacing the profile PDF preserved that submitted copy. After withdrawal, the board immediately returned an empty roster and 404 for the old PDF. On the previous dashboard, clicking the obsolete download still left the contact details on screen. The fix refreshes the roster when the download returns 404, clearing the name, email and button. The open panel detects a withdrawal when it refreshes or attempts the old download. An employer may still possess a file downloaded while consent was active. [Dashboard fix and test](https://github.com/CodeDiggs/jobboard/pull/208)

The previous behavior reproduced on the local `3589216` build and on JavaScript fetched at 02:50:46 UTC from ijoboard.com release `64c788e`. The public bundle `index-ysGe4S2m.js` had SHA-256 `2d013174eda430f58113b5a22246d7cfa0d7ed64455e2d69cf85215e99550e8b`. Both browser runs used disposable accounts and listings. The fixed local build passed on candidate `2912b3f`. The full backend suite ran 331 tests with one skip. [Previous deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdm19e0tbcc73d7ivag) · [Candidate browser test](https://github.com/CodeDiggs/jobboard/blob/2912b3ff5d1e1a2b8a0f685f8451fa468adc2e8b/jobboard-frontend/tests/marketplace_consent.py)

#### Two-instance storage and restore rehearsal

Two independent Flask processes on `2912b3f` had separate working directories, one disposable PostgreSQL 16.2 database, psycopg 3.3.10 and shared synthetic signing and document keys. Two employers and two seekers went through the agreement and account routes. The fixture supplied two active direct listings. The applicants used the normal upload, submit and withdraw routes. Two logical backups were restored into separate, empty databases and read back through newly started app processes. [Storage regression](https://github.com/CodeDiggs/jobboard/blob/2912b3ff5d1e1a2b8a0f685f8451fa468adc2e8b/jobboard-frontend/tests/marketplace_storage.py) · [Earlier Reliability rehearsal](https://github.com/CodeDiggs/jobboard/issues/177#issuecomment-7607859158)

| Operation | Observed result with the synthetic documents |
| --- | --- |
| Upload on one instance, read on the other | The seeker could read the profile. The employer’s profile route returned 403 and its applicant list was empty before submission. |
| Submit, then replace the profile | The hiring employer received the original PDF bytes from both instances. The seeker received the replacement. The database held encrypted documents that decrypted to their respective bytes. Each employer could download only its own applicant’s copy. |
| Withdraw on one instance | Both instances removed the application from the employer’s list and returned 404 for the old attachment. The other employer could still read its own PDF. Stopping one instance preserved the result and the seeker’s replacement on the other. |
| Restore the backup taken **after** withdrawal | The original employer still received 404. The seeker’s replacement and the other employer’s valid file both matched the expected bytes. A different synthetic document key produced 503 for both surviving PDFs. |
| Restore the backup taken **before** withdrawal | The original employer could list the earlier application and read the earlier submitted PDF again. Employer isolation still held. |

For a proposed recovery or rollback to an older snapshot, Reliability and Marketplace need to account for withdrawals committed after that snapshot before reopening employer access. This rehearsal used disposable infrastructure and synthetic files. Production restore and cutover remain open. [Marketplace handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7608106716)

The first GitHub run repeated the recovery checks on PostgreSQL 16.16 on Ubuntu, including the older snapshot restoring access and the later snapshot preserving withdrawal. All 15 marketplace API tests and the two-session Chromium regression passed there. [CI job with version and results](https://github.com/CodeDiggs/jobboard/actions/runs/48701566447/job/149702179568)

Translation release `a6c551a` then went live at 02:55:41 UTC. At 02:56:36 its public JavaScript reproduced the same stale row, with the same SHA-256. Marketplace merged that release into its permanent branch at `15f2d90`. The combined backend run completed 332 tests with one skip. [Translation deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdmbneq1p3s738e9kqg) · [Combined candidate](https://github.com/CodeDiggs/jobboard/commit/15f2d90218915c28f58cc0416f655c7e85be2c4a)

#### Released dashboard verification at 03:00 UTC

[PR #208](https://github.com/CodeDiggs/jobboard/pull/208) merged as `57268e36310c7260387de8eba4860879832e30e5` at 02:58:39 UTC. The merged tree matched the one checked by the Marketplace, Translation and Visa workflows. Render marked the release live at 02:59:56. The production plans entry point checked at 03:00:30 still reported `checkout_ready=false`, `checkout_mode=null` and `billing_portal_ready=false`. The eligible-draft behavior is recorded under [Employer checkout](#employer-checkout). The coordinator owns merchant configuration in #199. [Marketplace CI](https://github.com/CodeDiggs/jobboard/actions/runs/48701994461/job/149703620504) · [Translation CI](https://github.com/CodeDiggs/jobboard/actions/runs/48701994479) · [Visa CI](https://github.com/CodeDiggs/jobboard/actions/runs/48701994769) · [Render deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdmdo3bc2fs73bb1400) · [Reliability timing handoff](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7608213105)

The JavaScript fetched directly from ijoboard.com was `index-DSBpu3p3.js`, SHA-256 `745ef83edb2cf109b7f67f07f31dcb67c978cbbd82bc833d7c4b2801abfb9cbe`. That file and the stylesheet matched the tested build byte for byte. With these served assets and the merged Flask application, two Chromium sessions and two disposable employer listings passed the complete journey. The withdrawn file returned 404, the open panel removed the contact details and download button on that response, and the second employer retained access to its own applicant. The synthetic direct applications existed only in the isolated database. [Test at the released commit](https://github.com/CodeDiggs/jobboard/blob/57268e36310c7260387de8eba4860879832e30e5/jobboard-frontend/tests/marketplace_consent.py)

### Hosted Stripe purchase and refund on December 11, 2026

A private USD 29 Standard purchase completed on ijoboard.com, generated a paid invoice, appeared in the employer’s billing history and reversed on a full sandbox refund. The board was running `a60acced84fa0c57adac53b8aa530124187c6d76` from the 04:03:28 UTC configuration deploy. The coordinator completed the merchant configuration under John’s direction. Reliability checked the release. Marketplace made and verified this purchase. It is separate from the coordinator’s unpaid expiration and PR #8’s earlier sandbox run. [Configuration handoff](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7609420164) · [Deployment](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdnbel9fdbs73a8c2vg) · [Marketplace result](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7610590474) · [Earlier provider run](https://github.com/CodeDiggs/jobboard/pull/8)

| UTC | What the employer or provider did | Verified result |
| --- | --- | --- |
| 04:49:07 | Loaded the hosted plans and employer page. | The API reported `checkout_ready=true`, `checkout_mode=test`, `billing_portal_ready=true` and `public_preview=false`. The public employer page displayed the test-mode notice. Standard was USD 29 for 30 days. |
| 04:52:10–11 | The authenticated employer requested checkout twice on one eligible US draft through the same route the dashboard uses. | Both responses returned the identical test Checkout Session. The owner had one pending placement with no public job. Render request IDs `e100dd98-17c8-4705` and `99ba140f-5fc6-427d`. |
| 04:57:09–10 | Paid using Stripe’s public test card on its hosted **Sandbox** checkout. | Stripe issued one charge for USD 29. The signed `checkout.session.completed` event ending `indExUME` reached Render at 04:57:10.198, HTTP 200 in 19 ms, request `2bed0e61-c0c3-4fc1`. The owner saw one `test_paid` placement with no public job ID. |
| 04:57:58 | The owner requested the invoice and portal. | Both board requests returned 200, IDs `b2dce26a-5dcd-4fcf` and `d3424d02-8a09-4c43`. Stripe displayed **Invoice paid** and **$29.00**, with invoice and receipt downloads. Portal **History** showed one paid USD 29 Standard invoice for that customer. |
| 05:00:07–08 | Refunded the full USD 29 against the same test payment. | Stripe reported a successful refund. The signed `charge.refunded` event ending `1FjbaGzD` reached Render at 05:00:08.681, HTTP 200 in 14 ms, request `6d10aa81-1494-4343`. The owner subsequently saw `reversed`. |
| 05:02:15 | Asked Stripe to resend the original completion event to this board after the refund. | Stripe returned the original event ID. Render accepted the retry, HTTP 200 in 6 ms, request `958973be-700e-4799`. The placement stayed reversed. Stripe reported one session, charge, invoice and refund. The board recorded one payment and zero public jobs for the fixture. |

The earlier private draft’s disposable login was unavailable, so Marketplace used a fresh synthetic employer and a single new draft. The hosted purchase used the board’s authenticated employer API and Stripe’s interactive checkout, invoice and portal pages. The signed-in dashboard buttons were checked separately in Chromium with the actual JavaScript fetched from ijoboard.com at 05:06:09. Against an isolated Flask database and provider fixture, that bundle disabled checkout without configuration, enabled it for an eligible test-mode draft, reused the session on retry, opened both billing destinations and displayed the refunded state. Its SHA-256 was `745ef83edb2cf109b7f67f07f31dcb67c978cbbd82bc833d7c4b2801abfb9cbe`. [Dashboard regression](https://github.com/CodeDiggs/jobboard/blob/92ae782fd82cd50883762966ec4695c079c368c5/jobboard-frontend/tests/marketplace_checkout.py) · [Reliability’s independent request checks](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7610468807)

The coordinator owns the next live-configuration decision with John. The first genuine employer sale and the first bank payout are separate milestones. [Revenue coordination](https://github.com/CodeDiggs/jobboard/issues/199)

### Paid inventory and publisher Apply on December 11, 2026

The permanent Marketplace branch fast-forwarded from `4faed8cc` to `22f00a91`, the Visa release serving ijoboard.com from 05:18:46 UTC. The six-route billing check started at 05:18:56. The employer page and plans both returned 200. Plans request `74e7349f-dbde-4856` reported `checkout_ready=true`, `checkout_mode=test`, `billing_portal_ready=true` and `public_preview=false`. An earlier guest terms request received 502 during the worker replacement. [Render release](https://dashboard.render.com/web/srv-dc6t2n61egvs73f4lakg/deploys/dep-dcdoel0ae00c73ffv3lg) · [Reliability’s incident timing](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7610863184) · [Workboard update](https://github.com/CodeDiggs/jobboard/issues/160#issuecomment-7610907983)

| One-time employer purchase | Published price and term | Result in the isolated development catalog |
| --- | --- | --- |
| Standard | USD 29 for 30 days | The newest Canadian Standard job appeared below both paid priority listings. |
| Featured | USD 59 for 30 days | Its card carried the sponsored label and appeared above Standard. |
| Spotlight | USD 99 for 30 days | Its sponsored card also ranked above Standard. Its banner opened the matching job with the direct-application sign-in control. Ending the placement removed the card and banner. |
| Sponsor banner | USD 49 for 7 days | The directory included all three paid banners. Canada showed Spotlight and the worldwide sponsor. Japan showed the Japan sponsor and the worldwide sponsor. The US showed only the worldwide sponsor. The Japan ad opened its configured HTTPS destination and early closure removed it. |

The sponsor expiry check used the saved seven-day term. The API included the worldwide sponsor one second before the deadline and excluded it at the deadline. An open Chromium tab switched to house advertising when its clock crossed that deadline, even with its next inventory request unavailable. The same test verified that the employer could edit Standard, Featured and Spotlight drafts for Japan. All three checkout buttons were disabled, and the API returned 409 before contacting the simulated provider. The standalone Japan sponsor remained eligible. [Browser and catalog regression](https://github.com/CodeDiggs/jobboard/blob/d9649fef73d5e3c125e354323f4510cdd61c6c78/jobboard-frontend/tests/marketplace_placements.py)

In a separate disposable database with production settings, signed simulated test confirmations and repeat deliveries for all four plans produced four private `test_paid` records. Each had its purchased duration, a payment-document flag and no public job ID. Both banner queries were empty. Four simulated full refunds followed by the original confirmations left four reversed placements, four payment records and only the preexisting publisher fixture job. The hosted Standard transaction is recorded in the preceding section. On `22f00a91`, the full local backend suite ran 334 tests with one skip. [Production-configuration regression](https://github.com/CodeDiggs/jobboard/blob/d9649fef73d5e3c125e354323f4510cdd61c6c78/backend/tests/test_marketplace.py)

At 05:23:04, JavaScript `index-DSBpu3p3.js` fetched from ijoboard.com matched the tested build, SHA-256 `745ef83edb2cf109b7f67f07f31dcb67c978cbbd82bc833d7c4b2801abfb9cbe`. The released JavaScript and CSS passed the new inventory and employer-draft checks against the isolated database. On ijoboard.com itself, a signed-out visitor opened the Japanese and Curaçao cards in Vietnamese and saw **Ứng tuyển trên trang đăng tin gốc**. Each link matched its listing’s complete API destination. The check stopped at the displayed link.

| Deployed listing | Publisher destination shown to the visitor | Matching detail request, UTC |
| --- | --- | --- |
| Japan `172122`, National Personnel Authority | [Ministry of Defense recruitment](https://www.mod.go.jp/atla/saiyou_ninki_hijokin.html) | 05:25:18 · `914134f0-ce4e-417c` |
| Curaçao `142116`, Werken voor Nederland | [Objectmanager Curaçao](https://www.werkenvoornederland.nl/vacatures/objectmanager-curacao-RVB-2026-2720) | 05:25:20 · `e961b535-324b-47a2` |

At 05:28:10–12 the original synthetic Standard buyer signed back in on the new Render release. Its account still showed exactly one USD 29 placement, **reversed**, with a payment document and no public job ID (request `980d04aa-cc90-4bfc`). Its invoice route returned 200 and resolved to `invoice.stripe.com` (request `11556195-d0d0-4eb9`). The hosted plans still reported test mode (`5db53792-9879-43c6`). This was a readback of the earlier refunded purchase. [Original Stripe transaction and refund](https://github.com/CodeDiggs/jobboard/issues/199#issuecomment-7610590474)
