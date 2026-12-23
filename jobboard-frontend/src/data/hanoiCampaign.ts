// Keep the original placement while the visitor browses within this document.
// A reload starts a new visit. Nothing is stored in the browser.
function landingPlacement(search: string) {
  const query = new URLSearchParams(search);
  if (query.get("country") !== "VN" || query.get("utm_campaign") !== "hanoi_jobs") return null;
  const source = query.get("utm_source"), medium = query.get("utm_medium"), content = query.get("utm_content");
  let placement: string;
  if (source === "facebook" && medium === "organic_social" && (content === "page" || content === "group")) {
    placement = content;
  } else if (source === "dav_alumni" && medium === "referral" && query.get("job") === "172036" && !content) {
    placement = "dav-alumni";
  } else return null;
  return query.has("ijb_test") ? "test-" + placement : placement;
}

const placement = landingPlacement(window.location.search);
const vacancy = "https://dfatcareers.nga.net.au/?jati=fa83f2a6-bbdb-b881-4d89-ed917ffbd96a";
type CampaignEvent = "vacancy_view" | "employer_click";
const sent = new Set<CampaignEvent>();

export function recordHanoiEvent(event: CampaignEvent, source?: string | null, applyUrl?: string) {
  if (!placement || source !== "dfatvn" || applyUrl?.toLowerCase() !== vacancy || sent.has(event)) return;
  sent.add(event);
  // The employer link always works independently of this best-effort signal.
  void fetch(`/api/campaigns/hanoi_jobs/${placement}/${event}`, {
    method: "POST", mode: "same-origin", credentials: "same-origin", keepalive: true,
    headers: { "X-iJobBoard-Event": "1" }, referrerPolicy: "origin",
  }).catch(() => {});
}
