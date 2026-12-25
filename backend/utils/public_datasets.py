"""Vacancy inventories published through the providers' open-data portals."""
import csv
import io
import re
from datetime import datetime, timezone
from tempfile import TemporaryFile
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import ijson

from utils.french_territorial_notices import TERRITORIES, verify_territorial_links
from utils.feed_common import date_iso, end_of_day, fetch_response, pay_range, public_url
from utils.taiwan_pay import regular_monthly_minimum
from utils.us_places import BOROUGH_COUNTIES, borough

NYC_URL = "https://data.cityofnewyork.us/resource/kpav-sd4t.json"
LV_URL = "https://data.gov.lv/dati/api/3/action/datastore_search"
CZ_URL = "https://data.mpsv.cz/od/soubory/volna-mista/volna-mista.json"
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
        params = {**where, "$select": ":id as row_id,job_id,business_title,agency,work_location,salary_range_from,salary_range_to,salary_frequency,post_until",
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
            named = borough(row.get("work_location") or "")
            yield {"id": str(row["job_id"]), "title": row["business_title"], "company": row.get("agency"),
                   "country": "USA", "region": "New York",
                   "areas": [[BOROUGH_COUNTIES[named], named] if named else [None, "New York City"]],
                   "description": f"Search Jobs NYC for job ID {row['job_id']}.",
                   "salary_text": pay_range(row.get("salary_range_from"), row.get("salary_range_to"), "USD", row.get("salary_frequency")),
                   "expires_at": end_of_day(close, "America/New_York") if close else None}
    if not total or len(seen) != total or count() != total:
        raise ValueError("Incomplete Jobs NYC inventory")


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
            yield {"id": ref, "title": row["Vakances_nosaukums"], "country": "Latvia", "region": "",
                   "salary_text": pay_range(row.get("Alga_no"), row.get("Alga_lidz"), "EUR"),
                   "description": f"Search the NVA vacancies portal for reference {ref}.",
                   "expires_at": end_of_day(close, "Europe/Riga") if close else None}
        offset += len(batch)
    if not expected or len(seen) != expected:
        raise ValueError("Incomplete NVA inventory")


def fetch_czechia():
    day = today("Europe/Prague")
    with fetch_response(CZ_URL, stream=True) as response:
        response.raw.decode_content = True
        has_records = False
        for row in ijson.items(response.raw, "polozky.item"):
            ref = row["referencniCislo"]
            if not ref or not row.get("portalId"):
                raise ValueError("Invalid Czech Labour Office record")
            has_records = True
            # All three affirmative modes are publishable. The anonymous mode
            # forbids disclosing the employer and workplace. We omit those
            # fields from every Czech record, including old/irregular exports.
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
            yield {"support_facts": facts, "id": str(row["portalId"]), "title": title, "country": "Czechia", "region": "",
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
        if not dept:
            continue
        country = TERRITORIES[dept[1]][0] if dept[1] in TERRITORIES else "France"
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
