import { useLocale } from "../i18n/locale";
import { useEffect, useState, type FormEvent } from "react";
import { ApiError, gatewayReadDelay, type Country } from "../api";
import { useAuth } from "../context/auth";
import { countryName } from "../data/locations";
import { useResource } from "../hooks/useResource";
import { date, downloadPdf, errorText, getCandidates, getOffers, getPlacements, money, privateRequest, type Offer, type Plan, type Placement } from "../market";
import CopyJobLink from "./CopyJobLink";
import AuthDialog, { type AuthMode } from "./AuthDialog";

function ListingForm({ plan, countries, draft, onCancel, onSave, onConflict }: {
  plan: Plan; countries: Country[]; draft?: Placement; onCancel: () => void; onSave: () => void; onConflict: () => void;
}) {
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
      <label>{t(banner ? "Banner headline" : "Job title")}<input name="title" defaultValue={draft?.title} required maxLength={120} /></label>
      <label>{t(banner ? "Advertiser" : "Company")}<input name="company" defaultValue={draft?.company} autoComplete="organization" required maxLength={120} /></label>
      <label>{t(banner ? "Audience" : "Country or territory")}<select name="country" required={!banner} defaultValue={draft?.country ?? ""}>
        <option value="">{t(banner ? "Worldwide" : "Choose location")}</option>
        {countries.map(c => <option key={c.code} value={c.code}>{countryName(c.name, c.code, language)}</option>)}</select></label>
      {banner ? <label>{t("Destination URL")}<input name="url" defaultValue={draft?.url ?? ""} type="url" placeholder="https://" required maxLength={2048} /></label>
        : <><label>{t("Region or city")}<input name="region" defaultValue={draft?.region} required maxLength={120} /></label>
          <label>{t("Pay range (optional)")}<input name="salary_text" defaultValue={draft?.salary_text} placeholder={t("e.g. USD 65,000–80,000 per year")} maxLength={120} /></label></>}
      <label className="full-span">{t(banner ? "Banner message" : "Job description")}<textarea rows={banner ? 2 : 5} name="description" defaultValue={draft?.description} required maxLength={banner ? 180 : 12000} /></label>
      <div className="form-footer full-span"><span>{known(plan.name)} · {money(draft?.amount ?? plan.amount, language)} · {t("{count} days", { count: draft?.days ?? plan.days })}</span>
        {draft && <button type="button" className="text-button" onClick={onCancel}>{t("Cancel edit")}</button>}
        <button className="primary-button" disabled={busy}>{t(busy ? "Saving…" : draft ? "Save changes" : "Save draft")}</button></div>
      {error && <p className="error-text full-span" role="alert">{feedback(error.text)}
        {error.conflict && <>{" "}{t("Copy any edits you want to keep before choosing “{cancel}”. Then check “{placements}” for the latest version.",
          { cancel: t("Cancel edit"), placements: t("My placements") })}</>}
      </p>}
    </form></section>;
}

function Candidates({ order }: { order: Placement }) {
  const { t, language, feedback } = useLocale();
  const records = useResource(getCandidates, order.id);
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

function MyPlacements({ identity, offers, version, editingId, onEdit, onModeChanged }: {
  identity: string; offers?: Offer; version: number; editingId?: string; onEdit: (order: Placement) => void; onModeChanged: () => void;
}) {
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
    {returned === "return" && <p className="muted">{t("Payment status updates here after Stripe confirms the order.")}</p>}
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
          {o.job_id && <button className="secondary-button" aria-expanded={selected === o.id} onClick={() => setSelected(selected === o.id ? "" : o.id)}>{t("Applicants")}</button>}
          {o.status === "active" && <button className="text-button" disabled={!!busy} onClick={() => void action(o, "close")}>{t("End placement")}</button>}</div>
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
    <header className="page-heading"><h1>{t("For employers & advertisers")}</h1><p>{t("Post a job, feature an opening, or sponsor the board. Each placement is a one-time purchase in USD.")}</p></header>
    {offers.failed ? <button className="secondary-button" onClick={offers.retry}>{t("Retry pricing")}</button> : !offers.data && <p role="status">{t("Loading plans…")}</p>}
    {catalog && <>
      <div className="tier-grid" role="group" aria-label={t("Choose a placement")}>{catalog.plans.map(p =>
        <button key={p.id} className="tier" aria-pressed={p.id === plan?.id} onClick={() => choosePlan(p.id)}>
          <span className="tier-name">{known(p.name)}</span><strong>{money(p.amount, language)}</strong><span className="tier-duration">{t("{count} days", { count: p.days })}</span><p>{known(p.description)}</p>
        </button>)}</div>
      <details className="employer-howto"><summary>{t("How it works")}</summary><ul>
        <li>{t("Save your listing as a draft. You can edit it until you pay.")}</li>
        <li>{t("Your placement goes live as soon as Stripe confirms the payment, and runs for the days shown.")}</li>
        <li>{t("Applications and résumés arrive in My placements. Your invoice or receipt is there too.")}</li>
        <li>{t("You can ask for a refund within 24 hours of purchase by emailing support@ijoboard.com. A refunded placement ends.")}</li>
        <li>{t("You can end a placement early. After the first 24 hours, unused time is not refunded.")}</li>
      </ul></details>
      {offers.data && !offers.data.public_preview && !offers.data.checkout_ready && <p className="merchant-note">{t("Checkout is awaiting merchant setup. Employers can save drafts now.")}</p>}
      {offers.data?.checkout_mode === "test" && <p className="merchant-note" role="status">{t("Stripe test mode is active. Use a test payment method. No money is collected.")}</p>}
      {previousOffers && offers.data?.checkout_mode === "live" && <p className="merchant-note" role="alert">{t("Checkout is now live. Paying will charge your payment method.")}</p>}
      {catalog.public_preview ? <p className="merchant-note">{t("Employer accounts and paid placements will open after the public preview.")}</p> : user?.role === "employer" && plan ? <>
        <ListingForm key={draft?.id ?? plan.id} plan={plan} draft={draft} countries={countries}
          onCancel={() => {
            setDraft(undefined);
            document.getElementById("my-placements")?.scrollIntoView({ block: "start" });
          }}
          onConflict={() => setVersion(v => v + 1)} onSave={() => {
            setVersion(v => v + 1); setDraft(undefined); setMessage("Draft saved to My placements.");
            document.getElementById("my-placements")?.scrollIntoView({ block: "start" });
          }} />
        {message && <p className="feedback" role="status">{feedback(message)}</p>}
        <MyPlacements identity={String(user.id)} offers={offers.data} version={version} editingId={draft?.id} onModeChanged={refreshMode} onEdit={order => {
          // Scrolling back to an open editor must preserve the version its inputs came from.
          if (draft?.id !== order.id) { setSelected(order.plan); setDraft(order); setMessage(""); }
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
