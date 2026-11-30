# CodeDiggs International Job Board

Browse listings by country, narrow Japan to a prefecture, and open the original application from a job seeker account. Flask serves stored listings from SQLite. React and Vite render the country directory and job details.

## Local development

1. From the repository root, install the backend dependencies in a Python 3.12 virtual environment with `python -m pip install -r requirements.txt`.
2. From `backend/`, run `python app.py`. The default database is `backend/instance/jobboard.db`. The first startup adds tables for imported jobs alongside existing local jobs and accounts.
3. From `jobboard-frontend/`, run `npm ci` and `npm run dev`. Vite forwards `/api` and `/health` to Flask on port 5000.

For a production build, run `npm run build` in the frontend directory. Serve the API on the same origin or set `VITE_API_URL` to the Flask origin at build time and include the frontend origin in Flask’s comma-separated `CORS_ORIGINS`. Set a stable `JWT_SECRET_KEY` for sessions across server restarts and workers. To use another SQLite file, set `DATABASE_URL`.

## Listing refresh

With publication rights for GaijinPot, run `python -m flask --app app:create_app refresh-jobs gaijinpot` from `backend/`. A successful full fetch updates existing listings, reopens returning listings, and retires entries absent from that source. A failed or incomplete fetch preserves the previous publication. Browsing reads the database immediately. Indeed and JapanJobs have no live importer. The original HTML capture is an offline test fixture.

## Verification

From `backend/`, run `python -m unittest discover -s tests -v`. From `jobboard-frontend/`, run `npm run lint` and `npm run build`.
