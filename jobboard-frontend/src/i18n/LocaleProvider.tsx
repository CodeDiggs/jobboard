import { useEffect, useState, type ReactNode } from "react";
import { automaticLanguage, languageCookie, LocaleContext, savedLanguageChoice, translate, type LanguageChoice } from "./locale";

export default function LocaleProvider({ children }: { children: ReactNode }) {
  const [automatic] = useState(automaticLanguage);
  const [choice, setChoice] = useState(savedLanguageChoice);
  const language = choice === "auto" ? automatic : choice;
  function chooseLanguage(value: LanguageChoice) {
    setChoice(value);
    try {
      const cookie = value === "auto" ? "=; Max-Age=0" : "=" + value + "; Max-Age=31536000";
      document.cookie = languageCookie + cookie + "; Path=/; SameSite=Lax" +
        (location.protocol === "https:" ? "; Secure" : "");
    } catch { /* Still applies for the duration of this visit. */ }
  }
  useEffect(() => {
    document.documentElement.lang = language;
    document.title = translate(language, "International Job Board") + " | CodeDiggs";
    document.querySelector('meta[name="description"]')?.setAttribute("content",
      translate(language, "Find job openings by country, territory, or region."));
  }, [language]);
  return <LocaleContext.Provider value={{ language, choice, automatic, chooseLanguage }}>{children}</LocaleContext.Provider>;
}
