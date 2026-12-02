import { createContext, useContext } from "react";
import languages from "./languages.json";
import cs from "./messages/cs.json";
import de from "./messages/de.json";
import es from "./messages/es.json";
import fr from "./messages/fr.json";
import ja from "./messages/ja.json";
import ms from "./messages/ms.json";
import vi from "./messages/vi.json";
import hans from "./messages/zh-Hans.json";
import hant from "./messages/zh-Hant.json";

export { languages };
export type Language = keyof typeof languages;
export type LanguageChoice = Language | "auto";
export type Message = keyof typeof cs;
type Values = Record<string, string | number>;
const catalogs: Record<Exclude<Language, "en">, Record<Message, string>> = {
  cs, de, es, fr, ja, ms, vi, "zh-Hans": hans, "zh-Hant": hant,
};
const validationFields: Record<string, Message> = {
  title: "Title", company: "Company", description: "Description", country: "Country or territory",
  url: "Destination URL", region: "Region or city", "salary text": "Pay range (optional)",
  plan: "Placement plan", name: "Your name",
};
export const languageCookie = "ijoboard.language";

export function matchLanguage(tag: string): Language | undefined {
  try {
    const locale = new Intl.Locale(tag);
    if (locale.language === "zh") return locale.maximize().script === "Hant" ? "zh-Hant" : "zh-Hans";
    if (Object.hasOwn(languages, locale.language)) return locale.language as Language;
  } catch { /* Ignore invalid or unsupported browser language tags. */ }
}

export function savedLanguageChoice(): LanguageChoice {
  try {
    const saved = document.cookie.split("; ").find(cookie => cookie.startsWith(languageCookie + "="))?.split("=")[1];
    if (saved && Object.hasOwn(languages, saved)) return saved as Language;
  } catch { /* Cookies can be disabled. Keep the in-memory selection. */ }
  return "auto";
}

export function automaticLanguage(): Language {
  const initial = document.documentElement.dataset.autoLanguage;
  if (initial && Object.hasOwn(languages, initial)) return initial as Language;
  for (const tag of navigator.languages?.length ? navigator.languages : [navigator.language]) {
    const language = matchLanguage(tag);
    if (language) return language;
  }
  return "en";
}

export function translate(language: Language, message: Message, values: Values = {}): string {
  const template = language === "en" ? message : catalogs[language][message];
  return template.replace(/\{(\w+)\}/g, (slot, key: string) => Object.hasOwn(values, key)
    ? typeof values[key] === "number" ? values[key].toLocaleString(language) : String(values[key]) : slot);
}

export const LocaleContext = createContext<{
  language: Language; choice: LanguageChoice; automatic: Language; chooseLanguage: (choice: LanguageChoice) => void;
}>({
  language: "en", choice: "auto", automatic: "en", chooseLanguage: () => {},
});
export function useLocale() {
  const { language, choice, automatic, chooseLanguage } = useContext(LocaleContext);
  const t = (message: Message, values?: Values) => translate(language, message, values);
  const known = (text: string) => Object.hasOwn(cs, text) ? t(text as Message) : text;
  function feedback(text: string) {
    if (Object.hasOwn(cs, text) || language === "en") return known(text);
    const match = /^Enter a valid ([a-z ]+) of up to (\d+) characters\.$/.exec(text);
    if (match && Object.hasOwn(validationFields, match[1])) {
      return t("{field}: enter a valid value of up to {count} characters.", {
        field: t(validationFields[match[1]]), count: Number(match[2]),
      });
    }
    return t("The request could not be completed. Please try again.");
  }
  function listings(count: number) {
    const plural = new Intl.PluralRules(language).select(count);
    const key = plural === "one" ? "{count} listing" : plural === "few" ? "{count} listings (few)" : "{count} listings";
    return t(key, { count });
  }
  return { language, choice, automatic, chooseLanguage, t, known, feedback, listings };
}
