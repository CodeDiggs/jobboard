"""Local vacancies at Spanish embassies and consulates, from Spain's public employment register.

The Punto de Acceso General registers every staff call that a Spanish embassy or consulate
publishes. Its export lists the calls whose application period is open. A call counts only
when the unit names a Spanish embassy or consulate and its country can be identified.
"""
import re
import time
from datetime import date, datetime
from xml.etree import ElementTree

import requests
from babel import Locale

from utils.countries import COUNTRIES
from utils.eeas_delegations import earliest_zone
from utils.feed_common import AGENT, PublisherHTTPError, PublisherRateLimit, end_of_day

SITE = "https://administracion.gob.es"
EXPORT = SITE + "/content/sling/endpoints/pag/front-elastic/empleo-elastic/exportar"
RECORD = SITE + "/pagFront/empleoBecas/empleo/buscadorEmpleo.htm?idRegistro={}"
# The export's own page-size parameters, as its download button sends them.
QUERY = {"type": "xml", "pag_ambito": "1", "pag_tipoPlazo": "1", "exportSize": "10000", "pag_tam": "10000",
         "tam": "10000", "p": "0", "pag_desde": "0", "numRegistrosMostrar": "10000", "p.limit": "10000"}
MINISTRY = "Ministerio de Asuntos Exteriores"
UNIT = re.compile(r"(?:embajada|consulado(?: general)?) de españa en\s+(.+)", re.I)
SPANISH_NAMES = {name.casefold(): code for code, name in Locale("es").territories.items() if code in COUNTRIES}
SPANISH_NAMES.update({"república checa": "CZ", "ee.uu": "US", "ee. uu": "US", "usa": "US", "eeuu": "US"})
GENERIC = re.compile(r"(?:ver|véase|consultar)\b.*convocatoria|sin determinar.*", re.I)
# A longer window is more likely a data-entry error than a real call; the notice must say otherwise.
LONGEST_WINDOW_DAYS = 60


def spanish_country(text):
    return SPANISH_NAMES.get(text.strip(" .").casefold())


def place(unit):
    """Return (country code, city) for 'Embajada de España en Accra, Ghana.' style units."""
    match = UNIT.search(" ".join(unit.split()))
    if not match:
        return None, ""
    rest = match[1].strip(" .")
    bracket = re.fullmatch(r"(.+?)\s*\((.+)\)", rest)
    if bracket:
        city, country = bracket[1], bracket[2]
    elif "," in rest:
        city, _, country = rest.rpartition(",")
    else:
        city, country = "", rest
    code = spanish_country(country)
    if not code and city and spanish_country(city):
        code, city = spanish_country(city), ""
    if not code or code == "ES":
        return None, ""
    city = city.strip(" .,")
    return code, "" if spanish_country(city) else city


def day(text):
    return datetime.strptime(text.strip(), "%d/%m/%Y").date()


def convocatoria(item, today):
    text = lambda tag: " ".join((item.findtext(tag) or "").split())
    if MINISTRY.casefold() not in text("organo").casefold() or text("tipoconvocatoria") != "CONVOCATORIA":
        return None
    code, city = place(text("unidad"))
    reference = text("referencia")
    if not code or not re.fullmatch(r"\d+", reference):
        return None
    windows = []
    for period in item.findall("plazos"):
        try:
            windows.append((day(period.findtext("fechainicio") or ""), day(period.findtext("fechafin") or "")))
        except ValueError:
            continue
    current = [(start, end) for start, end in windows
               if start <= today <= end and (end - start).days <= LONGEST_WINDOW_DAYS]
    if not current:
        return None
    closes = min(end for _, end in current)
    expires = min(end_of_day(closes, earliest_zone(code, datetime(closes.year, closes.month, closes.day))),
                  end_of_day(closes, "Europe/Madrid"))
    title = next((value for value in (text("descripcion").rstrip("."), text("titulo").capitalize())
                  if value and len(value) <= 120 and not GENERIC.fullmatch(value)), None)
    if not title:
        return None
    notice = next((link for link in (d.findtext("documento") for d in item.findall("disposiciones"))
                   if link and re.match(r"https?://", link.strip())), None)
    country = COUNTRIES[code].name
    unit = text("unidad").rstrip(".")
    return {"id": reference, "title": title, "company": unit[:1].upper() + unit[1:].lower() if unit.isupper() else unit,
            "country": country, "region": city, "locations": [], "expires_at": expires,
            "apply_url": notice.strip() if notice else RECORD.format(reference),
            # The reuse notice asks for the update date when the original gives one.
            "description": f"Published {text('fechapublicacion')} in Spain's public employment register."
            if re.fullmatch(r"\d{2}/\d{2}/\d{4}", text("fechapublicacion")) else None}


def parse_export(content, today):
    root = ElementTree.fromstring(content)
    if root.tag != "convocatorias":
        raise ValueError("Unexpected Spanish public employment export")
    rows = [row for item in root.findall("convocatorias") if (row := convocatoria(item, today))]
    return list({row["id"]: row for row in rows}.values())


def fetch_spain_exterior():
    # The export is a POST endpoint; the page's own download button sends this form.
    response = requests.post(EXPORT, data=QUERY, headers={"User-Agent": AGENT}, timeout=(12, 100), allow_redirects=False)
    if response.status_code == 429:
        raise PublisherRateLimit("administracion.gob.es", response.headers.get("Retry-After"))
    if response.status_code != 200:
        raise PublisherHTTPError("administracion.gob.es", response.status_code)
    content = response.content
    return parse_export(content, date.fromtimestamp(time.time()))
