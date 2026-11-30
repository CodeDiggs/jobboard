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

## Configure payments

1. Set the HTTPS frontend origin in `PUBLIC_APP_URL`. Configure the server with the Stripe secret key in `STRIPE_SECRET_KEY` and the endpoint signing secret in `STRIPE_WEBHOOK_SECRET`. Start with Stripe test-mode credentials.
2. Register the public **backend** URL ending in `/api/billing/webhook` for `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.expired`, `charge.refunded`, and `charge.dispute.created`. Use the signing secret for this specific endpoint and mode.
3. In test mode, create a draft, pay by test card, and verify the placement, start date, and expiry in the employer account. Test a full refund and verify the placement disappears. Use the matching live credentials and endpoint when the merchant account is ready to sell.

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

The root `render.yaml` defines one Oregon web service with 512 MB RAM and a 5 GB persistent disk. The service builds the React frontend and serves it alongside Flask via Gunicorn. The browser and API share one HTTPS origin. `/health` checks that the listings database can be read. The production database, including accounts and encrypted résumés, lives at `/var/data/jobboard.db`. Render generates separate persistent signing and résumé encryption keys on the first sync. Keep these stable for the lifetime of the data.

After the service starts, it refreshes the eight open feeds on that same instance. It starts with Japan and the US, keeps each successful snapshot for 24 hours, and checks hourly for feeds due for another attempt. Collection errors preserve the previous inventory. A restart uses the timestamps on disk. The publisher permission register still governs all other sources.

The production Blueprint enables `JOBBOARD_JAPAN_PUBLISHER_APPLICATIONS_ONLY`. Applicants can open original Japanese listings without signing in. Japan employer listing drafts are available while direct listing checkout and direct applications for those jobs are paused. Standalone sponsor banners can still link to external sites. Revisit this setting when the filing review is resolved. [Publisher permission contacts](permission-contacts.md) · [Japan launch review](source-coverage.md#japan-launch-review)

### Activate Stripe on the hosted service

1. Open the live Render service's HTTPS URL. In Stripe Workbench, add an event destination on that origin at `/api/billing/webhook`. Select the five events listed under **Configure payments** above. Choose events from your own account.
2. In Render, enter `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` on the service's **Environment** page and deploy the saved changes. Both values must belong to the same Stripe account and mode. Use the Render-generated `RENDER_EXTERNAL_URL` for checkout returns or set `PUBLIC_APP_URL` to the verified custom HTTPS origin. The Blueprint leaves the merchant keys in Render.
3. Check that `/api/plans` reports `checkout_ready` and that **For employers** offers checkout for an eligible draft. Complete the Stripe test-mode purchase, verify delivery and refund in the dashboard, then switch both secrets to the live configuration when ready. The board accepts drafts and runs its house banners while the merchant connection is pending.

[Stripe event destinations](https://docs.stripe.com/webhooks) · [Render persistent disks](https://render.com/docs/disks)
