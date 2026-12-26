import { useLocale, type Message } from "../i18n/locale";
import { continents, hemispheres, visaChoices, visaOptions, housingOptions, type BrowseFilters as Filters } from "../data/browseFilters";

// country: on a country page, the code whose own permits are offered (others issue none of its jobs).
type Props = { filters: Filters; geography?: boolean; country?: string; change: (filters: Filters) => void; clear: () => void };

export default function BrowseFilters({ filters, geography, country, change, clear }: Props) {
  const { t, language } = useLocale();
  const collator = new Intl.Collator(language);
  function localized(options: Record<string, Message>) {
    return Object.entries(options).map(([key, label]) => [key, t(label)]);
  }
  const continentNames = localized(continents).sort((a, b) => collator.compare(a[1], b[1]));
  function select(key: keyof Filters, label: Message, options: string[][]) {
    return <label>{t(label)}
      <select name={key} value={filters[key]} onChange={event => change({ ...filters, [key]: event.target.value })}>
        <option value="">{t("Any")}</option>
        {options.map(([value, title]) => <option key={value} value={value}>{title}</option>)}
      </select></label>;
  }
  const benefits = Boolean(filters.visa || filters.housing);
  return <div className="browse-filters" role="group" aria-label={t("Job filters")}>
    <div className="filter-selects">
      {geography && select("continent", "Continent", continentNames)}
      {geography && select("hemisphere", "Hemisphere", localized(hemispheres))}
      {select("visa", "Visa or work permit", visaChoices(country, filters.visa).map(key => [key, t(visaOptions[key])]))}
      {select("housing", "Housing", localized(housingOptions))}
    </div>
    {(benefits || (geography && (filters.continent || filters.hemisphere))) && <div className="filter-actions">
      {benefits && <p>{t("Only listings with the selected information confirmed by the publisher are shown.")}</p>}
      <button type="button" className="text-button" onClick={clear}>{t("Clear filters")}</button>
    </div>}
  </div>;
}
