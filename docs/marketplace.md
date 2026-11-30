# Employer listings, advertising, and applicant accounts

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
