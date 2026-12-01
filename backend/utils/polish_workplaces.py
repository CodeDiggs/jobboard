"""Validate SOLID.Jobs workplace evidence against the Polish locality register."""
import gzip
import re
import unicodedata
from functools import cache
from pathlib import Path

from bs4 import BeautifulSoup


@cache
def locality_names():
    path = Path(__file__).resolve().parents[1] / "data" / "polish-localities.txt.gz"
    with gzip.open(path, "rt", encoding="utf-8") as names:
        return frozenset(name.strip().casefold() for name in names)


# Inflected names used in location labels supplied by this board.
CASES = {
    "gorzowa wlkp.": "gorzów wielkopolski", "krzyża wielkopolskiego": "krzyż wielkopolski",
    "międzyrzecza": "międzyrzecz", "poznania": "poznań", "słubic": "słubice",
    "świebodzina": "świebodzin", "torunia": "toruń", "warszawy": "warszawa",
}


def registered_workplace(label):
    if not isinstance(label, str):
        return False
    name = unicodedata.normalize("NFC", " ".join(label.split())).casefold()
    if not name or len(name) > 150 or name in {"polska", "poland", "pl"}:
        return False
    # An area or district may qualify only through its named Polish locality.
    name = name.removeprefix("okolice ").removesuffix(" i okolice")
    name = re.sub(r"\s+\d{2}-\d{3}$", "", name)
    parts = re.split(r"\s*,\s*|\s+k\.\s*", name)
    names = locality_names()
    return all(CASES.get(part, part) in names or part.replace(" ", "-") in names for part in parts)


# These are workplace or assignment phrases. A foreign customer, market, language,
# or business trip alone does not establish where an employee is based.
COUNTRY = (
    r"(?:holandia|holandii|niderlandy|niderlandów|niderlandach|niemcy|niemczech|niemiec|"
    r"belgia|belgii|austria|austrii|francja|francji|hiszpania|hiszpanii|włochy|włoszech|"
    r"czechy|czechach|słowacja|słowacji|dania|danii|szwecja|szwecji|norwegia|norwegii|"
    r"finlandia|finlandii|rumunia|rumunii|litwa|litwie|łotwa|łotwie|irlandia|irlandii|"
    r"szwajcaria|szwajcarii|wielka brytania|wielkiej brytanii|anglia|anglii|"
    r"(?:the )?netherlands|germany|belgium|austria|france|spain|italy|czechia|slovakia|"
    r"denmark|sweden|norway|finland|romania|lithuania|latvia|ireland|switzerland|"
    r"(?:the )?united kingdom|england|uk|usa)"
)
FOREIGN_WORK = re.compile(
    r"\b(?:miejsce (?:wykonywania )?pracy|lokalizacja(?: projektu| stanowiska)?|"
    r"job location|work location|workplace)\s*[:–-]\s*(?:w |we |in )?" + COUNTRY + r"\b|"
    r"\b(?:prac[aeęy]|zatrudnieni[ae]|zakwaterowani[ae]|ubezpieczeni[ae]|"
    r"work(?:ing)?|based|position based|accommodation)"
    r"(?:\s+(?:rotacyjn\w*|stacjonarn\w*|sezonow\w*|tymczasow\w*|onsite))?"
    r"\s+(?:w|we|na terenie|in)\s+" + COUNTRY + r"\b|"
    r"\b(?:organizacj[aię] transportu|dowóz (?:pracowników|do pracy))\s+do\s+" + COUNTRY + r"\b|"
    r"\b(?:miejsce pracy\s*:\s*|praca\s+)(?:za granicą|abroad)\b", re.I,
)
FOREIGN_TITLE = re.compile(r"(?:[|–—(/]|\s-\s)\s*" + COUNTRY + r"\s*[).!]?\s*$", re.I)
LOCAL_WORK = re.compile(
    r"\b(?:miejsce (?:wykonywania )?pracy|lokalizacja(?: stanowiska| projektu)?|"
    r"job location|work location|workplace)\s*[:–-]\s*|"
    r"\b(?:prac[aeę]|work)(?: stacjonarn\w*| hybrydow\w*| on.site)?\s+(?:w|we|in)\s+", re.I,
)


def employer_text(raw):
    return " ".join(BeautifulSoup(raw or "", "html.parser").get_text(" ", strip=True).split())


def foreign_assignment(title, text):
    return bool(FOREIGN_TITLE.search(title) or FOREIGN_WORK.search(title) or FOREIGN_WORK.search(text))


def confirms_local_assignment(text, locations):
    names = {city.casefold() for city in locations if registered_workplace(city)}
    names.update({"polsce", "polska", "poland"})
    folded = text.casefold()
    for cue in LOCAL_WORK.finditer(folded):
        following = folded[cue.end():].removeprefix("biuro w ").removeprefix("w ")
        if any(re.match(re.escape(name) + r"\b", following) for name in names):
            return True
    return False
