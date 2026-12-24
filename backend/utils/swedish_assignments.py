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
REGIONAL_ASSIGNMENT = re.compile(rf'(?i:uppdrag i) (?P<place>{PLACE})(?: (?P<county>län))?')
# Genitive forms are a property of Swedish county names, not a generic rule
# for stripping the final letter from arbitrary place names.
COUNTY_NAMES = {
    'Hallands': 'Halland', 'Stockholms': 'Stockholm', 'Uppsala': 'Uppsala',
    'Södermanlands': 'Södermanland', 'Östergötlands': 'Östergötland',
    'Jönköpings': 'Jönköping', 'Kronobergs': 'Kronoberg', 'Kalmar': 'Kalmar',
    'Gotlands': 'Gotland', 'Blekinge': 'Blekinge', 'Skåne': 'Skåne',
    'Västra Götalands': 'Västra Götaland', 'Värmlands': 'Värmland',
    'Örebro': 'Örebro', 'Västmanlands': 'Västmanland', 'Dalarnas': 'Dalarna',
    'Gävleborgs': 'Gävleborg', 'Västernorrlands': 'Västernorrland',
    'Jämtlands': 'Jämtland', 'Västerbottens': 'Västerbotten', 'Norrbottens': 'Norrbotten',
}
NON_NAMES = {'dig', 'mig', 'er', 'oss', 'dem', 'den', 'det', 'denna', 'detta', 'sommaren', 'vintern', 'hösten', 'våren'}
CARE_UNITS = {
    'medicinkliniken': 'Internal medicine department',
    'individ- och familjeomsorgen': 'Individual and family social services',
    'ifo:s vuxenmottagning': 'Adult intake, individual and family social services (IFO)',
    'rehabkliniken': 'Rehabilitation clinic', 'rehabiliteringskliniken': 'Rehabilitation clinic',
    'barnavdelningen': 'Pediatric ward',
    'vård- och omsorgsboende': 'Residential care home', 'vård- och omsorgsboendet': 'Residential care home',
}
RELIEF_PREFIX = re.compile(r"(?i:semestervikarie) (?P<role>[\w -]+?)(?: (?i:till) (?P<unit>[\w -]+))?")
RELIEF_SUFFIX = re.compile(r"(?P<role>[\w -]+?) (?i:semestervikariat)(?: (?P<year>(?:19|20)\d{2}))?(?:, (?P<place>" + PLACE + r"))?")
SOCIAL_WORK_TRAINING = re.compile(r'\b(?:socionom\w*|psykosocialt behandlingsarbete|hälso- och sjukvårdskurator)\b', re.I)
PATIENT_CARE = re.compile(r'\b(?:patient(?:er|erna|en)?|sjukhus\w*|sjukvård\w*)\b', re.I)


def relief_assignment(text):
    if len(text) <= 190 and 'semestervikar' in text.casefold():
        return RELIEF_PREFIX.fullmatch(text) or RELIEF_SUFFIX.fullmatch(text)
    return None


def needs_relief_context(row):
    if row.get('source') != 'platsbanken':
        return False
    match = relief_assignment(row.get('title') or '')
    return bool(match and match['role'].casefold() == 'kurator' and not match.groupdict().get('unit'))


def clinical_social_work(text):
    return bool(text and SOCIAL_WORK_TRAINING.search(text) and PATIENT_CARE.search(text))
CARE_UNIT = re.compile(r"(?i:(?:till |på )?(?P<unit>" + '|'.join(map(re.escape, CARE_UNITS)) +
                       r"))(?: (?P<number>\d{1,3}))?"
                       rf"(?:(?: (?i:på) |, )(?P<name>Region {PLACE}|{PLACE}(?: kommun)?))?")


def care_unit(detail, target):
    match = CARE_UNIT.fullmatch(detail)
    if not match:
        return None
    label = ui_text(target, CARE_UNITS[match['unit'].casefold()])
    if match['number']:
        label += ' ' + match['number']
    if match['name']:
        label += ' · ' + match['name']
    return label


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


def regional_assignment(detail, target):
    match = REGIONAL_ASSIGNMENT.fullmatch(detail)
    if not match:
        return None
    place = match['place']
    if match['county']:
        if place not in COUNTY_NAMES:
            return None
        return ui_text(target, 'Assignment in {place} County', place=COUNTY_NAMES[place])
    return ui_text(target, 'Assignment in {place}', place=place)


def assignment_heading(text, target):
    if 'uppdrag' not in text.casefold() or len(text) > 180:
        return None
    body = text.rstrip('.!')
    value = seasonal_assignment(' '.join(body.split()), target) or regional_assignment(' '.join(body.split()), target)
    if value is None:
        return None
    ending = text[len(body):]
    if target in ('ja', 'zh-Hans', 'zh-Hant'):
        ending = ending.translate(str.maketrans({'.': '。', '!': '！'}))
    return value + ending
