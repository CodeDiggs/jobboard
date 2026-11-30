# CodeDiggs International Job Board

Browse all 249 ISO countries and territories plus Kosovo, search by country name or code, or show only locations with current listings. Country, region and page selections have shareable URLs such as `/?country=VN` and `/?country=JP&region=JP-13`. Regional filters use stored workplaces and Japan's prefecture directory. Flask serves stored listings from SQLite. React and Vite render the directory and job details.

## Local development

1. From the repository root, install the backend dependencies in a Python 3.12 virtual environment with `python -m pip install -r requirements.txt`.
2. Use the same `DATABASE_URL` for the server and the refresh command. An explicit database URL keeps its existing jobs and accounts. With no override, the first startup copies the historical SQLite database into `backend/instance/jobboard-private.db` for private writes. Keep active databases outside version control.
3. From `backend/`, run `python app.py`. The first startup adds the tables for listings, accounts, and paid placements.
4. From `jobboard-frontend/`, run `npm ci` and `npm run dev`. Vite forwards `/api` and `/health` to Flask on port 5000.

For a production build, run `npm run build` in the frontend directory. Serve the API on the same origin or set `VITE_API_URL` to the Flask origin at build time and include the frontend origin in Flask’s comma-separated `CORS_ORIGINS`. Set a stable `JWT_SECRET_KEY` for sessions across server restarts and workers. To use another SQLite file, set `DATABASE_URL`.

## Employer listings, advertising, and applicants

Open `/?view=employer` for pricing and placements, or `/?view=account` to manage an account. Active paid banners take priority in their market. The CodeDiggs sites rotate in available space. Applicants can share a private PDF when applying to a directly posted job. [Payments, advertising, and applicant accounts](docs/marketplace.md)

## Render hosting

The root `render.yaml` configures one always-on Render web service for `ijoboard.com`. Its 5 GB disk holds the job catalog, accounts, encrypted résumés and employer drafts. The service refreshes approved job feeds. Imported listings link to the original publisher. [Hosting and Stripe setup](docs/marketplace.md#render-deployment)

## Listing refresh

Run the refresh from `backend/`, with the same `DATABASE_URL` as the web service.

Run `python -m flask --app app:create_app refresh-jobs all-open` to update every reviewed open source. Supply a source name such as `jinji`, `usajobs` or `platsbanken` to refresh a single inventory. Run `python -m flask --app app:create_app source-coverage` for country-by-country source status and current counts.

Imports stage the full inventory before they update the database. A successful publication preserves listing IDs and retires missing ads. Jobs with multiple workplaces are searchable in each applicable country. The website reads stored results in pages of 100 and loads full descriptions on demand. The grant checks apply to collection, country counts, job details and JSON exports.

On Render the async web worker broadcasts catalogue versions at `/api/listing-events`. Open pages reload public data after a change and check `/api/listing-version` every 15 seconds if streaming is unavailable. Source collection runs independently of browser connections. Sweden’s JobStream cursor advances only after a complete window is committed. Its full inventory still reconciles every six hours. Belgium's separate Le Forem collection is available at `/api/collections/leforem` and `/api/collections/leforem/download`.

The source guide records published terms and the inventory each feed supplies. The permission register tracks publisher contacts, the rights to request and outreach status. [Source coverage](docs/source-coverage.md) · [Publisher permission contacts](docs/permission-contacts.md)

## Verification

From `backend/`, run `python -m unittest discover -s tests -v`. From `jobboard-frontend/`, run `npm run lint` and `npm run build`.
