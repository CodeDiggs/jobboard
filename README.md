# CodeDiggs International Job Board

Browse all 249 ISO countries and territories plus Kosovo, search by country name or code, or show only locations with current listings. Country, region and page selections have shareable URLs such as `/?country=VN` and `/?country=JP&region=JP-13`. Regional filters use stored workplaces and Japan's prefecture directory. Flask serves stored listings from SQLite. React and Vite render the directory and job details.

## Local development

1. From the repository root, install the backend dependencies in a Python 3.12 virtual environment with `python -m pip install -r requirements.txt`.
2. On a fresh checkout, set `DATABASE_URL=sqlite:///listings.db` in the environment for both the web server and the refresh command. This stores live data in the ignored `backend/instance/listings.db`. Existing installations can keep their current database and accounts. The historical default is `backend/instance/jobboard.db`.
3. From `backend/`, run `python app.py`. The first startup adds the tables for imported jobs.
4. From `jobboard-frontend/`, run `npm ci` and `npm run dev`. Vite forwards `/api` and `/health` to Flask on port 5000.

For a production build, run `npm run build` in the frontend directory. Serve the API on the same origin or set `VITE_API_URL` to the Flask origin at build time and include the frontend origin in Flask’s comma-separated `CORS_ORIGINS`. Set a stable `JWT_SECRET_KEY` for sessions across server restarts and workers. To use another SQLite file, set `DATABASE_URL`.

## Listing refresh

Run the refresh from `backend/`, with the same `DATABASE_URL` as the web service.

Run `python -m flask --app app:create_app refresh-jobs all-open` to update every reviewed open source. Supply a source name such as `jinji`, `usajobs` or `platsbanken` to refresh a single inventory. Run `python -m flask --app app:create_app source-coverage` for country-by-country source status and current counts.

Imports stage the full inventory before they update the database. A successful publication preserves listing IDs and retires missing ads. Jobs with multiple workplaces are searchable in each applicable country. The website reads stored results in pages of 100 and loads full descriptions on demand. The grant checks apply to collection, country counts, job details and JSON exports.

The source guide records published terms and the inventory each feed supplies. The permission register tracks publisher contacts, the rights to request and outreach status. [Source coverage](docs/source-coverage.md) · [Publisher permission contacts](docs/permission-contacts.md)

## Verification

From `backend/`, run `python -m unittest discover -s tests -v`. From `jobboard-frontend/`, run `npm run lint` and `npm run build`.
