"""Chile's civil-service export, for use under a verified publication grant."""
import csv
from datetime import datetime
from io import TextIOWrapper
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

from utils.feed_common import fetch_response, public_url
from utils.source_policy import grants, require_permission

EXPORT = "https://reporte.serviciocivil.cl/wp-content/uploads/datasets/eepp_convocatorias.csv"


def fetch_chile():
    approval = grants()
    require_permission("clserviciocivil", approval)
    # Have the publisher confirm the clock used for application cutoffs.
    tz = approval["clserviciocivil"].get("deadline_timezone")
    if not tz:
        raise ValueError("The Chilean grant needs the publisher's deadline_timezone")
    zone = ZoneInfo(tz)
    now = datetime.now(zone)
    with fetch_response(EXPORT, stream=True) as response:
        response.raw.decode_content = True
        rows = csv.DictReader(TextIOWrapper(response.raw, encoding="utf-8-sig", newline=""))
        required = {"ID Convocatoria", "Estado", "Fecha Inicio Convocatoria", "Fecha Cierre Convocatoria",
                    "Región del Cargo", "URL Base", "Cargo", "Servicio", "Fecha_Actualizacion"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError("Unrecognized Chilean civil-service export")
        for row in rows:
            if row["Estado"] != "Aprobado" or not row["Fecha Cierre Convocatoria"]:
                continue
            start = datetime.fromisoformat(row["Fecha Inicio Convocatoria"]).replace(tzinfo=zone)
            end = datetime.fromisoformat(row["Fecha Cierre Convocatoria"]).replace(tzinfo=zone)
            region = row["Región del Cargo"].strip()
            if not start <= now < end or not (region.startswith("Región ") or region == "Varias Regiones"):
                continue
            ref = row["ID Convocatoria"]
            url = public_url(row["URL Base"], {"www.empleospublicos.cl", "empleospublicos.cl"})
            if not ref.isdecimal() or not url or parse_qs(urlsplit(url).query).get("i") != [ref]:
                raise ValueError("Invalid Chilean vacancy reference or application link")
            yield {"id": ref, "title": row["Cargo"].strip(), "company": row["Servicio"].strip(),
                   "country": "Chile", "region": region if region != "Varias Regiones" else "",
                   "apply_url": url, "expires_at": int(end.timestamp()), "source_date": row["Fecha_Actualizacion"][:10]}
