import type { Country } from "../api";
import type { Language } from "../i18n/locale";

export type PublisherCollection = {
  name: string;
  url: string;
  publisher: "unvacancies.org" | "Humanitaires Jobs" | "Jobee" | "Work in Belize" | "ACER" | "Headcount Labs";
  location: string;
};

export function publisherCollection(country?: Country): PublisherCollection | undefined {
  if (!country) return;
  for (const board of country.boards) {
    if (board.referral_only) continue;
    if (country.code === "SI" && board.url === "https://acer.europa.eu/the-agency/careers/vacancies") {
      return { ...board, publisher: "ACER", location: country.code };
    }
    if (country.code === "BZ" && board.url === "https://www.workinbelize.com/") {
      return { ...board, publisher: "Work in Belize", location: country.code };
    }
    if (country.code === "VN" && country.available_collection === "Headcount Labs" && board.url === "https://headcountlabs.com/countries/vietnam/") {
      return { ...board, publisher: "Headcount Labs", location: country.code };
    }
    const dutyStation = /^https:\/\/unvacancies\.org\/jobs\/location\/([a-z0-9]+(?:-[a-z0-9]+)*)$/.exec(board.url);
    if (dutyStation) return { ...board, publisher: "unvacancies.org", location: dutyStation[1] };
    if (/^https:\/\/humanitairejobs\.org\/en\/country\/[a-z0-9-]+\/$/.test(board.url)) {
      const iso3 = country.aliases.find(alias => /^[A-Z]{3}$/.test(alias));
      if (iso3) return { ...board, publisher: "Humanitaires Jobs", location: iso3 };
    }
    if (/^https:\/\/jobee\.pro\/jobs\/browse\/[a-z0-9-]+$/.test(board.url) && /^[A-Z]{2}$/.test(country.code)) {
      return { ...board, publisher: "Jobee", location: country.code };
    }
  }
}

export function humanitairesInterfaceLanguage(language: Language): "en" | "fr" | "es" {
  return language === "fr" || language === "es" ? language : "en";
}

export function widgetUrl({ publisher, location }: PublisherCollection, theme: "light" | "dark", language: Language) {
  if (publisher === "ACER") return "/boards/acer?" + new URLSearchParams({ lang: language, theme });
  if (publisher === "Humanitaires Jobs") {
    const query = new URLSearchParams({
      pays: location, langue: humanitairesInterfaceLanguage(language),
      n: "5", theme: theme === "dark" ? "sombre" : "clair",
    });
    return "https://humanitairejobs.org/widget/?" + query;
  }
  if (publisher === "Work in Belize") {
    return "/boards/work-in-belize?" + new URLSearchParams({ lang: language, theme });
  }
  if (publisher === "Headcount Labs") {
    return "/boards/headcount/VN?" + new URLSearchParams({ lang: language, theme });
  }
  if (publisher === "Jobee") return "https://jobee.pro/embed/jobs?country=" + location;
  return `https://unvacancies.org/embed/jobs/limit/5/location/${location}/ref/ijobboard/theme/${theme}`;
}
