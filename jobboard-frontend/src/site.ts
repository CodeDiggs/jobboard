import { translate, type Language } from "./i18n/locale";

// The site's name in tab titles. Change it here only.
export const SITE_NAME = "CodeDiggs";

// Screen readers announce the title when a page or job opens, so it names what is shown.
export function pageTitle(language: Language, page?: string | null) {
  return (page || translate(language, "International Job Board")) + " | " + SITE_NAME;
}
