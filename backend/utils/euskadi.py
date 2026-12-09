"""Open recruitment notices from the Basque Government's public employment catalogue."""
from datetime import datetime, time
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree
from zoneinfo import ZoneInfo

from babel.dates import format_date
from bs4 import BeautifulSoup
import requests

from utils.feed_common import end_of_day, fetch_response, public_url
from utils.public_datasets import today

VISESA = "www.visesa.euskadi.eus"
HOSTS = {"www.ivap.euskadi.eus", "www.gazteaukera.euskadi.eus", "www.ejie.euskadi.eus", VISESA}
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


def visesa_deadline(row, permanent, end):
    """The housing agency gives the closing hour in the associated notice XML."""
    url = public_url(row.get("dataXML"), {VISESA})
    notice = urlsplit(permanent).path.partition("/contenidos/empleo_publico/")[2].removesuffix("/index.shtml")
    if not notice or not url or not urlsplit(url).path.startswith(f"/contenidos/empleo_publico/{notice}/data/"):
        return None
    try:
        with fetch_response(url) as response:
            detail = ElementTree.fromstring(response.content)
    except (requests.RequestException, ValueError, ElementTree.ParseError):
        return None
    if (detail.tag != "rrhh" or detail.findtext("title", "").strip() != row["documentName"].strip()
            or detail.findtext("endDate") != row["rrhhEndDate"]):
        return None
    instructions = BeautifulSoup(detail.findtext("admision_electronica") or "", "html.parser").get_text(" ", strip=True)
    day = format_date(end, "d 'de' MMMM", locale="es")
    times = re.findall(rf"\bhasta el\s+{re.escape(day)}(?:\s+de\s+{end.year})?\s+a las\s+([01]?\d|2[0-3]):([0-5]\d)\b",
                       " ".join(instructions.split()), re.I)
    # A date alone cannot establish that applications stay open until midnight.
    closes = min((time(int(h), int(m)) for h, m in times), default=time.min)
    return int(datetime.combine(end, closes, ZoneInfo("Europe/Madrid")).timestamp())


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
        permanent = public_url(row["physicalUrl"])
        if not permanent:
            raise ValueError("Missing permanent Euskadi notice URL")
        host = urlsplit(permanent).hostname
        if host not in HOSTS:
            continue
        expires = end_of_day(end, "Europe/Madrid")
        if host == VISESA:
            expires = visesa_deadline(row, permanent, end)
            if expires is None:
                continue
        yield {"id": urlsplit(permanent).path, "title": title, "company": row["rrhhSponsor"] or None,
               "country": "Spain", "region": region, "apply_url": public_url(row["friendlyUrl"], HOSTS) or permanent,
               "expires_at": expires}
