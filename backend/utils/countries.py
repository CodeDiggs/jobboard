"""Country identities shared by imports, public filters and the coverage report."""
from dataclasses import dataclass

import pycountry


@dataclass(frozen=True)
class Country:
    code: str
    name: str
    aliases: tuple[str, ...]


# Keep the names already used for stored jobs and bookmarks.
STORED_NAMES = {"US": "USA", "TR": "Turkey"}
EXTRA_ALIASES = {
    "GB": ("UK", "U.K.", "Britain", "Great Britain"),
    "US": ("U.S.", "U.S.A."), "KR": ("Korea, South", "Republic of Korea"),
    "KP": ("Korea, North",), "CZ": ("Czech Republic",), "TR": ("Turkey",),
    "CI": ("Ivory Coast",), "CV": ("Cape Verde",), "MM": ("Burma",),
    "SZ": ("Swaziland",), "CD": ("DR Congo", "DRC", "Democratic Republic of the Congo"),
    "CG": ("Republic of the Congo",), "RU": ("Russia",), "PS": ("Palestine",),
    "VA": ("Vatican City",), "BN": ("Brunei",), "TL": ("East Timor",),
    "VN": ("Việt Nam",), "AE": ("UAE",),
}


def _country(record):
    name = STORED_NAMES.get(record.alpha_2, getattr(record, "common_name", record.name))
    names = (name, record.name, getattr(record, "common_name", ""), getattr(record, "official_name", ""),
             record.alpha_2, record.alpha_3, record.numeric, *EXTRA_ALIASES.get(record.alpha_2, ()))
    return Country(record.alpha_2, name, tuple(dict.fromkeys(filter(None, names))))


COUNTRIES = {r.alpha_2: _country(r) for r in pycountry.countries}
# This board already carries Kosovo workplaces. XK is a user-assigned code.
COUNTRIES["XK"] = Country("XK", "Kosovo", ("Kosovo", "XK", "XKX"))
_BY_ALIAS = {alias.casefold(): c for c in COUNTRIES.values() for alias in c.aliases}


def find_country(value):
    return _BY_ALIAS.get((value or "").strip().casefold())


def location_country(value):
    country = find_country(value)
    return country.name if country else (value or "").strip()


def country_code(value):
    country = find_country(value)
    return country.code if country else None
