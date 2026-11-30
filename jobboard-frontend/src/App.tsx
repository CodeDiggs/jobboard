import { useEffect, useRef, useState } from "react";
import { getCountryJobs, getDirectory, getRegionGroups, type Region } from "./api";
import JobList from "./components/JobList";
import LeftNav from "./components/LeftNav";
import TopNav from "./components/TopNav";
import Modal from "./components/Modal";
import { countryFlag, countryName } from "./data/locations";
import { useResource } from "./hooks/useResource";

const PAGE_SIZE = 100;

function Retry({ message, onRetry }: { message: string; onRetry: () => void }) {
  return <div className="notice" role="alert"><p>{message}</p><button className="secondary-button" onClick={onRetry}>Try again</button></div>;
}

export default function App() {
  const main = useRef<HTMLElement>(null);
  const [country, setCountry] = useState<string | null>(null);
  const [region, setRegion] = useState<Region | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [page, setPage] = useState(1);
  const directory = useResource(getDirectory, "all");
  const listings = useResource(getCountryJobs, country);
  const groups = useResource(getRegionGroups, country);

  useEffect(() => { main.current?.scrollTo(0, 0); }, [country, region, page]);

  function chooseCountry(value: string | null) {
    setCountry(value);
    setRegion(null);
    setPage(1);
    setMenuOpen(false);
  }
  function chooseRegion(value: Region | null) {
    setRegion(value);
    setPage(1);
    setMenuOpen(false);
  }
  const menu = <LeftNav countries={directory.data} regions={groups.data} country={country} region={region}
    onCountry={chooseCountry} onRegion={chooseRegion} regionsFailed={groups.failed} retryRegions={groups.retry} />;
  const terms = region ? [region.name.toLowerCase(), region.code.toLowerCase()] : [];
  const jobs = listings.data?.filter(job => !region || terms.some(term => job.region?.toLowerCase().includes(term))) ?? [];
  const pages = Math.max(1, Math.ceil(jobs.length / PAGE_SIZE));
  const currentPage = Math.min(page, pages);
  const start = (currentPage - 1) * PAGE_SIZE;
  return <div className="workspace-shell">
    <a className="skip-link" href="#main">Skip to jobs</a>
    <TopNav onHome={() => chooseCountry(null)} />
    <aside className="workspace-sidebar">{menu}</aside>
    {menuOpen && <Modal label="Browse locations" onClose={() => setMenuOpen(false)}>
      <div className="mobile-close"><button className="close-button" aria-label="Close locations" onClick={() => setMenuOpen(false)}>×</button></div>{menu}
    </Modal>}
    <main ref={main} id="main" className="workspace-main" tabIndex={-1}>
      <div className="workspace-view">
        <div className="browse-controls">
          <nav className="breadcrumb" aria-label="Breadcrumb">
            {country ? <><button onClick={() => chooseCountry(null)}>Countries</button><span aria-hidden="true">/</span>
              {region ? <><button onClick={() => chooseRegion(null)}>{countryName(country)}</button><span aria-hidden="true">/</span><span>{region.name}</span></> : <span>{countryName(country)}</span>}
            </> : <span>Countries</span>}
          </nav>
          <button className="secondary-button mobile-locations" onClick={() => setMenuOpen(true)}>Locations <span aria-hidden="true">☰</span></button>
        </div>
        {!country ? <>
          <section className="directory-hero">
            <div><h1>International Job Board</h1><p>Choose a country to explore job openings by state, region, or prefecture.</p></div>
            <div className="globe" aria-hidden="true"><i /><b /></div>
          </section>
          <section aria-labelledby="countries-heading">
            <h2 id="countries-heading" className="section-heading">Browse by country</h2>
            {directory.failed ? <Retry message="The country directory could not be loaded." onRetry={directory.retry} /> :
              !directory.data ? <p className="muted" role="status">Loading countries…</p> :
              <div className="country-grid">{directory.data.map(item => <button className="country-card" key={item.name} onClick={() => chooseCountry(item.name)}>
                <span className="country-flag" aria-hidden="true">{countryFlag(item.name)}</span>
                <span className="country-title">{countryName(item.name)}</span>
                <span className="country-count">{item.count.toLocaleString()} {item.count === 1 ? "listing" : "listings"}</span>
                <span className="card-arrow" aria-hidden="true">→</span>
              </button>)}</div>}
          </section>
        </> : <>
          <header className="page-heading"><h1>Jobs in {region?.name ?? countryName(country)}</h1>
            {listings.data && <p aria-live="polite">{jobs.length.toLocaleString()} {jobs.length === 1 ? "listing" : "listings"}</p>}
          </header>
          {listings.failed ? <Retry message="Job listings could not be loaded." onRetry={listings.retry} /> :
            !listings.data ? <p className="notice" role="status">Loading listings…</p> :
            jobs.length ? <JobList key={(region?.code ?? "") + currentPage} jobs={jobs.slice(start, start + PAGE_SIZE)} /> :
            <div className="notice"><h2>No current listings</h2><p>{region ? "Try browsing the whole country." : "Listings will appear here when openings are available."}</p>
              <button className="secondary-button" onClick={() => region ? chooseRegion(null) : chooseCountry(null)}>
                {region ? "Browse all jobs in " + countryName(country) : "Browse other countries"}
              </button></div>}
          {pages > 1 && <nav aria-label="Listing pages" className="pagination">
            <button className="secondary-button" onClick={() => setPage(currentPage - 1)} disabled={currentPage === 1}>Previous</button>
            <span>Page {currentPage} of {pages}</span>
            <button className="secondary-button" onClick={() => setPage(currentPage + 1)} disabled={currentPage === pages}>Next</button>
          </nav>}
        </>}
      </div>
    </main>
    <footer className="workspace-footer"><span>© {new Date().getFullYear()} CodeDiggs</span>
      <nav aria-label="CodeDiggs links"><a href="https://codediggs.com/">Made by CodeDiggs</a><a href="https://truthtableslab.com/">Truth Tables Lab</a><a href="mailto:codediggs@gmail.com">Support</a></nav>
    </footer>
  </div>;
}
