import { useState } from "react";
import { useLocale } from "../i18n/locale";
import type { SearchPlace } from "../api";

const SHOWN = 12;

// After a search, list the countries (or, inside a country, the regions) that have matching jobs,
// with how many match, so a visitor can narrow the search by place without losing the words.
export default function SearchPlaces({ places, kind, name, onChoose }: {
  places: SearchPlace[]; kind: "country" | "region"; name: (place: SearchPlace) => string; onChoose: (code: string) => void;
}) {
  const { t, language, listings } = useLocale();
  const [all, setAll] = useState(false);
  if (places.length < 2) return null;
  const shown = all ? places : places.slice(0, SHOWN);
  const number = new Intl.NumberFormat(language);
  const heading = kind === "country" ? t("Narrow by country") : t("Narrow by region");
  return <section className="search-places" aria-label={heading}>
    <h2>{heading}</h2>
    <ul>{shown.map(place => <li key={place.code}><button type="button" className="secondary-button"
      aria-label={name(place) + ", " + listings(place.count)} onClick={() => onChoose(place.code)}>
      {name(place)} <span className="search-place-count">{number.format(place.count)}</span></button></li>)}</ul>
    {places.length > SHOWN && <button type="button" className="text-button" aria-expanded={all} onClick={() => setAll(!all)}>
      {all ? t("Show fewer") : t("Show all {count}", { count: number.format(places.length) })}</button>}
  </section>;
}
