import { useLocale } from "../i18n/locale";
import type { Country } from "../api";
import { countryFlag, countryName, filterCountries } from "../data/locations";
import { inGeography, type BrowseFilters } from "../data/browseFilters";
import { publisherCollection } from "../data/publisherWidget";
import CountryLink from "./CountryLink";

type Props = {
  filters: BrowseFilters; clear: () => void; countries: Country[]; onCountry: (code: string) => void;
  search: string; onSearch: (value: string) => void;
  withListings: boolean; onWithListings: (value: boolean) => void;
};

export default function CountryDirectory({ filters, clear, countries, onCountry, search, onSearch, withListings, onWithListings }: Props) {
  const { t, language, listings } = useLocale();
  const benefits = Boolean(filters.visa || filters.housing);
  const applicable = countries.filter(item => inGeography(item, filters) && (benefits || !withListings
    || item.count > 0 || item.code === "KE" || Boolean(publisherCollection(item))));
  const visible = filterCountries(applicable, search, benefits, language);
  return <>
    <div className="directory-filters">
      <label className="country-search">{t("Find a country or territory")}
        <input type="search" value={search} placeholder={t("Enter a name or country code")}
          onChange={event => onSearch(event.target.value)} />
      </label>
      {!benefits && <label className="availability-filter"><input type="checkbox" checked={withListings}
        onChange={event => onWithListings(event.target.checked)} /> {t("With listings or publisher collections")}</label>}
    </div>
    <p className="filter-count" role="status">{t("{visible} of {total} locations", { visible: visible.length, total: countries.length })}</p>
    {visible.length ? <div className="country-grid">{visible.map(item =>
      <CountryLink key={item.code} code={item.code} className="country-card" onChoose={onCountry}>
        <span className="country-flag" aria-hidden="true">{countryFlag(item.code)}</span>
        <span className="country-title">{countryName(item.name, item.code, language)}</span>
        <span className="country-count">{item.count === 0 && !benefits ? publisherCollection(item)?.publisher ?? listings(0) : listings(item.count)}</span>
        <span className="card-arrow" aria-hidden="true">→</span>
      </CountryLink>)}</div> :
      <div className="notice"><h2>{t("No matching locations")}</h2><p>{t("Try another country name or change the listings filter.")}</p>
        <button className="secondary-button" onClick={clear}>{t("Clear filters")}</button>
      </div>}
  </>;
}
