"""Swedish staffing phrases with a published season or a named workplace."""
import re
from functools import lru_cache

from babel import Locale

from utils.site_language import ui_text


SEASONS = {'vinter': 'Winter work assignment', 'vår': 'Spring work assignment',
           'sommar': 'Summer work assignment', 'höst': 'Autumn work assignment'}
NAME_WORD = r"[A-ZÅÄÖÉÜ][^\W\d_]*(?:[-’'][A-ZÅÄÖÉÜa-zåäöéü][^\W\d_]*)*"
PLACE = rf"{NAME_WORD}(?:(?: (?:i|de|och))? {NAME_WORD}){{0,3}}"
DESTINATION = re.compile(rf'(?i:till) (?P<name>{PLACE})')
ASSIGNMENT = re.compile(rf'(?i:(?:(?:för|till) (?:ett )?)?(?P<season>{"|".join(SEASONS)})uppdrag)'
                        rf'(?:(?i: (?:i|på) )(?P<place>{PLACE})(?:\s+[-–—]\s+(?P<country>{PLACE}))?)?')
NON_NAMES = {'dig', 'mig', 'er', 'oss', 'dem', 'den', 'det', 'denna', 'detta', 'sommaren', 'vintern', 'hösten', 'våren'}


@lru_cache(maxsize=1)
def swedish_countries():
    return {name.casefold(): code for code, name in Locale.parse('sv').territories.items()
            if len(code) == 2 and code.isalpha()}


def workplace_name(detail):
    match = DESTINATION.fullmatch(detail)
    if match and match['name'].casefold() not in NON_NAMES:
        return match['name']
    return None


def location_label(name, target, *, localize_country_suffix=False):
    code = swedish_countries().get(name.casefold())
    place = Locale.parse(target, sep='-').territories.get(code, name) if code else name
    if not code and localize_country_suffix:
        locality, separator, country = name.rpartition(' i ')
        code = swedish_countries().get(country.casefold()) if separator else None
        if code:
            join = '、' if target in ('ja', 'zh-Hans', 'zh-Hant') else ', '
            place = locality + join + Locale.parse(target, sep='-').territories.get(code, country)
    return ui_text(target, 'Work location: {place}', place=place)


def seasonal_assignment(detail, target):
    match = ASSIGNMENT.fullmatch(detail)
    if not match:
        return None
    value = ui_text(target, SEASONS[match['season'].lower()])
    if not match['place']:
        return value
    place = match['place']
    if country := match['country']:
        code = swedish_countries().get(country.casefold())
        if not code:
            return None
        separator = '、' if target in ('ja', 'zh-Hans', 'zh-Hant') else ', '
        place += separator + Locale.parse(target, sep='-').territories.get(code, country)
    return value + ' · ' + location_label(place, target)


def assignment_heading(text, target):
    if 'uppdrag' not in text.casefold() or len(text) > 180:
        return None
    body = text.rstrip('.!')
    value = seasonal_assignment(' '.join(body.split()), target)
    if value is None:
        return None
    ending = text[len(body):]
    if target in ('ja', 'zh-Hans', 'zh-Hant'):
        ending = ending.translate(str.maketrans({'.': '。', '!': '！'}))
    return value + ending
