"""Nouméa positions published by the government's own civil-service HR directorate."""
import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from utils.feed_common import PublisherHTTPError, PublisherRateLimit, fetch_response, mailbox_digest
from utils.notice_documents import page, pdf_text, plain, restricted

DATASET = "avis-de-vacances-de-poste-avp-drhfpnc"
API = "https://data.gouv.nc/api/explore/v2.1/catalog/datasets/" + DATASET
PORTAL = "https://drhfpnc.gouv.nc/avis-vacances-postes-AVP"
NOTICES = "https://drhfpnc.gouv.nc/sites/default/files/"
FORM = "https://drhfpnc.gouv.nc/sites/default/files/atoms/files/recrutement_-_fiche_de_renseignements_candidature_vf_0.pdf"
ZONE = ZoneInfo("Pacific/Noumea")
# SHA-256 of the DRHFPNC application mailbox (utils.feed_common.mailbox_digest), kept instead of the address.
MAILBOX = "8734b25170bfd665f0a05d17d0b718c6c13c051b7b1ed19a7171dbf371839b5d"
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
WHERE = ("statut='PUBLIE' AND communique=0 AND libellecollectivite='Nouvelle-Calédonie' "
         "AND acronymedirection='DRHFPNC' AND lieutravail='Nouméa'")
FIELDS = ("id,numero,libelleposte,libellecollectivite,acronymedirection,lieutravail,"
          "statut,communique,datemiseenligne,datecloture,url_pdf")


def published_rows():
    seen = set()
    expected = None
    while expected is None or len(seen) < expected:
        params = {"select": FIELDS, "where": WHERE, "limit": 100, "order_by": "id ASC", "offset": len(seen)}
        with fetch_response(API + "/records", params=params) as response:
            result = response.json()
        total, rows = result["total_count"], result["results"]
        if (type(total) is not int or total < 0 or not isinstance(rows, list)
                or (expected is not None and total != expected)
                or len(rows) != min(100, total - len(seen))):
            raise ValueError("Incomplete New Caledonia vacancy edition")
        expected = total
        for row in rows:
            ref = row["id"]
            if type(ref) is not int or ref <= 0 or ref in seen:
                raise ValueError("Invalid or repeated New Caledonia vacancy identifier")
            seen.add(ref)
            yield row


def active_document(url):
    try:
        return " ".join(pdf_text(url).split())
    except PublisherHTTPError as error:
        if error.status in {301, 302, 303, 307, 308, 404, 410}:
            return ""
        raise
    except PublisherRateLimit:
        raise
    except ValueError:
        # A removed PDF can return an HTML page with HTTP 200.
        return ""


def verified_job(row, originals, now):
    if (row["statut"] != "PUBLIE" or row["communique"] != 0 or row["acronymedirection"] != "DRHFPNC"
            or row["libellecollectivite"] != "Nouvelle-Calédonie" or row["lieutravail"] != "Nouméa"):
        return None
    closes = date.fromisoformat(row["datecloture"])
    if not date.fromisoformat(row["datemiseenligne"]) <= now.date() < closes:
        return None
    attachment = row.get("url_pdf") or {}
    key = attachment.get("id") or ""
    if not re.fullmatch(r"[0-9a-f]{32}", key) or attachment.get("url") != API + "/files/" + key:
        return None
    name = attachment.get("filename") or ""
    if not re.fullmatch(rf"Avp-{row['id']}-c\d+\.pdf", name):
        return None
    original = originals.get(name)
    title = row["libelleposte"]
    if (original is None or plain(original.select_one(".col-intitule")) != title
            or plain(original.select_one(".col-direction")) != "DRHFPNC"
            or plain(original.select_one(".col-employeur")) != "GNC NC"
            or plain(original.select_one(".col-dateCloture")) != closes.strftime("%d/%m/%Y")):
        return None
    ref = (row["numero"] or "").split("/")[0]
    if not re.fullmatch(r"\d{2}-" + str(row["id"]), ref):
        return None
    url = NOTICES + "avp_" + original["data-pdf"] + ".pdf"
    document = active_document(url)
    cover, _, instructions = document.partition("POUR RÉPONDRE À CETTE OFFRE")
    deadline = rf"Date limite de candidature\s*:\s*(?:\w+\s+)?0?{closes.day}(?:er)? {MONTHS[closes.month - 1]} {closes.year}\b"
    reference = re.search(r"Référence\s*:\s*(" + ref + r"(?:/MPRH)?)\s+du\b", cover)
    if (not cover.startswith(title + " Référence") or not reference
            or not re.search(r"Lieu de travail\s*:\s*Nouméa\s+Date de dépôt", cover)
            or not re.search(deadline, cover, re.I) or not any(mailbox_digest(found) == MAILBOX for found in re.findall(r"\bmail\s*:\s*([\w.+-]+@[\w-]+(?:\.[\w-]+)+)", instructions, re.I))
            or "fiche de renseignements" not in instructions.casefold() or restricted(document)):
        return None
    return {"id": str(row["id"]), "title": title, "company": "Gouvernement de la Nouvelle-Calédonie · DRHFPNC",
            "country": "New Caledonia", "region": "Nouméa", "apply_url": url,
            "description": f"Référence {reference[1]}. Les conditions de recrutement, les pièces à fournir et les modalités de candidature figurent dans l’avis officiel.",
            "expires_at": int(datetime.combine(closes, time.min, ZONE).timestamp())}


def fetch_new_caledonia():
    with fetch_response(API) as response:
        dataset = response.json()
    if dataset["dataset_id"] != DATASET:
        raise ValueError("Unrecognized New Caledonia dataset")
    meta = dataset["metas"]["default"]
    if meta["license"] != "Licence Ouverte v2.0":
        return
    updated = datetime.fromisoformat(meta["modified"]).astimezone(ZONE).date().isoformat()
    portal = page(PORTAL)
    listing = portal.select_one("#avp-list")
    if not listing or "Date de clôture" not in plain(listing.select_one("table tr")):
        raise ValueError("Unrecognized New Caledonia recruitment index")
    originals = {"Avp-" + tr["data-pdf"] + ".pdf": tr for tr in listing.select("tr.items-row[data-pdf]")}
    rows = list(published_rows())
    if not rows or not originals or not portal.find("a", href=FORM):
        return
    form = active_document(FORM).casefold()
    if "fiche de renseignements" not in form or "poste sur lequel vous candidatez" not in form:
        return
    now = datetime.now(ZONE)
    for row in rows:
        job = verified_job(row, originals, now)
        if job:
            yield {**job, "source_date": updated}
