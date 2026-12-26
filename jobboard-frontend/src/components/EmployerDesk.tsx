import { useLocale } from "../i18n/locale";
import { useEffect, useState, type FormEvent } from "react";
import { ApiError, gatewayReadDelay, type Country } from "../api";
import { useAuth } from "../context/auth";
import { countryName } from "../data/locations";
import { useResource } from "../hooks/useResource";
import { date, downloadPdf, errorText, getCandidates, getOffers, getPlacements, money, privateRequest, type Offer, type Plan, type Placement } from "../market";
import CopyJobLink from "./CopyJobLink";
import AuthDialog, { type AuthMode } from "./AuthDialog";

function ListingForm({ plan, countries, draft, template, onCancel, onSave, onConflict }: {
  plan: Plan; countries: Country[]; draft?: Placement; template?: Placement; onCancel: () => void; onSave: () => void; onConflict: () => void;
}) {
  // "Post again" starts a new draft from an earlier placement's wording.
  const source = draft ?? template;
  const { t, known, language, feedback } = useLocale();
  const banner = plan.id === "sponsor";
  const [error, setError] = useState<{ text: string; conflict: boolean }>();
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    setBusy(true); setError(undefined);
    try {
      await privateRequest(draft ? "/placements/" + draft.id : "/placements", draft ? "PUT" : "POST",
        { ...data, plan: plan.id }, { ifMatch: draft?.draft_version });
      form.reset(); onSave();
    } catch (e) {
      const conflict = !!draft && e instanceof ApiError && [409, 412].includes(e.status);
      setError({ text: conflict && e.status === 412 ? "This placement has changed." : errorText(e), conflict });
      if (conflict) onConflict();
    } finally { setBusy(false); }
  }
  return <section className="market-panel" id="placement-editor"><h2>{t(draft ? "Edit draft" : banner ? "Create a banner" : "Create a job listing")}</h2>
    <form className="auth-form employer-form" onSubmit={submit}>
      <label>{t(banner ? "Banner headline" : "Job title")}<input name="title" defaultValue={source?.title} required maxLength={120} /></label>
      <label>{t(banner ? "Advertiser" : "Company")}<input name="company" defaultValue={source?.company} autoComplete="organization" required maxLength={120} /></label>
      <label>{t(banner ? "Audience" : "Country or territory")}<select name="country" required={!banner} defaultValue={source?.country ?? ""}>
        <option value="">{t(banner ? "Worldwide" : "Choose location")}</option>
        {countries.map(c => ({ code: c.code, name: countryName(c.name, c.code, language) }))
          .sort((a, b) => a.name.localeCompare(b.name, language))
          .map(c => <option key={c.code} value={c.code}>{c.name}</option>)}</select></label>
      {banner ? <label>{t("Destination URL")}<input name="url" defaultValue={source?.url ?? ""} type="url" placeholder="https://" required maxLength={2048} /></label>
        : <><label>{t("Region or city")}<input name="region" defaultValue={source?.region} required maxLength={120} /></label>
          <label>{t("Pay range (optional)")}<input name="salary_text" defaultValue={source?.salary_text} placeholder={t("e.g. USD 65,000–80,000 per year")} maxLength={120} /></label></>}
      <label className="full-span">{t(banner ? "Banner message" : "Job description")}<textarea rows={banner ? 2 : 5} name="description" defaultValue={source?.description} required maxLength={banner ? 180 : 12000} /></label>
      <div className="form-footer full-span"><span>{known(plan.name)} · {money(draft?.amount ?? plan.amount, language)} · {t("{count} days", { count: draft?.days ?? plan.days })}</span>
        {source && <button type="button" className="text-button" onClick={onCancel}>{t("Cancel edit")}</button>}
        <button className="primary-button" disabled={busy}>{t(busy ? "Saving…" : draft ? "Save changes" : "Save draft")}</button></div>
      {error && <p className="error-text full-span" role="alert">{feedback(error.text)}
        {error.conflict && <>{" "}{t("Copy any edits you want to keep before choosing “{cancel}”. Then check “{placements}” for the latest version.",
          { cancel: t("Cancel edit"), placements: t("My placements") })}</>}
      </p>}
    </form></section>;
}

function Candidates({ order }: { order: Placement }) {
  const { t, language, feedback } = useLocale();
  const records = useResource(getCandidates, order.id, undefined, gatewayReadDelay);
  const [error, setError] = useState("");
  async function download(id: string, filename: string) {
    setError("");
    try {
      await downloadPdf("/placements/" + order.id + "/applications/" + id + "/resume", filename);
    } catch (e) {
      setError(errorText(e));
      if (e instanceof ApiError && e.status === 404) records.retry();
    }
  }
  return <section className="candidates"><h3>{t("Applicants for {title}", { title: order.title })}</h3>
    {records.failed ? <button className="text-button" onClick={records.retry}>{t("Retry")}</button> : !records.data ? <p>{t("Loading applicants…")}</p>
      : !records.data.length ? <p className="muted">{t("No applications yet.")}</p> : <ul>{records.data.map(a => <li key={a.id}>
        <strong>{a.name}</strong> · <a href={"mailto:" + a.email}>{a.email}</a> · {date(a.created_at, language)}
        <button className="detail-link" onClick={() => void download(a.id, a.filename)}>{t("Download {filename}", { filename: a.filename })}</button>
      </li>)}</ul>}
    {error && <p className="error-text" role="alert">{feedback(error)}</p>}
  </section>;
}

function LiveListingEdit({ order, onDone }: { order: Placement; onDone: (saved: boolean) => void }) {
  const { t, feedback } = useLocale();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      await privateRequest("/placements/" + order.id + "/listing", "PUT", Object.fromEntries(new FormData(event.currentTarget)));
      onDone(true);
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  return <form className="auth-form live-edit" onSubmit={submit}>
    <p className="muted">{t("You can correct the description, place and pay while the listing runs. The title, company and country stay as purchased.")}</p>
    <label>{t("Region or city")}<input name="region" defaultValue={order.region} required maxLength={120} /></label>
    <label>{t("Pay range (optional)")}<input name="salary_text" defaultValue={order.salary_text} maxLength={120} /></label>
    <label className="full-span">{t("Description")}<textarea name="description" defaultValue={order.description} required maxLength={12000} rows={8} /></label>
    <div className="record-actions"><button className="primary-button" disabled={busy}>{busy ? t("Please wait…") : t("Save changes")}</button>
      <button type="button" className="text-button" disabled={busy} onClick={() => onDone(false)}>{t("Cancel edit")}</button></div>
    {error && <p className="error-text" role="alert">{feedback(error)}</p>}
  </form>;
}

function MyPlacements({ identity, offers, version, editingId, onEdit, onRepeat, onModeChanged }: {
  identity: string; offers?: Offer; version: number; editingId?: string; onEdit: (order: Placement) => void;
  onRepeat: (order: Placement) => void; onModeChanged: () => void;
}) {
  const [liveEdit, setLiveEdit] = useState("");
  const { t, language, known, feedback } = useLocale();
  const orders = useResource(getPlacements, identity + "/" + version, undefined, gatewayReadDelay);
  const [selected, setSelected] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  // Another tab can retry the same order between reads without this tab ever seeing the draft.
  const [message, setMessage] = useState<{ text: string; checkout?: { id: string; attempt: number } }>();
  const [poll, setPoll] = useState(0);
  const returned = new URLSearchParams(window.location.search).get("checkout");
  const pending = orders.data?.some(o => o.status === "pending");
  const retryOrders = orders.retry;
  useEffect(() => {
    if (returned !== "return" || !pending || poll >= 6) return;
    const timer = window.setTimeout(() => { setPoll(v => v + 1); retryOrders(); }, 4000);
    return () => window.clearTimeout(timer);
  }, [returned, pending, poll, retryOrders]);
  async function openBilling(order?: Placement) {
    setBusy("billing"); setError(""); setMessage(undefined);
    try {
      const path = order ? "/placements/" + order.id + "/payment-document" : "/billing/portal";
      const result = await privateRequest<{url: string}>(path, order ? "GET" : "POST");
      const target = new URL(result.url);
      const origins = order ? ["https://invoice.stripe.com", "https://pay.stripe.com"] : ["https://billing.stripe.com"];
      if (!origins.includes(target.origin) || target.username || target.password) throw new Error("Could not verify the billing address.");
      window.location.assign(target.href);
    } catch (e) { setError(errorText(e)); } finally { setBusy(""); }
  }
  async function action(o: Placement, name: "checkout" | "close") {
    if (name === "close" && !window.confirm(t("End this paid placement now? It will disappear from the board and unused time will be lost."))) return;
    setBusy(o.id); setError(""); setMessage(undefined);
    try {
      const purchase = name === "checkout" ? { checkout_mode: offers?.checkout_mode } : undefined;
      const result = await privateRequest<{ url?: string; message?: string; checkout_attempt?: number }>(
        "/placements/" + o.id + "/" + name, "POST", purchase, { ifMatch: name === "checkout" ? o.draft_version : undefined });
      if (result.url) {
        const target = new URL(result.url);
        if (target.origin !== "https://checkout.stripe.com") throw new Error("Could not verify the checkout address.");
        window.location.assign(target.href);
      } else if (name === "close") {
        setMessage({ text: result.message ?? "Placement closed." });
      } else if (result.message && typeof result.checkout_attempt === "number") {
        setMessage({ text: result.message, checkout: { id: o.id, attempt: result.checkout_attempt } });
      }
    } catch (e) {
      if (e instanceof ApiError && e.code === "checkout_mode_changed") onModeChanged();
      else setError(errorText(e));
    } finally { orders.retry(); setBusy(""); }
  }
  return <section className="market-panel" id="my-placements"><div className="panel-title"><h2>{t("My placements")}</h2>
    <div className="record-actions">{offers?.billing_portal_ready && orders.data?.some(o => o.has_payment_document) &&
      <button className="secondary-button" disabled={!!busy} onClick={() => void openBilling()}>{t("Billing history")}</button>}
      <button className="text-button" onClick={orders.retry}>{t("Refresh")}</button></div></div>
    {returned === "return" && (pending || !orders.data?.some(o => o.status === "active")
      ? <p className="muted">{t("Payment status updates here after Stripe confirms the order.")}</p>
      : <p className="feedback" role="status">{t("Payment confirmed. Your listing is live on the board.")}</p>)}
    {returned === "cancel" && !!orders.data?.length && <p className="muted">{t("You left checkout. Check your placement status below.")}</p>}
    {error && <p className="error-text" role="alert">{feedback(error)}</p>}
    {message && !message.checkout && <p className="feedback" role="status">{feedback(message.text)}</p>}
    {orders.failed ? <p role="alert">{t("Placements could not be loaded.")}</p> : !orders.data ? <p>{t("Loading placements…")}</p> : !orders.data.length
      ? <p className="muted">{t("Your drafts, purchases, and applicants will appear here.")}</p> :
      <ul className="records">{orders.data.map(o => <li key={o.id}>
        <div className="panel-title"><strong>{o.title}</strong><span className="order-status">{known(o.status === "test_paid" ? "Test payment" : o.status)}</span></div>
        <p>{o.company} · {known(o.plan)} · {money(o.amount, language)} · {t("{count} days", { count: o.days })}{o.ends_at ? " · " + t("Ends {date}", { date: date(o.ends_at, language) }) : ""}</p>
        {o.checkout_hold && ["draft", "pending"].includes(o.status) && <p>{feedback(o.checkout_hold)}</p>}
        {message?.checkout?.id === o.id && o.status === "pending" && message.checkout.attempt === o.checkout_attempt &&
          <p className="feedback" role="status">{feedback(message.text)}</p>}
        <div className="record-actions">{o.status === "draft" &&
          <button className="secondary-button" disabled={!!busy} onClick={() => { setError(""); onEdit(o); }}>{t("Edit draft")}</button>}
          {["draft", "pending"].includes(o.status) &&
          <button className="primary-button" disabled={editingId === o.id || !offers?.checkout_ready || !offers.checkout_mode || !!o.checkout_hold || !!busy}
            onClick={() => void action(o, "checkout")}>{t("Pay {amount}", { amount: money(o.amount, language) })}</button>}
          {o.has_payment_document && <button className="secondary-button" disabled={!!busy} onClick={() => void openBilling(o)}>{t("Invoice or receipt")}</button>}
          {o.status === "active" && o.job_id && o.country && <CopyJobLink id={o.job_id} country={o.country} />}
          {o.job_id && <button className="secondary-button" aria-expanded={selected === o.id} onClick={() => setSelected(selected === o.id ? "" : o.id)}>{typeof o.applications === "number" ? t("Applicants ({count})", { count: o.applications }) : t("Applicants")}</button>}
          {o.status === "active" && o.job_id && <button className="secondary-button" aria-expanded={liveEdit === o.id}
            onClick={() => setLiveEdit(liveEdit === o.id ? "" : o.id)}>{t("Edit listing")}</button>}
          {["expired", "closed", "reversed"].includes(o.status) && <button className="secondary-button" disabled={!!busy}
            onClick={() => onRepeat(o)}>{t("Post again")}</button>}
          {o.status === "active" && <button className="text-button" disabled={!!busy} onClick={() => void action(o, "close")}>{t("End placement")}</button>}</div>
        {o.status === "active" && o.starts_at && Date.now() / 1000 < o.starts_at + 86400 &&
          <p className="muted">{t("You can ask for a refund within 24 hours of purchase by emailing support@ijoboard.com. A refunded placement ends.")}</p>}
        {/* "Reversed" covers a full refund and a payment dispute; the badge alone doesn't say what happened. */}
        {o.status === "reversed" &&
          <p className="muted">{t("The payment for this placement was refunded or reversed, so it has ended. Applications you received stay here.")}</p>}
        {liveEdit === o.id && <LiveListingEdit order={o} onDone={saved => {
          setLiveEdit(""); if (saved) { setMessage({ text: "Listing updated." }); orders.retry(); }
        }} />}
        {o.job_id && !["draft", "pending", "active"].includes(o.status) &&
          <p className="muted">{t("Applications stay here for 12 months after the listing ends.")}</p>}
        {selected === o.id && <Candidates order={o} />}
      </li>)}</ul>}
  </section>;
}

export default function EmployerDesk({ countries }: { countries: Country[] }) {
  const { t, language, known, feedback } = useLocale();
  const { user } = useAuth();
  const offers = useResource(getOffers, "all", undefined, gatewayReadDelay);
  const [previousOffers, setPreviousOffers] = useState<Offer>();
  const catalog = offers.data ?? previousOffers;
  const [selected, setSelected] = useState(() => new URLSearchParams(window.location.search).get("plan") ?? "standard");
  const [auth, setAuth] = useState<AuthMode | null>(null);
  const [draft, setDraft] = useState<Placement>();
  const [template, setTemplate] = useState<Placement>();
  const [version, setVersion] = useState(0);
  const [message, setMessage] = useState("");
  const plan = catalog?.plans.find(p => p.id === selected) ?? catalog?.plans[0];
  function refreshMode() {
    setPreviousOffers(offers.data);
    offers.retry();
  }
  function choosePlan(id: string) {
    const location = new URL(window.location.href);
    location.searchParams.set("plan", id);
    window.history.replaceState(null, "", location.pathname + location.search);
    setSelected(id); setDraft(undefined); setMessage("");
  }
  return <div className="employer-desk">
    <header className="page-heading"><h1>{t("For employers & advertisers")}</h1><p>{t("Post a job, feature an opening, or sponsor the board. Each placement is a one-time purchase in USD.")}</p>
      {/* On a phone My placements sits below the plans and the listing form, about two screens down. */}
      {user?.role === "employer" && catalog && !catalog.public_preview &&
        <button className="text-button" onClick={() => document.getElementById("my-placements")?.scrollIntoView({ block: "start" })}>{t("Go to my placements and applicants")}</button>}</header>
    {offers.failed ? <button className="secondary-button" onClick={offers.retry}>{t("Retry pricing")}</button> : !offers.data && <p role="status">{t("Loading plans…")}</p>}
    {catalog && <>
      <div className="tier-grid" role="group" aria-label={t("Choose a placement")}>{catalog.plans.map(p =>
        <button key={p.id} className="tier" aria-pressed={p.id === plan?.id} onClick={() => choosePlan(p.id)}>
          <span className="tier-name">{known(p.name)}</span><strong>{money(p.amount, language)}</strong><span className="tier-duration">{t("{count} days", { count: p.days })}</span><p>{known(p.description)}</p>
        </button>)}</div>
      <p className="muted">{t("Standard listings appear with the newest jobs in their location and move down as newer jobs arrive. Featured and Spotlight listings stay above them for their whole run.")}</p>
      <details className="employer-howto"><summary>{t("How it works")}</summary><ul>
        <li>{t("Save your listing as a draft. You can edit it until you pay.")}</li>
        <li>{t("Your placement goes live as soon as Stripe confirms the payment, and runs for the days shown.")}</li>
        <li>{t("Your listing appears on the board for the country you choose. Anyone can see its title, location, pay and opening lines, and a free account shows the full listing.")}</li>
        <li>{t("Applications and résumés arrive in My placements. Your invoice or receipt is there too.")}</li>
        <li>{t("Applicants need a free account and a PDF résumé. You see each applicant’s name, email address and résumé.")}</li>
        <li>{t("We don’t email you when someone applies yet, so check My placements.")}</li>
        <li>{t("People who live in the EU, the UK, Iceland, Liechtenstein, Norway or Vietnam see your listing’s opening lines but can’t apply through iJobBoard yet.")}</li>
        <li>{t("You can ask for a refund within 24 hours of purchase by emailing support@ijoboard.com. A refunded placement ends.")}</li>
        <li>{t("You can end a placement early. After the first 24 hours, unused time is not refunded.")}</li>
      </ul></details>
      {!!catalog.checkout_held_countries?.length && <p className="merchant-note">{t("Job listings in {countries} can be saved as drafts but can’t be bought yet, while our launch review there is open. Sponsor banners are not affected.", {
        countries: catalog.checkout_held_countries.map(code => countryName(countries.find(c => c.code === code)?.name ?? code, code, language)).join(", ") })}</p>}
      {offers.data && !offers.data.public_preview && !offers.data.checkout_ready && <p className="merchant-note">{t("Checkout is awaiting merchant setup. Employers can save drafts now.")}</p>}
      {offers.data?.checkout_mode === "test" && <p className="merchant-note" role="status">{t("Stripe test mode is active. Use a test payment method. No money is collected.")}</p>}
      {previousOffers && offers.data?.checkout_mode === "live" && <p className="merchant-note" role="alert">{t("Checkout is now live. Paying will charge your payment method.")}</p>}
      {catalog.public_preview ? <p className="merchant-note">{t("Employer accounts and paid placements will open after the public preview.")}</p> : user?.role === "employer" && plan ? <>
        <ListingForm key={draft?.id ?? (template ? "again-" + template.id : plan.id)} plan={plan} draft={draft} template={template} countries={countries}
          onCancel={() => {
            setDraft(undefined); setTemplate(undefined);
            document.getElementById("my-placements")?.scrollIntoView({ block: "start" });
          }}
          onConflict={() => setVersion(v => v + 1)} onSave={() => {
            setVersion(v => v + 1); setDraft(undefined); setTemplate(undefined); setMessage("Draft saved to My placements.");
            document.getElementById("my-placements")?.scrollIntoView({ block: "start" });
          }} />
        {message && <p className="feedback" role="status">{feedback(message)}</p>}
        <MyPlacements identity={String(user.id)} offers={offers.data} version={version} editingId={draft?.id} onModeChanged={refreshMode} onEdit={order => {
          // Scrolling back to an open editor must preserve the version its inputs came from.
          if (draft?.id !== order.id) { setSelected(order.plan); setDraft(order); setTemplate(undefined); setMessage(""); }
          document.getElementById("placement-editor")?.scrollIntoView({ block: "start" });
        }} onRepeat={order => {
          setSelected(order.plan); setDraft(undefined); setTemplate(order); setMessage("");
          document.getElementById("placement-editor")?.scrollIntoView({ block: "start" });
        }} />
      </> : user ? <p className="market-panel">{t("You’re signed in as a job seeker. Use an employer account to post a listing or sponsor a banner.")}</p> :
        <div className="market-panel employer-signin"><div><h2>{t("Start a placement")}</h2><p>{t("Save a draft in your employer account, then check out when you’re ready.")}</p></div>
          <div className="record-actions"><button className="primary-button" onClick={() => setAuth("register")}>{t("Create employer account")}</button>
            <button className="secondary-button" onClick={() => setAuth("login")}>{t("Log in")}</button></div></div>}
    </>}
    {auth && <AuthDialog role="employer" mode={auth} onClose={() => setAuth(null)} />}
  </div>;
}
