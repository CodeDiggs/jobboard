import { useState } from "react";
import { useLocale } from "../i18n/locale";
import type { PlaceLevel, SearchPlace } from "../api";

const SHOWN = 12;

// What each country calls its place levels, as the catalogs spell them ("Narrow by county").
const headings = {
  country: "Narrow by country", region: "Narrow by region", state: "Narrow by state", prefecture: "Narrow by prefecture",
  locality: "Narrow by locality", county: "Narrow by county", district: "Narrow by district", department: "Narrow by department",
  municipality: "Narrow by municipality", "local authority": "Narrow by local authority", city: "Narrow by city", town: "Narrow by town",
  // A country's own word where the shared one reads wrong in some language (place_levels.json).
  "province or territory": "Narrow by province or territory", "state or territory": "Narrow by state or territory",
  "federal state": "Narrow by federal state", "district (Kreis)": "Narrow by district (Kreis)", "county (län)": "Narrow by county (län)",
  "region (kraj)": "Narrow by region (kraj)", "nation or region": "Narrow by nation or region",
  "city or county": "Narrow by city or county", "district or township": "Narrow by district or township",
} as const;

// The next place level down with how many jobs match, so a visitor can narrow by place before or after
// searching without losing the words. Jobs that name no deeper place stay on this page and are counted.
export default function SearchPlaces({ data, name, onChoose, onChooseLoose }: {
  data: PlaceLevel; name: (place: SearchPlace) => string; onChoose: (code: string) => void; onChooseLoose?: (code: string) => void;
}) {
  const { t, language } = useLocale();
  const { level, places, unstated, loose_level: looseLevel, loose = [] } = data;
  const number = new Intl.NumberFormat(language);
  const heading = (key: string) => t(headings[key as keyof typeof headings] ?? headings.region);
  const enough = places.length > 1 || (places.length === 1 && (unstated > 0 || loose.length > 0));
  if (!level || (!enough && !loose.length)) return null;
  return <>
    {enough && <PlaceList heading={heading(level)} places={places} name={name} onChoose={onChoose} />}
    {looseLevel && loose.length > 0 && onChooseLoose &&
      <PlaceList heading={heading(looseLevel)} places={loose} name={place => place.name ?? place.code} onChoose={onChooseLoose} />}
    {unstated > 0 && <p className="muted search-places-note">{t("Some jobs here ({count}) don’t name a more exact place.", { count: number.format(unstated) })}</p>}
  </>;
}

function PlaceList({ heading, places, name, onChoose }: {
  heading: string; places: SearchPlace[]; name: (place: SearchPlace) => string; onChoose: (code: string) => void;
}) {
  const { t, language, listings } = useLocale();
  const [all, setAll] = useState(false);
  const shown = all ? places : places.slice(0, SHOWN);
  const number = new Intl.NumberFormat(language);
  return <section className="search-places" aria-label={heading}>
    <h2>{heading}</h2>
    <ul>{shown.map(place => <li key={place.code}><button type="button" className="secondary-button"
      aria-label={place.count === null ? undefined : name(place) + ", " + listings(place.count)} onClick={() => onChoose(place.code)}>
      {name(place)}{place.count !== null && <span className="search-place-count">{number.format(place.count)}</span>}</button></li>)}</ul>
    {places.length > SHOWN && <button type="button" className="text-button" aria-expanded={all} onClick={() => setAll(!all)}>
      {all ? t("Show fewer") : t("Show all {count}", { count: number.format(places.length) })}</button>}
  </section>;
}
