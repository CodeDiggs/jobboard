"""Vacancy inventories published through the providers' open-data portals."""
import csv
import io
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryFile
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import ijson
from flask import current_app, has_app_context

from utils.french_territorial_notices import TERRITORIES, territory_code, verify_territorial_links
from utils.feed_common import date_iso, end_of_day, fetch_response, pay_range, public_url
from utils.taiwan_pay import regular_monthly_minimum

NYC_URL = "https://data.cityofnewyork.us/resource/kpav-sd4t.json"
LV_URL = "https://data.gov.lv/dati/api/3/action/datastore_search"
CZ_URL = "https://data.mpsv.cz/od/soubory/volna-mista/volna-mista.json"
CZ_DISTRICTS_URL = "https://data.mpsv.cz/od/soubory/ciselniky/okresy.json"
# MPSV's kraje codelist (stable IDs, with NUTS 3 codes CZ010 to CZ080).
CZ_REGIONS = {
    "Kraj/19": "Hlavní město Praha", "Kraj/27": "Středočeský kraj", "Kraj/35": "Jihočeský kraj",
    "Kraj/43": "Plzeňský kraj", "Kraj/51": "Karlovarský kraj", "Kraj/60": "Ústecký kraj",
    "Kraj/78": "Liberecký kraj", "Kraj/86": "Královéhradecký kraj", "Kraj/94": "Pardubický kraj",
    "Kraj/108": "Kraj Vysočina", "Kraj/116": "Jihomoravský kraj", "Kraj/124": "Olomoucký kraj",
    "Kraj/132": "Moravskoslezský kraj", "Kraj/141": "Zlínský kraj",
}
# Only these modes may show where the job is. "anosp" publishes without employer details.
CZ_PLACE_MODES = {"ZverejnovatVpm/ano", "ZverejnovatVpm/anoeu"}
TW_URL = "https://apiservice.mol.gov.tw/OdService/download/A17000000J-030144-nkP"
FR_CATALOG = "https://www.data.gouv.fr/api/1/datasets/les-offres-diffusees-sur-choisir-le-service-public/"
FR_START = "Date de début de publication par défaut"
FR_END = "Date de fin de publication par défaut"


def today(zone):
    return datetime.now(ZoneInfo(zone)).date()


def fetch_nyc():
    where = {"$where": "posting_type='External'"}
    def count():
        with fetch_response(NYC_URL, params={**where, "$select": "count(*) as total"}) as response:
            return int(response.json()[0]["total"])
    total = count()
    seen = set()
    day = today("America/New_York")
    for offset in range(0, total, 1000):
        params = {**where, "$select": ":id as row_id,job_id,business_title,agency,salary_range_from,salary_range_to,salary_frequency,post_until",
                  "$order": ":id", "$limit": 1000, "$offset": offset}
        with fetch_response(NYC_URL, params=params) as response:
            rows = response.json()
        for row in rows:
            if row["row_id"] in seen or not row["job_id"] or not row["business_title"]:
                raise ValueError("Jobs NYC returned an invalid or repeated page")
            seen.add(row["row_id"])
            close = datetime.strptime(row["post_until"], "%d-%b-%Y").date() if row.get("post_until") else None
            if close and close < day:
                continue
            yield {"id": str(row["job_id"]), "title": row["business_title"], "company": row.get("agency"),
                   "country": "USA", "region": "New York",
                   "description": f"Search Jobs NYC for job ID {row['job_id']}.",
                   "salary_text": pay_range(row.get("salary_range_from"), row.get("salary_range_to"), "USD", row.get("salary_frequency")),
                   "expires_at": end_of_day(close, "America/New_York") if close else None}
    if not total or len(seen) != total or count() != total:
        raise ValueError("Incomplete Jobs NYC inventory")


LV_STATE_CITIES = {"Daugavpils", "Jelgava", "Jēkabpils", "Jūrmala", "Liepāja", "Ogre", "Rēzekne", "Rīga",
                   "Valmiera", "Ventspils"}


def latvian_municipality(place):
    """The municipality or state city at the end of NVA's "Vieta" address, never the street."""
    parts = [p.strip() for p in str(place or "").split(",") if p.strip()]
    while parts and re.fullmatch(r"(LV-?)?\d{4}", parts[-1], re.I):
        parts.pop()  # a trailing postal code
    if len(parts) < 2:
        # A lone part may be just a street or building; accept it only as a known name form.
        if not parts or not (re.search(r"(?:nov\.|novads)$", parts[0], re.I) or parts[0] in LV_STATE_CITIES):
            return ""
    name = re.sub(r"\s+", " ", parts[-1])
    if re.search(r"\d", name):
        return ""
    return re.sub(r"\bnov\.$", "novads", name)


def fetch_latvia():
    offset = 0
    expected = None
    seen = set()
    day = today("Europe/Riga")
    while expected is None or offset < expected:
        params = {"resource_id": "7f68f6fc-a0f9-4c31-b43c-770e97a06fda", "limit": 1000,
                  "offset": offset, "sort": "_id asc"}
        with fetch_response(LV_URL, params=params) as response:
            data = response.json()
        if data.get("success") is not True:
            raise ValueError("The NVA datastore did not return a successful snapshot")
        result = data["result"]
        if expected is None:
            expected = int(result["total"])
        batch = result["records"]
        if expected != int(result["total"]) or not batch:
            raise ValueError("Incomplete NVA inventory")
        for row in batch:
            ref = row["Vakances_Nr"]
            if not ref or not row["Vakances_nosaukums"] or row["_id"] in seen:
                raise ValueError("Invalid or repeated NVA record")
            seen.add(row["_id"])
            close = date_iso(row["Pieteiksanas_termins"])
            if close and close < day:
                continue
            yield {"id": ref, "title": row["Vakances_nosaukums"], "country": "Latvia",
                   "region": latvian_municipality(row.get("Vieta")),
                   "salary_text": pay_range(row.get("Alga_no"), row.get("Alga_lidz"), "EUR"),
                   "description": f"Search the NVA vacancies portal for reference {ref}.",
                   "expires_at": end_of_day(close, "Europe/Riga") if close else None}
        offset += len(batch)
    if not expected or len(seen) != expected:
        raise ValueError("Incomplete NVA inventory")


def czech_district_items(data):
    items = data.get("polozky") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return None
    found = [item for item in items
             if isinstance(item, dict) and isinstance(item.get("id"), str) and item.get("kraj") in CZ_REGIONS]
    return found or None


def czech_district_cache():
    return Path(current_app.instance_path) / "mpsv-okresy.json" if has_app_context() else None


def czech_district_regions():
    """Map MPSV district IDs to their region.

    The last good codelist is kept in the instance folder and used when MPSV can't be reached, so one bad
    day never blanks every Czech region. With no good copy at all the refresh fails and the previous
    listings stay as they are."""
    path = czech_district_cache()
    items = None
    try:
        with fetch_response(CZ_DISTRICTS_URL) as response:
            items = czech_district_items(response.json())
    except Exception as error:
        logging.getLogger(__name__).warning("MPSV district codelist unavailable: %s", error)
    if items and path:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            staged = path.with_suffix(".tmp")
            staged.write_text(json.dumps({"polozky": items}, ensure_ascii=False), encoding="utf-8")
            staged.replace(path)
        except OSError as error:
            logging.getLogger(__name__).warning("Could not keep the MPSV district codelist: %s", error)
    if not items and path and path.is_file():
        try:
            items = czech_district_items(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            items = None
    if not items:
        raise ValueError("MPSV district codelist unavailable and no earlier copy; keeping the previous Czech listings")
    return {item["id"]: CZ_REGIONS[item["kraj"]] for item in items}


def czech_regions(row, districts):
    if row["zverejnovat"]["id"] not in CZ_PLACE_MODES:
        return []
    place = row.get("mistoVykonuPrace")
    found = [districts.get((d or {}).get("id")) for d in (place or {}).get("okresy") or [] if isinstance(d, dict)]
    return list(dict.fromkeys(r for r in found if r))


def fetch_czechia():
    day = today("Europe/Prague")
    districts = czech_district_regions()
    with fetch_response(CZ_URL, stream=True) as response:
        response.raw.decode_content = True
        has_records = False
        for row in ijson.items(response.raw, "polozky.item"):
            ref = row["referencniCislo"]
            if not ref or not row.get("portalId"):
                raise ValueError("Invalid Czech Labour Office record")
            has_records = True
            # All three affirmative modes are publishable. The anonymous mode
            # forbids disclosing the employer and workplace. We never show the
            # employer or address; only "ano"/"anoeu" records get a region.
            if row["zverejnovat"]["id"] not in {"ZverejnovatVpm/ano", "ZverejnovatVpm/anoeu", "ZverejnovatVpm/anosp"}:
                continue
            close = date_iso(row["expirace"])
            if close and close < day:
                continue
            title = row["pozadovanaProfese"]["cs"]
            if not title:
                raise ValueError("Missing Czech vacancy title")
            unit = {"TypMzdy/hod": "hourly", "TypMzdy/mesic": "monthly"}.get(row["typMzdy"]["id"])
            salary = pay_range(row.get("mesicniMzdaOd"), row.get("mesicniMzdaDo"), "CZK", unit) if unit else None
            facts = []
            if row.get("zamestnaneckaKarta") is True:
                facts.append("employee-card")
            if row.get("modraKarta") is True:
                facts.append("blue-card")
            if any((benefit.get("vyhoda") or {}).get("id") == "VyhodyVolnehoMista/ubyt"
                   for benefit in row.get("vyhodyVolnehoMista") or []):
                facts.append("housing-offered")
            regions = czech_regions(row, districts)
            yield {"support_facts": facts, "id": str(row["portalId"]), "title": title, "country": "Czechia",
                   "region": regions[0] if regions else "", "locations": [("Czechia", r) for r in regions[1:]],
                   "description": f"Search the Czech Labour Office for vacancy {ref}.",
                   "salary_text": salary,
                   "expires_at": end_of_day(close, "Europe/Prague") if close else None}
        if not has_records:
            raise ValueError("Unrecognized or empty Czech vacancy inventory")


def fetch_taiwan():
    with fetch_response(TW_URL) as response:
        rows = response.json()
    if not isinstance(rows, list) or not rows:
        raise ValueError("Missing TaiwanJobs snapshot")
    day = today("Asia/Taipei")
    for item in rows:
        row = {key.partition("（")[0]: value for key, value in item.items()}
        url = public_url(row["URL_QUERY"], {"job.taiwanjobs.gov.tw"})
        ref = parse_qs(urlsplit(url or "").query).get("HIRE_ID", [""])[0]
        if not ref.isdecimal():
            raise ValueError("Invalid TaiwanJobs record or listing URL")
        title = row["OCCU_DESC"] or row.get("CJOB_NAME2")
        if not title:
            continue
        close = datetime.strptime(row["STOP_DATE"], "%Y%m%d").date() if row.get("STOP_DATE") not in (None, "", "額滿為止") else None
        if close and close < day:
            continue
        def amount(key):
            value = str(row.get(key) or "").replace(",", "")
            return value if re.fullmatch(r"\d+(\.\d+)?", value) else None
        method = row.get("SALARYCD")
        salary = pay_range(amount("NT_L"), amount("NT_U"), "TWD", method)
        if salary is None and regular_monthly_minimum(method) is not None:
            salary = method
        yield {"id": ref, "title": title, "country": "Taiwan", "region": row.get("CITYNAME") or "",
               "company": row.get("COMPNAME"), "apply_url": url,
               "salary_text": salary,
               "expires_at": end_of_day(close, "Asia/Taipei") if close else None}


def french_resource():
    with fetch_response(FR_CATALOG) as response:
        meta = response.json()
    if meta.get("license") != "lov2":
        raise ValueError("The French dataset licence has changed; review before publishing")
    resources = [r for r in meta["resources"] if re.fullmatch(r"offres-datagouv-\d{8}\.csv", r["title"])]
    if not resources:
        raise ValueError("French public-service vacancy export missing")
    current = max(resources, key=lambda r: r["title"])
    url = public_url(current["url"], {"static.data.gouv.fr"})
    if not url or not current.get("filesize"):
        raise ValueError("Unexpected source or size for the French vacancy export")
    version = datetime.strptime(current["title"][-12:-4], "%Y%m%d").date()
    return url, current["filesize"], version


def french_rows(url, size):
    with fetch_response(url, stream=True) as response:
        # The publisher includes the uncompressed byte count in the catalogue.
        # Keep a temporary file so a truncated CSV ending at a valid row fails too.
        with TemporaryFile() as staged:
            for chunk in response.iter_content(262144):
                staged.write(chunk)
            if staged.tell() != size:
                raise ValueError("Incomplete French vacancy export")
            staged.seek(0)
            rows = csv.DictReader(io.TextIOWrapper(staged, encoding="utf-8-sig", newline=""), delimiter=";")
            required = {"Référence", "Intitulé du poste", "Localisation du poste", FR_START, FR_END}
            if not required.issubset(rows.fieldnames or []):
                raise ValueError("Unrecognized French vacancy export")
            yield from rows


def fetch_france():
    url, size, version = french_resource()
    day = today("Europe/Paris")
    jobs = {}
    for row in french_rows(url, size):
        if row["Statut du poste"].strip() != "Vacant" or not row[FR_START] or not row[FR_END]:
            continue
        start, end = (datetime.strptime(row[key], "%d/%m/%Y").date() for key in (FR_START, FR_END))
        if not start <= day <= end:
            continue
        ref, title = row["Référence"], row["Intitulé du poste"]
        if not ref or not title:
            raise ValueError("Invalid French vacancy reference or title")
        region = (row["Localisation du poste"] or "").strip()
        # The national board also lists foreign stations. Do not geocode an
        # unknown jurisdiction as France. French departments have coded labels.
        dept = re.search(r"\(\s*([0-9]{2,3}|2[AB])\s*\)", region, re.I)
        if dept:
            country = TERRITORIES[dept[1]][0] if dept[1] in TERRITORIES else "France"
        elif code := territory_code(region):
            # Overseas notices sometimes give "98600 Wallis-et-Futuna" with no "(986)".
            country = TERRITORIES[code][0]
        else:
            continue
        if ref in jobs:
            jobs[ref]["locations"].add((country, region))
            continue
        jobs[ref] = {"id": ref, "title": title, "country": country, "region": region, "locations": set(),
               "company": row.get("Employeur") or row.get("Organisme de rattachement"), "source_date": version.isoformat(),
               "description": f"Search Choisir le service public for reference {ref}. Source snapshot dated {version.isoformat()}.",
               "expires_at": end_of_day(end, "Europe/Paris") if end.year < 9999 else None}
    verify_territorial_links(jobs, datetime.now(timezone.utc))
    for job in jobs.values():
        job["locations"] = sorted(job["locations"] - {(job["country"], job["region"])})
        yield job
