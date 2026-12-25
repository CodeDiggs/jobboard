import { useLocale } from "./i18n/locale";
import { pageTitle } from "./site";
import visaUI from "./i18n/visa_ui.json";
import faqLabels from "./i18n/faq_labels.json";
import { useEffect, useRef, useState } from "react";
import { getBelgianPage, getJobPage, getDirectory, getRegionGroups, getSearchPlaces, type Job, type Region } from "./api";
import { useAuth } from "./context/auth";
import AuthDialog, { type AuthMode } from "./components/AuthDialog";
import AccountAccess from "./components/AccountAccess";
import ThemeToggle from "./components/ThemeToggle";
import JobSearch from "./components/JobSearch";
import SearchPlaces from "./components/SearchPlaces";
import ApplicantAccount from "./components/ApplicantAccount";
import EmployerDesk from "./components/EmployerDesk";
import BelgianListings from "./components/BelgianListings";
import PolishListings from "./components/PolishListings";
import PublisherListings from "./components/PublisherListings";
import { publisherCollection } from "./data/publisherWidget";
import AjiraPlexListings from "./components/AjiraPlexListings";
import { getPolishPage } from "./data/polishListings";
import BannerSlot from "./components/BannerSlot";
import JobList from "./components/JobList";
import JobModal from "./components/JobModal";
import BrowseFilters from "./components/BrowseFilters";
import { benefitQuery, emptyFilters, inGeography, type BrowseFilters as Filters } from "./data/browseFilters";
import CountryDirectory from "./components/CountryDirectory";
import LeftNav from "./components/LeftNav";
import TopNav from "./components/TopNav";
import Modal from "./components/Modal";
import { browseHref, countryName, readBrowseLocation } from "./data/locations";
import { ListingUpdates, useListingUpdates } from "./hooks/useListingUpdates";
import { useResource } from "./hooks/useResource";
import { useBackendStatus } from "./hooks/useBackendStatus";

function Retry({ message, onRetry }: { message: string; onRetry: () => void }) {
  const { t } = useLocale();
  return <div className="notice" role="alert"><p>{message}</p><button className="secondary-button" onClick={onRetry}>{t("Try again")}</button></div>;
}

export default function App() {
  const { t, language, listings: listingCount } = useLocale();
  const { user } = useAuth();
  const { online, publicPreview } = useBackendStatus();
  const [auth, setAuth] = useState<AuthMode | null>(null);
  const main = useRef<HTMLElement>(null);
  const [route, setRoute] = useState(readBrowseLocation);
  const [openedCard, setOpenedCard] = useState<Job>();
  const [originals, setOriginals] = useState<Set<string>>(() => new Set());
  const [search, setSearch] = useState("");
  const [menuOpen, setMenuOpen] = useState(false);
  const { revision, streaming } = useListingUpdates();
  const { filters } = route;
  const benefitParams = benefitQuery(filters);
  const searching = Boolean(filters.q);
  const hasBenefits = Boolean(filters.visa || filters.housing || searching);
  const directory = useResource(getDirectory, route.country || route.view ? "" : benefitParams.toString(), revision);
  const requested = route.country?.trim().toLowerCase();
  const country = directory.data?.find(item => item.aliases.some(alias => alias.toLowerCase() === requested));
  const label = country && countryName(country.name, country.code, language);
  const groups = useResource(getRegionGroups, country?.code ?? null, revision);
  const region = route.region ? (groups.data?.flatMap(group => group.regions).find(r => r.code === route.region)
    ?? { code: route.region, name: route.region }) : null;
  const query = new URLSearchParams({ country: country?.code ?? "", lang: language, page: String(route.page), page_size: "25" });
  benefitParams.forEach((value, key) => query.set(key, value));
  if (route.region) query.set("region", route.region);
  route.areas.forEach((area, i) => { if (area) query.set(`area${i + 2}`, area); });
  if (searching) query.set("q", filters.q);
  const searchEverywhere = searching && !route.country && !route.view;
  const listings = useResource(getJobPage, country || searchEverywhere ? query.toString() : null, revision);
  // The next place level down with how many jobs match: countries from a home search, then the levels the
  // country uses (US: state, county, town), with or without search words.
  const placesQuery = new URLSearchParams({ q: filters.q, country: country?.code ?? "", region: route.region ?? "" });
  route.areas.forEach((area, i) => { if (area) placesQuery.set(`area${i + 2}`, area); });
  benefitParams.forEach((value, key) => placesQuery.set(key, value));
  const narrowing = searchEverywhere || Boolean(country);
  const searchPlaces = useResource(getSearchPlaces, narrowing ? placesQuery.toString() : null, revision);

  const collectionQuery = new URLSearchParams({ page: String(route.collectionPage), lang: language, region: route.region ?? "" }).toString();
  const belgian = useResource(getBelgianPage, country?.code === "BE" && !hasBenefits ? collectionQuery : null, revision);
  const polish = useResource(getPolishPage, country?.code === "PL" && !hasBenefits ? collectionQuery : null, revision);

  useEffect(() => {
    function readHistory() {
      setOpenedCard(undefined);
      setRoute(readBrowseLocation());
      setMenuOpen(false);
    }
    window.addEventListener("popstate", readHistory);
    return () => window.removeEventListener("popstate", readHistory);
  }, []);
  const areaPath = route.areas.join("/");
  useEffect(() => { main.current?.scrollTo(0, 0); window.scrollTo(0, 0); }, [route.country, route.region, areaPath, route.page, route.collectionPage, route.view]);
  const jobOpen = route.job !== null && !route.view;
  const placeName = route.areas.at(-1) ?? region?.name ?? label;
  useEffect(() => {
    if (jobOpen) return; // The job's own title names the page while it is open.
    const page = route.view === "account" ? t("My account") : route.view === "employer" ? t("For employers")
      : placeName ? t("Jobs in {place}", { place: placeName }) : null;
    document.title = pageTitle(language, page);
  }, [jobOpen, route.view, placeName, language, t]);
  // Inside a country the search box sits above the filters, so on a phone the results start below
  // the first screen. After a search there, bring the first result (or the no-match notice) into view.
  const searched = useRef(false);
  useEffect(() => {
    if (!searched.current || !listings.data) return;
    searched.current = false;
    document.querySelector(".job-grid, .notice h2")?.scrollIntoView({ block: "start" });
  }, [listings.data]);

  function navigate(code: string | null, regionCode: string | null = null, page = 1, collectionPage = 1, nextFilters = filters, areas: string[] = []) {
    const href = browseHref(code, regionCode, page, collectionPage, nextFilters, areas);
    if (href !== window.location.pathname + window.location.search) window.history.pushState(null, "", href);
    setRoute(readBrowseLocation());
    setMenuOpen(false);
  }
  function openJob(job: Job) {
    const url = new URL(window.location.href);
    url.searchParams.set("job", String(job.id));
    window.history.pushState({ fromResults: true }, "", url);
    setOpenedCard(job);
    setRoute(readBrowseLocation());
  }
  function closeJob() {
    if (window.history.state?.fromResults) {
      window.history.back();
      return;
    }
    // A pasted link has no preceding results entry. Keep the recipient on this board.
    const url = new URL(window.location.href);
    url.searchParams.delete("job");
    window.history.replaceState(null, "", url);
    setOpenedCard(undefined);
    setRoute(readBrowseLocation());
  }
  function controls(id: string) {
    const key = language + "/" + id;
    return { original: originals.has(key), toggleOriginal: () => setOriginals(previous => {
      const next = new Set(previous);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    }) };
  }
  const actions = { open: openJob, controls };
  const banner = { openJob, showingJob: route.job !== null };

  function changeFilters(next: Filters) {
    navigate(route.country, route.region, 1, 1, next, route.areas);
  }
  function clearFilters() {
    setSearch("");
    changeFilters(emptyFilters);
  }
  function desk(view: "employer" | "account") {
    const href = window.location.pathname + "?view=" + view;
    if (window.location.pathname + window.location.search !== href) window.history.pushState(null, "", href);
    setRoute(readBrowseLocation());
    setMenuOpen(false);
  }
  function chooseRegion(value: Region | null) {
    navigate(country?.code ?? null, value?.code);
  }
  const marketsWithOpenings = directory.data?.filter(item => item.count > 0 || (!(filters.visa || filters.housing) && item.available_collection));
  const menu = <LeftNav countries={marketsWithOpenings?.filter(item => inGeography(item, filters))} regions={groups.data} country={country} region={region}
    onCountry={navigate} onRegion={chooseRegion} regionsFailed={groups.failed} retryRegions={groups.retry} />;
  const { jobs = [], total = 0, pages = 1, page: currentPage = 1 } = listings.data ?? {};
  const hasCollection = !hasBenefits && (country?.code === "BE" || country?.code === "PL");
  const showAjiraPlex = country?.code === "KE" && !region && !hasBenefits;
  const partnerBoard = !region && !hasBenefits && route.page === 1 ? publisherCollection(country) : undefined;
  const priority = hasCollection ? jobs.filter(job => ["featured", "spotlight"].includes(job.placement_plan ?? "")) : [];
  const regular = priority.length ? jobs.filter(job => !priority.includes(job)) : jobs;
  const collection = country?.code === "BE" ? belgian : polish;
  const websiteCollection = listings.data?.website_collection;
  const remoteCollection = listings.data?.remote_collection;
  const remoteTitle = t("Remote jobs open to applicants in {place}", { place: label ?? "" });
  const displayedTotal = total + (websiteCollection?.total ?? 0) + (remoteCollection?.total ?? 0) + (hasCollection ? collection.data?.total ?? 0 : 0);
  return <ListingUpdates.Provider value={revision}><div className="workspace-shell">
    <a className="skip-link" href="#main">{t("Skip to jobs")}</a>
    <TopNav online={online} streaming={streaming} publicPreview={publicPreview} onHome={() => navigate(null)} onEmployers={() => desk("employer")} onAccount={() => desk("account")} />
    <aside className="workspace-sidebar">{menu}</aside>
    {menuOpen && <Modal label={t("Browse locations")} onClose={() => setMenuOpen(false)}>
      <div className="mobile-close"><button className="close-button" aria-label={t("Close locations")} onClick={() => setMenuOpen(false)}>×</button></div>{menu}
    </Modal>}
    <main ref={main} id="main" className="workspace-main" tabIndex={-1}>
      <div className="workspace-view">
        <div className="browse-controls">
          <nav className="breadcrumb" aria-label={t("Breadcrumb")}>
            {route.view === "account" || route.view === "employer" ? <><button onClick={() => navigate(null)}>{t("Countries")}</button>
              <span aria-hidden="true">/</span><span>{t(route.view === "employer" ? "For employers" : "My account")}</span></> : country ? <><button onClick={() => navigate(null)}>{t("Countries")}</button><span aria-hidden="true">/</span>
              {region ? <><button onClick={() => chooseRegion(null)}>{label}</button><span aria-hidden="true">/</span>
                {route.areas.length ? <button onClick={() => navigate(country.code, region.code)}>{region.name}</button> : <span>{region.name}</span>}
                {route.areas.map((area, i) => area && <span key={area} className="breadcrumb-step"><span aria-hidden="true">/</span>
                  {i < route.areas.length - 1 ? <button onClick={() => navigate(country.code, region.code, 1, 1, filters, route.areas.slice(0, i + 1))}>{area}</button> : <span>{area}</span>}</span>)}
              </> : <span>{label}</span>}
            </> : <span>{t("Countries")}</span>}
          </nav>
          <button className="secondary-button mobile-locations" onClick={() => setMenuOpen(true)}>{t("Locations")} <span aria-hidden="true">☰</span></button>
        </div>
        {route.view === "account" && publicPreview !== false ?
          <section className="market-panel"><h1>{t("My account")}</h1>{publicPreview ? <><p>{t("During the public preview, apply on the publisher’s website.")}</p>
            <button className="secondary-button" onClick={() => navigate(null)}>{t("Browse countries")}</button></> : <p>{t("Connecting to the board…")}</p>}</section> :
          route.view === "employer" || (route.view === "account" && user?.role === "employer")
          ? <><EmployerDesk key={user?.id ?? "guest"} countries={directory.data ?? []} />
              {user?.role === "employer" && <AccountAccess key={user.id} />}</>
          : route.view === "account" ? (user?.role === "seeker"
            ? <div key={user.id}><ApplicantAccount identity={String(user.id)} email={user.email} /><AccountAccess /></div>
            : <section className="market-panel"><h1>{t("My account")}</h1>{user ? <p>{user.email}</p> :
              <><p>{t("Log in to manage your account.")}</p><button className="primary-button" onClick={() => setAuth("login")}>{t("Log in")}</button></>}</section>)
          : searchEverywhere ? <>
          <header className="page-heading"><h1>{t("Jobs matching “{query}”", { query: filters.q })}</h1>
            {listings.data && <p aria-live="polite">{listingCount(total)}</p>}</header>
          <JobSearch key={filters.q} value={filters.q} onSearch={q => changeFilters({ ...filters, q })} />
          {searchPlaces.data && <SearchPlaces data={searchPlaces.data} onChoose={code => navigate(code)} name={place => {
            const known = directory.data?.find(item => item.code === place.code);
            return known ? countryName(known.name, known.code, language) : place.code;
          }} />}
          {listings.failed ? <Retry message={t("Job listings could not be loaded.")} onRetry={listings.retry} /> :
            !listings.data ? <p className="notice" role="status">{t("Loading listings…")}</p> :
            jobs.length ? <JobList actions={actions} jobs={jobs} /> :
            <div className="notice"><h2>{t("No jobs match “{query}”", { query: filters.q })}</h2><p>{t("Try another word, or browse by country.")}</p></div>}
          {pages > 1 && <nav aria-label={t("Listing pages")} className="pagination">
            <button className="secondary-button" onClick={() => navigate(null, null, currentPage - 1)} disabled={currentPage === 1}>{t("Previous")}</button>
            <span>{t("Page {page} of {pages}", { page: currentPage, pages })}</span>
            <button className="secondary-button" onClick={() => navigate(null, null, currentPage + 1)} disabled={currentPage === pages}>{t("Next")}</button>
          </nav>}
          <p><button className="secondary-button" onClick={clearFilters}>{t("Clear search")}</button></p>
        </> : !route.country ? <>
          <section className="directory-hero">
            <div><h1>{t("International Job Board")}</h1><p>{t("Find job openings by country, territory, or region.")}</p><p><a className="secondary-button" href="/boards/visas">{visaUI[language].directory}</a>{" "}<a className="secondary-button" href="/boards/visas/updates">{visaUI[language].updates}</a></p></div>
            <div className="globe" aria-hidden="true"><i /><b /></div>
          </section>
          <JobSearch value="" onSearch={q => q && changeFilters({ ...filters, q })} />
          <BannerSlot {...banner} />
          <section aria-labelledby="countries-heading">
            <h2 id="countries-heading" className="section-heading">{t("Browse by country")}</h2>
            <BrowseFilters filters={filters} geography change={changeFilters} clear={clearFilters} />
            {directory.failed ? <Retry message={t("The country directory could not be loaded.")} onRetry={directory.retry} /> :
              !marketsWithOpenings ? <p className="muted" role="status">{t("Loading countries…")}</p> :
              <CountryDirectory filters={filters} clear={clearFilters} countries={marketsWithOpenings} onCountry={navigate}
                search={search} onSearch={setSearch} />}
          </section>
        </> : directory.failed ? <Retry message={t("The country directory could not be loaded.")} onRetry={directory.retry} /> :
          !directory.data ? <p className="notice" role="status">{t("Loading country…")}</p> :
          !country ? <div className="notice"><h1>{t("Country or territory not found")}</h1>
            <button className="secondary-button" onClick={() => navigate(null)}>{t("Browse all countries")}</button></div> : <>
          <header className="page-heading"><h1>{t("Jobs in {place}", { place: placeName ?? "" })}</h1>
            <p><a className="secondary-button" href={`/boards/visas/${country.code}`}>{visaUI[language].guide}</a></p>
            {listings.data && (!hasCollection || collection.data) && (displayedTotal > 0 || !country.available_collection || region || hasBenefits) && <p aria-live="polite">{(showAjiraPlex || partnerBoard) && "iJobBoard · "}{listingCount(displayedTotal)}</p>}
          </header>
          <JobSearch key={country.code + "/" + filters.q} value={filters.q} onSearch={q => { searched.current = Boolean(q); changeFilters({ ...filters, q }); }} />
          {searchPlaces.data && <SearchPlaces data={searchPlaces.data}
            onChoose={code => route.region ? navigate(country.code, route.region, 1, 1, filters, [...route.areas, code]) : navigate(country.code, code)}
            onChooseLoose={town => route.region && navigate(country.code, route.region, 1, 1, filters, ["", town])}
            name={place => groups.data?.flatMap(group => group.regions).find(r => r.code === place.code)?.name ?? place.name ?? place.code} />}
          <BrowseFilters filters={filters} change={changeFilters} clear={clearFilters} />
          {!region && country.boards.length > 0 &&
            <details className="board-directory" key={country.code} open={!country.has_domestic_source || country.count === 0}>
              <summary>{t("Search local job boards")}</summary>
              <nav className="external-boards" aria-label={t("Local job boards")}>
                {country.boards.map(board => <a key={board.url} href={board.url} target="_blank" rel="noopener noreferrer">
                  {board.name} <span aria-hidden="true">↗</span></a>)}
              </nav>
            </details>}
          <BannerSlot {...banner} country={country.code} />
          {websiteCollection && <p className="collection-credit">{t("Source")}{" "}<a className="secondary-button" href={websiteCollection.url}>
            {websiteCollection.name} · {listingCount(websiteCollection.total)} <span aria-hidden="true">→</span></a></p>}
          {priority.length > 0 && <><h2 className="section-heading">{t("Featured jobs")}</h2><JobList actions={actions} jobs={priority} /></>}
          {hasCollection && country.code === "BE" && <BelgianListings actions={actions} {...belgian} selectPage={page => navigate(country.code, route.region, route.page, page)} />}
          {hasCollection && country.code === "PL" && <PolishListings {...polish} selectPage={page => navigate(country.code, route.region, route.page, page)} />}
          {partnerBoard && !displayedTotal && <PublisherListings board={partnerBoard} />}
          {hasCollection && regular.length > 0 && <h2 className="section-heading">{t("Other listings in {place}", { place: region?.name ?? label ?? "" })}</h2>}
          {listings.failed ? <Retry message={t("Job listings could not be loaded.")} onRetry={listings.retry} /> :
            !listings.data ? <p className="notice" role="status">{t("Loading listings…")}</p> :
            <><JobList actions={actions} jobs={regular} />{!jobs.length && !websiteCollection && !remoteCollection && !showAjiraPlex && !partnerBoard && (!hasCollection || collection.data?.total === 0) && !polish.data?.pending &&
            <div className="notice"><h2>{searching ? t("No jobs match “{query}”", { query: filters.q }) : t(hasBenefits ? "No listings match these filters" : "No current listings")}</h2>{!hasBenefits && <p>{region ? t("Try browsing the whole country.") : country.has_domestic_source
              ? t("Our connected sources have no current listings here.") : t("We haven’t connected a domestic job board for {place} yet.", { place: label ?? "" })}</p>}
              <button className="secondary-button" onClick={() => hasBenefits ? clearFilters() : region ? chooseRegion(null) : navigate(null)}>
                {searching ? t("Clear search") : hasBenefits ? t("Clear filters") : region ? t("Browse all jobs in {place}", { place: label ?? "" }) : t("Browse other countries")}
              </button></div>}</>}
          {pages > 1 && <nav aria-label={t("Listing pages")} className="pagination">
            <button className="secondary-button" onClick={() => navigate(country.code, route.region, currentPage - 1, route.collectionPage, filters, route.areas)} disabled={currentPage === 1}>{t("Previous")}</button>
            <span>{t("Page {page} of {pages}", { page: currentPage, pages })}</span>
            <button className="secondary-button" onClick={() => navigate(country.code, route.region, currentPage + 1, route.collectionPage, filters, route.areas)} disabled={currentPage === pages}>{t("Next")}</button>
          </nav>}
          {remoteCollection && currentPage === 1 &&
            <section className="publisher-collection" aria-labelledby="remote-jobs-heading">
              <h2 id="remote-jobs-heading" className="section-heading">{remoteTitle}</h2>
              <iframe key={remoteCollection.checked + "/" + remoteCollection.total} className="publisher-widget" title={remoteTitle} width="100%" height={450} loading="lazy"
                src={remoteCollection.url + "?" + new URLSearchParams({ embed: "1", lang: language })} />
              <p className="collection-credit"><a href={remoteCollection.url + "?" + new URLSearchParams({ lang: language })}>
                Himalayas · {listingCount(remoteCollection.total)} <span aria-hidden="true">→</span></a></p>
            </section>}
          {partnerBoard && displayedTotal > 0 && <PublisherListings board={partnerBoard} />}
          {showAjiraPlex && <AjiraPlexListings />}
        </>}
        {route.view === "account" && publicPreview === false && (user?.role === "seeker" || user?.role === "employer") &&
          <ThemeToggle key={user.id} />}
      </div>
    </main>
    {route.job !== null && !route.view && <JobModal key={route.job} jobId={route.job} country={route.country}
      openedCard={openedCard} {...controls(route.job)} onClose={closeJob} onBrowse={() => navigate(null, null, 1, 1, emptyFilters)} />}
    {auth && <AuthDialog mode={auth} onClose={() => setAuth(null)} />}
    <footer className="workspace-footer"><span>© {new Date().getFullYear()} iJobBoard · CodeDiggs LLC</span>
      {!user && <span>{t("Using this site means you accept the Terms of Use.")}</span>}
      <nav aria-label={t("CodeDiggs links")}><a href="/faq">{faqLabels[language]}</a><a href="/terms">{t("Usage terms")}</a><a href="/privacy">{t("Privacy notice")}</a><a href="https://codediggs.com/">{t("Made by CodeDiggs")}</a><a href="https://truthtableslab.com/">Truth Tables Lab</a><a href="mailto:support@ijoboard.com">{t("Support")}</a></nav>
    </footer>
  </div></ListingUpdates.Provider>;
}
