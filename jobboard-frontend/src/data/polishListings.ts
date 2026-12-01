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
    return { href, title: link?.textContent ?? "", company: article.querySelector(".company")?.textContent,
      location: article.querySelector(".location")?.textContent };
  });
  const verificationStatus = main.querySelector(".verification-status")?.textContent;
  return { offers, verificationStatus, total: Number(main.getAttribute("data-total")), page: Number(main.getAttribute("data-page")),
    pages: Number(main.getAttribute("data-pages")) };
}
