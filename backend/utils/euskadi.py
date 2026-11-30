"""Open recruitment notices from the Basque Government's public employment catalogue."""
from datetime import datetime
from urllib.parse import urlsplit

from utils.feed_common import end_of_day, fetch_response, public_url
from utils.public_datasets import today

HOSTS = {"www.ivap.euskadi.eus", "www.gazteaukera.euskadi.eus", "www.ejie.euskadi.eus"}
URL = "https://opendata.euskadi.eus/contenidos/ds_rrhh/empleo_publico_otras_ope/opendata/ofertas.json"
DOMESTIC_TERRITORIES = {
    "Araba/Álava", "Bizkaia", "Ceuta", "Gipuzkoa", "Huesca", "Navarra", "Álava",
    "Comunidad de Madrid", "Comunidad Foral de Navarra", "Comunitat Valenciana",
    "Principado de Asturias", "Región de Murcia", "Comunidad Autónoma del País Vasco",
    "Comunidad Autónoma de Andalucía", "Comunidad Autónoma de Aragón", "Comunidad Autónoma de Canarias",
    "Comunidad Autónoma de Cantabria", "Comunidad Autónoma de Castilla y León",
    "Comunidad Autónoma de Castilla-La Mancha", "Comunidad Autónoma de Extremadura",
    "Comunidad Autónoma de Galicia", "Comunidad Autónoma de La Rioja",
}


def fetch_euskadi():
    day = today("Europe/Madrid")
    with fetch_response(URL) as response:
        rows = response.json()
    if not isinstance(rows, list) or not rows:
        raise ValueError("Unrecognized Euskadi public recruitment export")
    for row in rows:
        if not row["rrhhStartDate"] or not row["rrhhEndDate"]:
            continue
        start, end = (datetime.strptime(row[key], "%d/%m/%Y").date()
                      for key in ("rrhhStartDate", "rrhhEndDate"))
        if not start <= day <= end:
            continue
        region = row["rrhhTerritory"].strip()
        if region not in DOMESTIC_TERRITORIES or row["countrycode"] not in ("", "108"):
            continue
        title = row["documentName"].strip()
        if not title:
            raise ValueError("Missing Euskadi recruitment title")
        # Exclude talent pools and calls restricted to existing employees.
        if any(label in title.casefold() for label in ("bolsa de", "bolsas de", "promoción interna")):
            continue
        permanent = public_url(row["physicalUrl"], HOSTS)
        if not permanent:
            raise ValueError("Missing permanent Euskadi notice URL")
        yield {"id": urlsplit(permanent).path, "title": title, "company": row["rrhhSponsor"] or None,
               "country": "Spain", "region": region, "apply_url": public_url(row["friendlyUrl"], HOSTS) or permanent,
               "expires_at": end_of_day(end, "Europe/Madrid")}
