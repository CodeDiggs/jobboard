import { useState } from "react";
import { useLocale } from "../i18n/locale";
import type { PlaceLevel, SearchPlace } from "../api";

const SHOWN = 12;

// What each country calls its place levels, as the catalogs spell them ("Narrow by county").
const headings = {
  country: "Narrow by country", region: "Narrow by region", state: "Narrow by state", province: "Narrow by province",
  prefecture: "Narrow by prefecture", county: "Narrow by county", district: "Narrow by district",
  department: "Narrow by department", municipality: "Narrow by municipality", "local authority": "Narrow by local authority",
  city: "Narrow by city", town: "Narrow by town",
} as const;

// The next place level down with how many jobs match, so a visitor can narrow by place before or after
// searching without losing the words. Jobs that name no deeper place stay on this page and are counted.
export default function SearchPlaces({ data, name, onChoose }: {
  data: PlaceLevel; name: (place: SearchPlace) => string; onChoose: (code: string) => void;
}) {
  const { t, language, listings } = useLocale();
  const [all, setAll] = useState(false);
  const { level, places, unstated } = data;
  if (!level || !places.length || (places.length === 1 && !unstated)) return null;
  const shown = all ? places : places.slice(0, SHOWN);
  const number = new Intl.NumberFormat(language);
  const heading = t(headings[level as keyof typeof headings] ?? headings.region);
  return <section className="search-places" aria-label={heading}>
    <h2>{heading}</h2>
    <ul>{shown.map(place => <li key={place.code}><button type="button" className="secondary-button"
      aria-label={place.count === null ? undefined : name(place) + ", " + listings(place.count)} onClick={() => onChoose(place.code)}>
      {name(place)}{place.count !== null && <span className="search-place-count">{number.format(place.count)}</span>}</button></li>)}</ul>
    {places.length > SHOWN && <button type="button" className="text-button" aria-expanded={all} onClick={() => setAll(!all)}>
      {all ? t("Show fewer") : t("Show all {count}", { count: number.format(places.length) })}</button>}
    {unstated > 0 && <p className="muted">{t("{count} more here don’t name a more exact place.", { count: number.format(unstated) })}</p>}
  </section>;
}
