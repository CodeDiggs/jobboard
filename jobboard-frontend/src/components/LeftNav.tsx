import type { Country, Region, RegionGroup } from "../api";
import { countryFlag, countryName } from "../data/locations";

interface Props {
  countries?: Country[];
  regions?: RegionGroup[];
  country: string | null;
  region: Region | null;
  onCountry: (name: string | null) => void;
  onRegion: (region: Region | null) => void;
  regionsFailed?: boolean;
  retryRegions: () => void;
}

export default function LeftNav({ countries, regions, country, region, onCountry, onRegion, regionsFailed, retryRegions }: Props) {
  const regionButton = (item: Region) => <button key={item.code} className="nav-item"
    aria-current={region?.code === item.code ? "location" : undefined} onClick={() => onRegion(item)}>
    {item.name}
  </button>;
  return <nav aria-label="Locations" className="location-nav">
    <h2>{country ? countryName(country) : "Locations"}</h2>
    <button className="nav-item all-countries" aria-current={!country ? "page" : undefined} onClick={() => onCountry(null)}>
      <span aria-hidden="true">{country ? "←" : "◎"}</span> All countries
    </button>
    {country ? <>
      <button className="nav-item country-wide" aria-current={!region ? "location" : undefined} onClick={() => onRegion(null)}>
        All jobs in {countryName(country)}
      </button>
      {regionsFailed ? <button className="text-button" onClick={retryRegions}>Reload regions</button> : regions?.map(group =>
        group.name ? <details key={group.name} className="nav-group">
          <summary>{group.name}</summary><div>{group.regions.map(regionButton)}</div>
        </details> : <div className="nav-flat" key="regions">{group.regions.map(regionButton)}</div>)}
    </> : countries?.map(item =>
      <button key={item.name} className="nav-item" onClick={() => onCountry(item.name)}>
        <span className="nav-flag" aria-hidden="true">{countryFlag(item.name, item.code)}</span>{countryName(item.name)}
      </button>)}
  </nav>;
}
