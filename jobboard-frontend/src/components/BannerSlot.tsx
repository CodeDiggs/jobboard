import { useLocale } from "../i18n/locale";
import { ListingUpdates } from "../hooks/useListingUpdates";
import { useContext, useEffect, useState } from "react";
import { apiRequest, type Job } from "../api";
import { type Banner } from "../market";
import JobModal from "./JobModal";

type Creative = { id: string; title: string; label: string; details: string; action: string; url?: string; job?: number; theme: string };
const house: Creative[] = [
  { id: "codediggs", title: "CodeDiggs", label: "From CodeDiggs", details: "Explore the projects behind the Job Board.", action: "Explore the portfolio", url: "https://codediggs.com/", theme: "code" },
  { id: "truth", title: "Truth Tables Lab", label: "From CodeDiggs", details: "Organize questions and evidence in a private AI research workspace.", action: "Open the lab", url: "https://truthtableslab.com/", theme: "logic" },
  { id: "sage", title: "SageStatus", label: "From CodeDiggs", details: "Build a living character sheet from your real-world skills and goals.", action: "Discover SageStatus", url: "https://www.sagestatus.com/", theme: "sage" },
];

function BannerArt({ theme }: { theme: string }) {
  if (theme === "logic") return <div className="banner-art logic-art" aria-hidden="true"><i /><i /><i /></div>;
  if (theme === "code") return <div className="banner-art code-art" aria-hidden="true">&lt;<b>/</b>&gt;</div>;
  if (theme === "sage") return <div className="banner-art sage-art" aria-hidden="true"><i>✧</i></div>;
  return <div className="banner-art sponsor-art" aria-hidden="true">↗</div>;
}

export default function BannerSlot({ country }: { country?: string }) {
  const { t, known } = useLocale();
  const revision = useContext(ListingUpdates);
  const [inventory, setInventory] = useState<{ country?: string; ads: Banner[] }>();
  const [now, setNow] = useState(Date.now);
  const [index, setIndex] = useState(() => Math.floor(Math.random() * 10000));
  const [paused, setPaused] = useState(() => window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [focused, setFocused] = useState(false);
  const [hovered, setHovered] = useState(false);
  const [job, setJob] = useState<Job | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    async function refresh() {
      try {
        const ads = await apiRequest<Banner[]>("/api/banners" + (country ? "?" + new URLSearchParams({ country }) : ""),
          { signal: controller.signal, cache: "no-store" });
        if (!controller.signal.aborted) { setNow(Date.now()); setInventory({ country, ads }); }
      } catch { /* Retain known inventory through brief outages. */ }
    }
    void refresh();
    const update = window.setInterval(refresh, 30000);
    return () => { controller.abort(); window.clearInterval(update); };
  }, [country, revision]);
  const ads = inventory?.ads.filter(a => a.ends_at * 1000 > now) ?? [];
  const creatives: Creative[] = ads.length ? ads.map(a => ({
    id: a.id, title: a.title, label: t("Sponsored · {company}", { company: a.company }), details: a.text,
    action: a.job_id ? "View the job" : "Visit sponsor", url: a.url ?? undefined, job: a.job_id ?? undefined, theme: "sponsor",
  })) : house;
  const nextExpiry = ads.reduce((soonest, ad) => Math.min(soonest, ad.ends_at * 1000), Infinity);
  useEffect(() => {
    if (!Number.isFinite(nextExpiry)) return;
    const delay = Math.min(2147483647, Math.max(1, nextExpiry - Date.now()));
    const timer = window.setTimeout(() => setNow(Date.now()), delay);
    return () => window.clearTimeout(timer);
  }, [nextExpiry, now]);
  useEffect(() => {
    if (paused || focused || hovered || job || creatives.length < 2) return;
    const timer = window.setInterval(() => setIndex(i => i + 1), 8000);
    return () => window.clearInterval(timer);
  }, [paused, focused, hovered, job, creatives.length]);
  if (!inventory || inventory.country !== country) return null;
  const item = creatives[index % creatives.length];
  return <><aside className={"banner-slot banner-" + item.theme} aria-label={t("Advertising")}
    onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}
    onFocus={() => setFocused(true)} onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setFocused(false); }}>
    <BannerArt theme={item.theme} />
    <div className="banner-copy"><span className="banner-label">{ads.length ? item.label : known(item.label)}</span>
      <h2>{item.title}</h2><p>{ads.length ? item.details : known(item.details)}</p>
      {item.job ? <button className="banner-action" onClick={() => setJob({ id: item.job!, title: item.title, company: ads.find(a => a.id === item.id)?.company })}>{known(item.action)} →</button>
        : <a className="banner-action" href={item.url} target="_blank" rel={(ads.length ? "sponsored " : "") + "noopener noreferrer"}>{known(item.action)} ↗</a>}</div>
    {creatives.length > 1 && <div className="banner-buttons">
      <button aria-label={t("Previous banner")} onClick={() => setIndex(i => (i % creatives.length + creatives.length - 1) % creatives.length)}>‹</button>
      <button aria-label={t(paused ? "Play banner rotation" : "Pause banner rotation")} onClick={() => setPaused(!paused)}>{paused ? "▷" : "Ⅱ"}</button>
      <button aria-label={t("Next banner")} onClick={() => setIndex(i => i + 1)}>›</button>
    </div>}
  </aside>{job && <JobModal job={job} onClose={() => setJob(null)} />}</>;
}
