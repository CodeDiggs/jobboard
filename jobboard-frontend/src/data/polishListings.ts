import type { Translation } from "../api";

export async function getPolishPage(query: string, signal: AbortSignal) {
  // Read our rendered website page. SOLID.Jobs has not licensed a JSON export.
  const response = await fetch("/boards/poland/solid-jobs?" + query, { signal, cache: "no-store" });
  if (!response.ok || !response.headers.get("content-type")?.includes("text/html")) {
    throw new Error("Polish listings could not be loaded.");
  }
  const document = new DOMParser().parseFromString(await response.text(), "text/html");
  const main = document.querySelector("main[data-total][data-page][data-pages]");
  if (!main) throw new Error("Missing Polish listings.");
  const offers = Array.from(main.querySelectorAll("article"), article => {
    const link = article.querySelector("h2 a");
    const href = link?.getAttribute("href") ?? "";
    if (!href.startsWith("https://solid.jobs/")) throw new Error("Invalid publisher link.");
    const translated = article.getAttribute("data-translated-title");
    const title = article.getAttribute("data-original-title") ?? link?.textContent ?? "";
    const complete = article.getAttribute("data-complete") === "true";
    const translation: Translation = { language: document.documentElement.lang, reviewed: article.getAttribute("data-reviewed") === "true",
      complete, missing: complete ? [] : ["title"], fields: translated ? { title: translated } : {} };
    return { href, title, translation, company: article.querySelector(".company")?.textContent,
      location: article.querySelector(".location")?.textContent };
  });
  const pending = Number(main.getAttribute("data-pending"));
  return { offers, pending, total: Number(main.getAttribute("data-total")), page: Number(main.getAttribute("data-page")),
    pages: Number(main.getAttribute("data-pages")) };
}
