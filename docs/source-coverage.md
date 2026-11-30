# Vacancy sources and permissions

Reviewed November 30, 2026 for the CodeDiggs International Job Board. An entry in the catalogue identifies a publisher. Imported jobs carry the publisher, reuse terms and an original listing or an official search reference. Each source covers a different part of its market.

## Sources enabled on the public board

| Source | Inventory imported | Publication basis |
| --- | --- | --- |
| Japan National Personnel Authority | The ministry vacancy tables on its national recruitment page, including full-time, fixed-term and part-time calls. Japanese titles and original agency links are preserved. Prefectures and closing times come from the notice. | [National recruitment page](https://www.jinji.go.jp/saiyo/saiyo/sonota/koubo_joho.html) · [Authority terms](https://www.jinji.go.jp/shinsei/notice.html) · [Public Data License 1.0](https://www.digital.go.jp/resources/open_data/public_data_license_v1.0) |
| USAJOBS | All pages in OPM’s overlapping opening/closing-date window. Import currently accepting announcements, excluding custom-only announcements and records marked with rights restrictions. Overseas duty stations and eligibility are preserved. | [HistoricJoa API](https://developer.usajobs.gov/api-reference/get-api-historicjoa) · [OPM public-data terms](https://developer.usajobs.gov/guides/terms-of-service) |
| Jobs NYC | External NYC government postings in the DCAS weekly export, deduplicated by job ID. Applicants can search the city site by that ID. | [Jobs NYC Postings](https://data.cityofnewyork.us/City-Government/Jobs-NYC-Postings/kpav-sd4t) · [NYC Open Data policies](https://cityofnewyork.github.io/opendatatsm/publicpolicies.html) |
| Sweden, Platsbanken | The national JobStream snapshot, filtered to Swedish workplaces. Ads can appear nationally without a county. | [Arbetsförmedlingen JobStream, CC0](https://data.arbetsformedlingen.se/dataservice/jobstream/) |
| Czechia, Labour Office | All three approved publication modes in the MPSV national export, including EU recruitment and anonymous employers. Occupation, reference, hourly or monthly pay and expiry are used. Employer, contact and address fields are excluded. | [Official dataset and distribution rights](https://data.gov.cz/dataset?iri=https://data.gov.cz/zdroj/datov%C3%A9-sady/00551023/adb4b3fb85cd2e96ee508e4e5a78b567) · [Publication modes](https://data.mpsv.cz/od/soubory/ciselniky/zverejnovat-vpm.json) · [Pay units](https://data.mpsv.cz/od/soubory/ciselniky/typy-mzdy.json) · [Official vacancy search](https://up.gov.cz/volna-mista-v-cr) |
| Latvia, NVA | All pages of the agency’s published public-sector vacancies dataset. Includes reference, pay and application deadline. | [National open-data catalogue, CC0](https://data.gov.lv/dati/eng/dataset/vakances) |
| France, Choisir le service public | The latest weekly civil-service file. Only confirmed vacant positions within their publication dates and with identifiable department or territory are included. Overseas territories appear under their own locations. The listing credit carries the file’s date. | [DGAFP dataset and Licence Ouverte 2.0](https://www.data.gouv.fr/datasets/les-offres-diffusees-sur-choisir-le-service-public) |
| TaiwanJobs | Currently eligible jobs in the Ministry of Labor’s published extract of up to 1,000 rows. The source supplies the official vacancy URL. The extract covers part of the full portal. | [Workforce Development Agency dataset and licence](https://data.gov.tw/en/datasets/44062) |

Country totals count distinct postings per country, including alternative workplaces. A single job can appear in multiple country totals. Counts describe postings, not headcount. The same employer can advertise through more than one publisher. For a current audit run the following commands from `backend/` against the same database as the web service.

```sh
python -m flask --app app:create_app refresh-jobs all-open
python -m flask --app app:create_app source-coverage
```

The public directory and the coverage report include all 249 ISO countries and territories, plus Kosovo under the user-assigned code XK. Each market has a page even when it has zero listings. Readers can search by name, common aliases or code, or filter to markets with jobs. Local board links on an empty country page open the publisher's own site. Regions come from known workplaces and the board’s existing regional navigation. Country counts include a posting once per market even when the primary and secondary workplaces use different spellings. [Country code conventions](https://op.europa.eu/en/web/eu-vocabularies/countries-and-territories)

The report identifies configured domestic sources, overseas workplace listings, candidate publishers and missing sources. Use `source-coverage --country US` or substitute another code or name. Multi-country candidates include markets in Indeed's country selector, named Careerjet recruiting markets and the EURES network. The Careerjet list omits its ambiguous “Virgin Islands” label. Employer posting markets and the availability of a partner feed can differ. Country setup and source discovery do not activate collection. [Indeed markets](https://www.indeed.com/countries) · [Careerjet markets](https://www.careerjet.com/recruiter/hire-abroad) · [EURES network](https://eures.europa.eu/employers/advertise-job_en)

### Japan launch review

Japan’s Ministry of Health, Labour and Welfare describes a separate advance notification for certain recruitment-information services that collect and use information about job seekers. Its examples include member registration and email addresses. The Render launch configuration lets seekers follow Japanese publisher links without logging in and pauses sales and résumé applications for direct Japanese employer listings. The wider board supports registered applicants and résumé sharing. Before a public Japan rollout, confirm whether the rule applies to this U.S.-operated service and its account flow. The National Personnel Authority licence covers reuse of its vacancy notices. [Ministry guidance](https://www.mhlw.go.jp/stf/seisakunitsuite/bunya/boshuujouhouteikyou.html) · [Ministry examples](https://www.mhlw.go.jp/content/001250176.pdf)

## Boards awaiting agreements

The contact register lists the responsible entity, contact route, market scope, decision needed and outreach status for every source awaiting authorization or review. [Publisher permission contacts](permission-contacts.md)

| Board | Route |
| --- | --- |
| Indeed, United States | Its Trusted Media Network offers approved industry-specific job sites a tailored feed. Ask whether this international, general-interest site qualifies and which U.S. listings, delivery format and display terms apply. Use the approved feed or integration. [Media Partnership team](https://www.indeed.com/partners/network) · [U.S. terms](https://www.indeed.com/legal?hl=en_US) |
| U.S. National Labor Exchange | NASWA describes daily multisector listings shared with vetted syndication partners. Ask for partnership eligibility and a U.S. feed. [NLx Job Feed](https://www.naswa.org/national-labor-exchange/nlx-services-and-tools) |
| Indeed, Japan | Indeed PLUS provides a publisher plugin for approved partners and a selected inventory. A plugin approval covers the uses described in its agreement. [Publisher documentation](https://docs.indeed.com/indeed-plus/publisher-js-plugin) |
| GaijinPot and Jobs in Japan | GaijinPot has a dedicated HTML parser. Jobs in Japan can use the shared partner importer if it approves and supplies a compatible inventory. Collect only through the method and scope in the written grant. [GaijinPot](https://jobs.gaijinpot.com/en/terms-of-use) · [Jobs in Japan](https://jobsinjapan.com/terms-and-conditions/) |
| JREC-IN, doda and Mynavi | Pursue approved Japanese distribution arrangements. JREC-IN partner feeds may be limited to positions whose employers opted in. [JREC-IN](https://jrecin.jst.go.jp/html/app/seek/html/userguide/offer02/index.html) · [doda](https://doda.jp/DodaFront/Html/html/kiyaku/001.html) · [Mynavi](https://tenshoku.mynavi.jp/rules/member/) |
| LinkedIn and ZipRecruiter | Obtain a specific publisher agreement. ZipRecruiter advertises job backfill through JobBoard.io. Existing-site access and format need confirmation. [LinkedIn terms](https://www.linkedin.com/legal/crawling-terms) · [ZipRecruiter program](https://www.ziprecruiter.com/jobboard.io) |
| Canada Job Bank, Job Market Finland and France Travail | Partner onboarding or API access and publication rights need confirmation. [Canada](https://www.jobbank.gc.ca/network) · [Finland](https://tyomarkkinatori.fi/en/instructions-and-support/interfaces/interfaces-for-job-postings) · [France](https://www.data.gouv.fr/dataservices/api-offres-demploi) |
| Hong Kong Civil Service | The JSON adapter is implemented against the official dictionary. The portal permits reuse subject to conditions including indemnity. The owner must agree to those terms before collection. [Data dictionary](https://www.csb.gov.hk/datagovhk/gov-vacancies/gov-job-vacancies-data-dictionary-en.pdf) · [Terms](https://data.gov.hk/en/terms-and-conditions) |
| ReliefWeb | The read-API adapter supports an approved app name and expressly authorized originating publishers. Obtain permission for the fields, markets and distribution channels being used. [Jobs API](https://apidoc.reliefweb.int/read/resources/jobs/) · [Terms](https://reliefweb.int/terms-and-conditions) |
| Hello Work, Norway NAV, Adzuna and Himalayas | The standard Hello Work agreement limits distribution to eligible users. NAV has partner and immediate withdrawal obligations. Adzuna commercial use needs a licence and prescribed presentation. Himalayas restricts downstream feeds. These integrations stay blocked on this public export under the reviewed terms. New terms or a different display method require review. [Hello Work operator manual](https://www.hellowork.mhlw.go.jp/doc/kyuujin_dounyuu_manual_pri202508.pdf) · [NAV](https://arbeidsplassen.nav.no/vilkar-api) · [Adzuna](https://developer.adzuna.com/docs/terms_of_service) · [Himalayas](https://himalayas.app/terms) |

The machine-readable catalogue also tracks Monster, CareerBuilder, Glassdoor, Dice, Rikunabi NEXT, TopCV in Vietnam, Reed in the UK, SEEK and Germany’s Jobsuche. Brazil’s SINE, Colombia’s Servicio Público de Empleo, Nigeria’s NELEX and Kenya’s NEAIMS are identified public services whose vacancy redistribution rights still need verification. Their job endpoints are disabled. [Source catalogue](../backend/data/listing_sources.json)

## Permission request for Indeed’s Media Partnership team

> Hello Indeed Media Partnership team,
>
> I’m John Giles at CodeDiggs LLC. We operate an international job-board project that organizes vacancies by country and region and directs job seekers to the original application page. We would like to display eligible U.S. jobs through the Indeed Trusted Media Network. Does a general-interest international board with a U.S. section qualify?
>
> Could you share the eligibility requirements, available U.S. inventory, integration format, attribution and tracking requirements, charges or revenue terms, and update and removal deadlines? Our site currently uses a public JSON listings API. Please specify separately whether we may collect and cache the feed, display it on our site, and include approved fields in that API. If the offer covers website display only, we can evaluate your hosted or display-only option.
>
> We will wait for written authorization and integration instructions before collecting any Indeed listings.
>
> John Giles, CodeDiggs LLC

For another publisher, identify its inventory and requested countries in the opening paragraph. Ask who can authorize reuse of employer-submitted content, which fields and links are approved, whether records may be retained after withdrawal, and the allowed frequency of requests.

## Activating an approved adapter

1. Retain the provider’s written agreement privately. Check the granted markets, data fields, permitted collection route, rate limits, attribution, tracking, removal timing and storage rights against the implementation. A display-only arrangement needs its own approved presentation outside the public export. Address any provider-specific requirements before activation.
2. Set `JOBBOARD_SOURCE_GRANTS` to a private JSON file outside the repository. Each source entry needs a `reference`, `method`, ISO country codes in `markets`, and `scopes` covering `automated_collection`, `local_storage`, `commercial_public_display` and `public_api_distribution`. The agreement’s `fields` list must cover the basic posting fields `id`, `title`, `country`, `region`, `locations`, `apply_url` and `expires_at`. Add only the employer, pay, visa or description fields the agreement allows. The importer omits every other field. Use `valid_through` for the last authorized UTC date. An explicit `"*"` market means worldwide permission. Optional `credit` sets the publisher's display wording.
3. For `snapshot`, supply an absolute `snapshot_file` path and the publisher's IANA `timezone` for date-only deadlines. The input is a complete schema.org `ItemList` with `numberOfItems` and `itemListElement`. Each `JobPosting` has a stable `identifier`, `title`, HTTPS `url` and `jobLocation`. If the publisher supplies a different schema, adapt it against the approved sample before use.
4. For `sitemap`, supply the specifically approved `sitemap_url`, same-site `listing_prefix` ending in `/`, and positive `request_interval_seconds`. The importer accepts a complete job-only XML URL set and one schema.org JobPosting per job page. GaijinPot’s dedicated `html` adapter also observes robots directives and the agreed request interval. For the `api` method, Hong Kong has a dedicated export adapter and ReliefWeb requires `RELIEFWEB_APPNAME` and a grant `publisher_ids` list.
5. Run `refresh-jobs SOURCE`. A new or changed grant requires a successful import under that grant before listings become visible. Removing or expiring a grant hides its records from future directory, listing, detail and export requests. Stored records remain in the database for reconciliation. Agreements that require erasure or faster withdrawal need those operations in place before activation.

No permission requests are sent by the application. Failed or incomplete transfers retain the previous complete source snapshot. Expiry times, where supplied, continue to work between imports.
