import type { Country, Region, RegionGroup } from "../api";
import { countryFlag, countryName, filterCountries } from "../data/locations";
import CountryLink from "./CountryLink";

interface Props {
  countries?: Country[];
  regions?: RegionGroup[];
  country?: Country;
  region: Region | null;
  onCountry: (name: string | null) => void;
  onRegion: (region: Region | null) => void;
  regionsFailed?: boolean;
  retryRegions: () => void;
}

export default function LeftNav({ countries, regions, country, region, onCountry, onRegion, regionsFailed, retryRegions }: Props) {
  const label = country && countryName(country.name, country.code);
  const regionButton = (item: Region) => <button key={item.code} className="nav-item"
    aria-current={region?.code === item.code ? "location" : undefined} onClick={() => onRegion(item)}>
    {item.name}
  </button>;
  return <nav aria-label="Locations" className="location-nav">
    <h2>{label ?? "Locations"}</h2>
    <button className="nav-item all-countries" aria-current={!country ? "page" : undefined} onClick={() => onCountry(null)}>
      <span aria-hidden="true">{country ? "←" : "◎"}</span> All countries
    </button>
    {country ? <>
      <button className="nav-item country-wide" aria-current={!region ? "location" : undefined} onClick={() => onRegion(null)}>
        All jobs in {label}
      </button>
      {regionsFailed ? <button className="text-button" onClick={retryRegions}>Reload regions</button> : regions?.map(group =>
        group.name ? <details key={group.name} className="nav-group">
          <summary>{group.name}</summary><div>{group.regions.map(regionButton)}</div>
        </details> : <div className="nav-flat" key="regions">{group.regions.map(regionButton)}</div>)}
    </> : countries?.some(item => item.count > 0) && <>
      <h3 className="nav-section">With listings</h3>
      {filterCountries(countries, "", true).map(item =>
        <CountryLink key={item.code} code={item.code} className="nav-item" onChoose={onCountry}>
          <span className="nav-flag" aria-hidden="true">{countryFlag(item.code)}</span>{countryName(item.name, item.code)}
        </CountryLink>)}
    </>}
  </nav>;
}
