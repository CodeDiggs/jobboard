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

## Reading languages and job translations

On a first visit, the board selects a supported reading language from the visitor’s approximate country. The hosting edge supplies a country code. The board uses Babel’s CLDR territory data and the browser’s language preferences to choose among local languages. When the country is unknown or has no supported local language, the board uses a supported browser language, with English as the fallback. Changing the country of the job search keeps the same reading language.

The language menu shows the automatic selection and all ten supported languages. Choosing a language saves it in a first-party cookie shared with the standalone publisher pages. Choosing Automatic clears the saved preference. The interface includes English, Czech, German, Spanish, French, Malay, Vietnamese, Japanese, Simplified Chinese and Traditional Chinese. Country search accepts localized names, familiar Vietnamese names and ISO codes. Vietnamese names can be entered without accent marks.

The board translates the visible listings into the saved reading language, then translates the remaining fields when a reader opens a job. Each card and detail view lets the reader see the source text. Source language comes from the published text or a language explicitly declared by the publisher. Reviewed wording covers occupational titles, licence categories, structured pay, publisher references, and the eligibility, appointment, schedule and deadline fields in supported USAJOBS announcements. These translations preserve published amounts, identifiers and dates. In Vietnamese, pay imported from numeric columns uses Vietnamese separators and retains the original currency and pay period. Cards show “Reviewed wording” when every visible field uses reviewed wording, with a separate label for machine translation. Each language can receive a reviewed title or passage independently. A source-specific correction applies only while the publisher supplies the wording that was reviewed. Where the employer uses a word in its own special sense, the correction also requires the same employer. Free-text translation checks the order of numbers, protected codes, repeated output and explicit refusals of visa sponsorship before displaying a result. Recognized employer sentences about work permits, citizenship, relocation and visa sponsorship have exact translations. Long descriptions are translated passage by passage. When a passage fails the checks, readers still see the translated title, pay and successful passages. The status names any fields that contain original wording. Where a publisher supplies only a title and a link, the detail view points the reader to the publisher’s notice.

Job titles can combine a reviewed occupation with a grade, working hours or contract terms. The translator recognizes those parts across employers and preserves them when the publisher changes their order or punctuation. It also recognizes contract and hours labels in descriptions, including exact percentages. When a title clearly separates an unfamiliar occupation from known terms, the server or an installed browser model can translate just the occupation. The card identifies machine translations and flags any occupation still shown in its original language. Regression tests use previously unseen combinations and occupations in which words such as “temporary” form part of the occupation itself.

The Flask service runs local neural translation by default. It downloads pinned Mozilla release models from the public model repository, verifies each file against `backend/data/translation_models.json` and reuses the local files. The first request for a language pair can take longer. The server loads one model at a time in a short-lived process and keeps a bounded cache of translated fields. Readers can use the feature without a translation account or a model download on their phone. [Mozilla models and MPL 2.0 licence](https://github.com/mozilla/translations) · [fxtranslate](https://pypi.org/project/fxtranslate/) · [fastText language identification and licence](https://fasttext.cc/docs/en/language-identification.html)

`JOBBOARD_TRANSLATION_MODEL_DIR` can point to a private model cache directory. The default is the system temporary directory under `ijoboard-translation-v1`, with a 384 MiB model budget. `JOBBOARD_LOCAL_TRANSLATIONS=false` disables local inference. A configured `AZURE_TRANSLATOR_KEY` enables Azure as the preferred provider for free text. Regional and multi-service resources also need `AZURE_TRANSLATOR_REGION`. Store both on the Flask service. [Azure Translator authentication](https://learn.microsoft.com/azure/ai-services/translator/text-translation/reference/authentication)

Pay, visa codes, dates, contact details and application links matter to applicants. Local inference rejects outputs that change protected numbers or codes. An installed browser model can translate the remaining original passages independently. When neither service resolves a passage, the reader sees its original text and can switch the entire listing back to the publisher’s wording. The Polish collection stays HTML-only. Get on Board supplies its ads in their original wording, and the AjiraPlex widget controls the listings it displays. [Publisher terms and coverage](docs/source-coverage.md)

To check a snapshot locally, run `python backend/scripts/audit_listing_languages.py native.json.gz leforem.ndjson.gz review.csv.gz` after downloading the canonical JSON from `/api/jobs` and the NDJSON from `/api/collections/leforem/download`. The resulting CSV identifies each listing and fingerprints its original display fields. Each language column lists the fields that still need a linguistic review. A cell marked `reviewed` means every populated field matched reviewed wording or an exact monetary amount and passed the fact checks. A description can qualify when each individual passage has reviewed wording in that language. Website-only collections retain their separate publisher display rules.

The recruitment terminology distinguishes official U.S. hiring categories and European licence classes. Employer notices resolve ambiguities such as Gummersbach’s sewer maintenance position and the two grades of ICMR’s Young Professional roles. [USAJOBS eligibility](https://usajobshelp.opm.gov/hc/en-us/articles/52853851630483-What-jobs-am-I-eligible-to-apply-for) · [EU driving licences](https://europa.eu/youreurope/citizens/vehicles/driving-licence/get-driving-licence/index_en.htm) · [Gummersbach vacancy](https://karriere.nrw/stellenausschreibung/f8164434-7847-46dc-b4c2-9105b9d4aaaa) · [ICMR announcement](https://www.icmr.gov.in/icmrobject/uploads/Recruitment/1796104018_advertisementforypiandypii.pdf) · [UK classroom cover duties](https://teaching-vacancies.service.gov.uk/jobs/cover-supervisor-reading-girls-school) · [Czech road transport occupations](https://apl2.czso.cz/iSMS/klaspol.jsp?ciselid=1180741&kodcis=5709&kodklas=80149) · [Veterankraft’s terminology](https://veterankraft.se/jobba-som-pensionar/faq)

After building the frontend, run `python -m playwright install chromium` with the backend dependencies installed, then `python jobboard-frontend/tests/reading_language.py` from the repo root. The browser regression uses local fixtures and makes no paid translation requests.
