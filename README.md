# CodeDiggs International Job Board

Browse listings by country, filter Sweden by county or Japan by prefecture, and open the original listing from a job seeker account. Flask serves stored listings from SQLite. React and Vite render the country directory and job details.

## Local development

1. From the repository root, install the backend dependencies in a Python 3.12 virtual environment with `python -m pip install -r requirements.txt`.
2. On a fresh checkout, set `DATABASE_URL=sqlite:///listings.db` in the environment for both the web server and the refresh command. This stores live data in the ignored `backend/instance/listings.db`. Existing installations can keep their current database and accounts. The historical default is `backend/instance/jobboard.db`.
3. From `backend/`, run `python app.py`. The first startup adds the tables for imported jobs.
4. From `jobboard-frontend/`, run `npm ci` and `npm run dev`. Vite forwards `/api` and `/health` to Flask on port 5000.

For a production build, run `npm run build` in the frontend directory. Serve the API on the same origin or set `VITE_API_URL` to the Flask origin at build time and include the frontend origin in Flask’s comma-separated `CORS_ORIGINS`. Set a stable `JWT_SECRET_KEY` for sessions across server restarts and workers. To use another SQLite file, set `DATABASE_URL`.

## Listing refresh

Run the refresh from `backend/`, with the same `DATABASE_URL` as the web service.

- **Sweden · Platsbanken.** Run `python -m flask --app app:create_app refresh-jobs platsbanken`. It downloads Arbetsförmedlingen’s complete JobStream snapshot, selects active ads whose primary workplace is in Sweden, and links to the original Swedish ad. Ads without a named county appear in the national results. The feed is available under CC0 and requires no API key. [Official data and terms](https://data.arbetsformedlingen.se/dataservice/jobstream/) · [JobStream API](https://jobstream.api.jobtechdev.se/)
- **Japan · GaijinPot.** With publication rights for this source, run `python -m flask --app app:create_app refresh-jobs gaijinpot`. The original HTML capture is an offline test fixture.

Refreshes finish downloading before updating the database. A successful refresh preserves listing IDs, reopens returning ads, and retires ads missing from that source. A failed transfer leaves the previous publication available. The website reads stored results in pages of 100 and loads full descriptions when opened. Indeed and JapanJobs have no live importer.

## Verification

From `backend/`, run `python -m unittest discover -s tests -v`. From `jobboard-frontend/`, run `npm run lint` and `npm run build`.
