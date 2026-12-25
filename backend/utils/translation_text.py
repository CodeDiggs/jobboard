"""Published facts and exact occupational terms kept separate from free-text translation."""
import json
import re
from collections import Counter
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple
from unicodedata import normalize

from babel import Locale
from babel.dates import get_month_names

from utils.clinical_translation import clinical_statement
from utils.municipal_translation import INDUSTRY_HIRING, SITE_HIRING, SITE_TITLE, workplace_sentence
from utils.countries import find_country
from utils.qualification_terms import experience_activities
from utils.source_policy import CATALOG
from utils.employment_terms import TITLE_TAGS, qualified_title
from utils.internship_translation import embassy_internship_title
from utils.published_fields import EMPLOYER_PASSAGES, published_description, published_pay
from utils.site_language import CATALOGS, LANGUAGES, ui_text
from utils.specialist_terms import specialist_meaning_preserved
from utils.phrase_titles import swedish_driver_title
from utils.conservatoire_titles import conservatoire_title
from utils.school_titles import school_title
from utils.title_qualifiers import qualified_role_title
from utils.swedish_assignments import (CARE_UNITS, COUNTY_NAMES, assignment_heading, care_unit, clinical_social_work, location_label,
                                      needs_relief_context, regional_assignment, relief_assignment, seasonal_assignment,
                                      swedish_countries, workplace_name)

# Latin letters and their combining marks stay within a word. Codes may touch
# Chinese or Japanese text, but PLN at the start of Czech PLNĚNÍ is not a currency.
CODE_NOTATION = json.loads((CATALOGS / 'listingCodes.json').read_text(encoding='utf-8'))
REVIEWED_TERMS = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'reviewed_translation_terms.json').read_text(encoding='utf-8'))
LATIN_WORD = CODE_NOTATION['latinWord']
CASE_INSENSITIVE_CODE = re.compile(CODE_NOTATION['caseInsensitiveCode'])
CZECH_ROLE_ENDING = re.compile(rf"(?<![{LATIN_WORD}]){CODE_NOTATION['czechRoleEnding']}(?![{LATIN_WORD}])", re.I)
# An employer can publish a link without a scheme or www. A slash and a
# nonempty path distinguish these references from ordinary dotted words.
BARE_WEB_PATH = re.compile(
    r"(?<![\w@./-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,24}/"
    r"(?:[^\s<>\"'()\[\]{},;]*[^\s<>\"'()\[\]{},;.!?:])")
FACT = re.compile(
    BARE_WEB_PATH.pattern + r"|"
    r"https?://[^\s<>]+|(?<![\w@])(?i:www\.)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+(?:/[^\s<>,;]*)?|[\w.%+\-]+@[\w.\-]+\.\w+"
    rf"|(?<![{LATIN_WORD}])(?:{CODE_NOTATION['code']}|{CASE_INSENSITIVE_CODE.pattern})(?![{LATIN_WORD}])"
    r"|\d+(?:(?:[,.\-–/:]|[ \u00a0\u202f](?=\d{3}(?!\d)))\d+)*(?:\s?[%‰])?|[$€£¥₹₩₫]"
)
NOTICE = re.compile(r"(?:vacancy (?:notice|announcement)|job (?:opening|vacancy))\s*[:：]\s*(\S.*)", re.I)
HIRING = tuple((language, re.compile(pattern + r'(?P<end>[.!]?)', re.I)) for language, pattern in (
    ('sv', r'(?P<role>.+?)\s+sökes'), ('sv', r'vi söker (?:en |ett )?(?P<role>.+?)'),
    ('en', r'(?:now hiring|hiring|wanted)\s*:\s*(?P<role>.+?)'),
    ('fr', r'poste à pourvoir\s*:\s*(?P<role>.+?)'),
))
SWEDISH_QUALIFIER = re.compile(r'(?P<role>[^.!?\n]{1,100}?)\s+(?:(?P<hiring>sökes)\s+)?'
                              r'(?P<detail>(?:med|för|till|inom|på)\s+\S.{0,180})', re.I)
QUALIFIER_CONDITION = re.compile(r'\b(?:inte|ej|ingen|inget|inga|utan|eller|endast|enbart|måste|förutom|krav|krävs|meriterande)\b', re.I)
NAMED_DESTINATION = re.compile(r'(?:till|för|på)\s+([A-ZÅÄÖ][\w’&-]*)[.!]?')
INTERESTS = {'med mekaniskt intresse': 'Interest in mechanics', 'med intresse för mekanik': 'Interest in mechanics',
             'med tekniskt intresse': 'Interest in technology', 'med intresse för teknik': 'Interest in technology',
             'med intresse för elektronik': 'Interest in electronics', 'med intresse för elteknik': 'Interest in electrical engineering'}
CARE_TRAINING = re.compile(r"krav:\s*utbildning som (?P<role>[\w -]+)\.", re.I)
STAFFING_CLIENT = 'hos en av våra kunder inom'
STAFFING_INTRO = re.compile(
    r'(?P<name>[^\r\n]{1,100}?) söker en (?P<role>[\w -]{1,80}) till ett '
    rf'(?P<kind>sommaruppdrag|bemanningsuppdrag) {STAFFING_CLIENT} '
    r'(?P<service>intensivvård|bild- och funktionsmedicin) i (?P<county>[\w -]+) län\.', re.I)
CARE_LICENCE = re.compile(r"du (?:ska|måste) vara legitimerad (?P<role>[\w -]+?)"
                          r"(?P<preferred>, gärna med erfarenhet av yrket och patientgrupperna)?\.", re.I)
SPECIALTIES = {'barnsjukvård': 'pediatric care', 'rehabilitering': 'rehabilitation'}
CARE_TEAM = re.compile(r"vi söker en (?P<role>[\w -]+?) med erfarenhet av (?P<specialty>" +
                       '|'.join(SPECIALTIES) + r") till vårt team på (?P<unit>[^.!?\n]+)\.", re.I)
DRIVING_LICENCE = re.compile(r"chauffeur\s+(?:permis\s+)?(?P<category>CE|C)(?P<adr>\s+ADR)?", re.I)
# Used only to disambiguate exact glossary entries. Employers can write the rest of a
# listing in any language, including within the same publisher's feed.
TITLE_VOCABULARIES = {"drhfpnc": "fr", "leforem": "fr", "choisirpublic": "fr", "frdiplomatie": "fr", "platsbanken": "sv", "werkennl": "nl", "taiwanjobs": "zh-Hant", "nva": "lv", "helsinkicity": "fi"}

SWEDISH_ASSIGNMENT_TITLE = re.compile(r'(?P<role>[^.!?\n]{1,100}?)\s+[-–—]\s+(?P<assignment>uppdrag i .{1,120})')
TAIWAN_EVENT = re.compile(r'《(?P<date>[0-9]{1,2}/[0-9]{1,2})(?P<station>艋舺|信義|北投|西門|景美|南港|內湖)站小徵》\s*')
TAIWAN_EVENT_SUFFIX = re.compile(r'\s*\((?P<date>[0-9]{1,2}/[0-9]{1,2})徵才\)$')
TAIWAN_STATIONS = {'艋舺': 'Bangka', '信義': 'Xinyi', '北投': 'Beitou', '西門': 'Ximen',
                   '景美': 'Jingmei', '南港': 'Nangang', '內湖': 'Neihu'}
TAIWAN_SIMPLIFIED_STATIONS = {'艋舺': '艋舺', '信義': '信义', '北投': '北投', '西門': '西门',
                              '景美': '景美', '南港': '南港', '內湖': '内湖'}
TAIWAN_SECURITY = re.compile(r'(?P<shift>日班\s*/\s*夜班|日班|夜班)\s*(?P<role>保全員|保全人員)\s*\((?P<place>百貨|大巨蛋|商辦|豪宅)\)')
TAIWAN_PLACES = {'百貨': 'Department store', '大巨蛋': 'Taipei Dome',
                 '商辦': 'Office building', '豪宅': 'Luxury residential building'}
TAIWAN_OFFICE_CLEANING = re.compile(r'(?P<size>小型|中型|大型)辦公室清潔(?:人員|員|工)?')
OFFICE_SIZES = {'小型': 'office_small', '中型': 'office_medium', '大型': 'office_large'}
CZECH_GENDER = re.compile(r'\s+(?:[-–—]\s+)?(?:M\s*[/+]\s*Ž|\(M\s*[/+]\s*Ž\))$', re.I)
CZECH_STATUS = re.compile(r'\s+(?:[-–—]\s+)?(?:(?P<limit>pouze|přednostně)\s+)?pro\s+(?P<status>ID\s*/\s*OZZ|OZZ\s*/\s*ID|OZZ|OZP)\s*$', re.I)
CZECH_AUTOMOTIVE = re.compile(r'\b(?:autoelektrikář(?:ka)?|autotroni[kč]\w*|autodiagnostik|(?:silničních )?motorových vozidel)\b', re.I)


PUBLISHER_TITLE_LANGUAGES = {'uradprace': 'cs', 'werkencw': 'nl', 'frdiplomatie': 'fr'}


# German titles address every gender with a marker inside the word or with
# both forms. Only a reviewed German occupation is reused: a star, colon,
# underscore or slash before "in" gives the reviewed spelling, and a pair is
# accepted only when both of its forms name the same reviewed occupation.
GERMAN_GENDER_SUFFIX = re.compile(r'(?P<stem>[^\W\d_][\w-]*[^\W\d_])(?:[*:_]|/-?)in')
GERMAN_GENDER_PAIR = re.compile(r'(?P<first>[^\W\d_][\w-]*[^\W\d_])\s*/\s*(?P<second>[^\W\d_][\w-]*[^\W\d_])')


class ListingField(NamedTuple):
    kind: str
    text: str
    language: str
    source: str = ''
    employer: str = ''
    context: str = ''
    detection_text: str = ''
    domain: str = ''
    literal_slots: tuple = ()


# Gender markers are fixed publisher labels, not words to translate. A model
# turns them into unrelated words, such as "(f/m/j)" for German "(w/m/d)".
FRENCH_GENDER = re.compile(r'\s+(?:H/F|F/H)\s*$', re.I)
FRENCH_GRADE_CODE = re.compile(r'\s+\d[A-Z]/\d{2}\s*$')
INNER_GENDER_TAG = re.compile(r'\s*\(\s*[mfwžhdx](?:\s*[/+]\s*[mfwžhdx]){1,2}\s*\)(?=\s)', re.I)


def title_parts(field, target):
    tag = TITLE_TAGS.search(field.text)
    role, suffix = (field.text[:tag.start()], tag[0]) if tag else (field.text, '')
    # A marker inside the heading keeps its published spelling and moves to
    # the end, so the role and its workplace are translated as one phrase.
    if len(inner := INNER_GENDER_TAG.findall(role)) == 1:
        role = INNER_GENDER_TAG.sub('', role, count=1)
        suffix = ' ' + inner[0].strip() + suffix
    # An unbracketed Czech "M/Ž" uses the reviewed label of the reading language.
    if not suffix and field.language in ('cs', '') and (czech := CZECH_GENDER.search(role)) and target in REVIEWED_TERMS['gender_m_f']:
        role = role[:czech.start()]
        suffix = ' (' + REVIEWED_TERMS['gender_m_f'][target] + ')'
    # French public-service titles end with an unbracketed "H/F" or "F/H"
    # (homme/femme), which reads as the reviewed label too.
    if not suffix and 'fr' in (field.language, TITLE_VOCABULARIES.get(field.source)) and (french := FRENCH_GENDER.search(role)) and target in REVIEWED_TERMS['gender_m_f']:
        role = role[:french.start()]
        suffix = ' (' + REVIEWED_TERMS['gender_m_f'][target] + ')'
    # Military hospital posts end with a pay grade code such as "5B/14",
    # which stays as published.
    if not suffix and 'fr' in (field.language, TITLE_VOCABULARIES.get(field.source)) and (grade := FRENCH_GRADE_CODE.search(role)):
        role, suffix = role[:grade.start()], ' · ' + grade[0].strip()
    # This Dutch publisher appends the workplace to the occupation in its headlines.
    island = re.search(r'\s+cura[cç]ao$', role, re.I) if field.language == 'nl' else None
    if island:
        place = Locale.parse(target, sep='-').territories['CW']
        return role[:island.start()], f' · {place}{suffix}'
    return role, suffix


def needs_title_description(row):
    return (needs_relief_context(row) or
            (row.get('source') == 'platsbanken' and SITE_TITLE.fullmatch(row.get('title') or '') is not None))


# Separate a known English occupation from a corroborated employer label.
# A trailing country word may be part of the published employer label, so
# retain that whole label verbatim, never infer a workplace from it.
EMPLOYER_TITLE = re.compile(r"(?P<role>[^()\r\n]{1,100}?)\s+[-–—]\s+(?P<label>[^()\r\n]{1,120})")


def named_employer_parts(text, company):
    if not company or not (match := EMPLOYER_TITLE.fullmatch(text.strip())):
        return None
    name = company.strip()
    label = match['label']
    if not name or not (label == name or
                        (label.startswith(name + ' ') and find_country(label[len(name):].strip()))):
        return None
    candidates = occupation_terms().get(occupation_key(match['role']), {}).get('en', ())
    if len(candidates) != 1:
        return None
    return match


# In a vacancy, "known occupation wanted in corroborated place" expresses
# recruitment, not a police notice. Do not match wanted-by, criminal,
# negative, conditional, unknown-role, or uncorroborated-place wording.
RECRUITMENT_WANTED = re.compile(
    r"(?P<role>[^()\r\n]{1,100}?)\s+wanted in\s+(?P<place>[^\W\d_][\w'’ -]{0,79}?)(?P<end>[.!]?)",
    re.I)


# Objectmanager can denote other operational roles. Require real-estate employer
# context and, if a place is stated in the title, corroboration by the listing.
PROPERTY_OBJECT_ROLE = re.compile(r"Objectmanager(?:\s+(?P<place>[^\W\d_][\w'’ -]{0,79}))?", re.I)
PROPERTY_EMPLOYER = re.compile(r"\b(?:rijksvastgoedbedrijf|vastgoedbedrijf|vastgoedbeheer|vastgoedmanagement)\b", re.I)
# A reviewed short workplace label can name a country whose stored ISO name
# contains a territorial qualifier. Never strip arbitrary location qualifiers.
PROPERTY_COUNTRY_ALIASES = {"sint maarten": "SX"}


def property_management_context(row):
    match = PROPERTY_OBJECT_ROLE.fullmatch((row.get("title") or "").strip())
    if not match or not PROPERTY_EMPLOYER.search(row.get("company") or ""):
        return None
    place = match["place"]
    if not place:
        return ""
    locations = (row, *row.get("locations", []))
    names = [part.strip() for location in locations
             for value in (location.get("region"), location.get("country"))
             if isinstance(value, str) for part in value.split(",")]
    if any(occupation_key(place) == occupation_key(name) for name in names):
        return place
    code = PROPERTY_COUNTRY_ALIASES.get(occupation_key(place))
    if code and any((country := find_country(location.get("country"))) and country.code == code
                    for location in locations):
        return place
    return None


def recruitment_place(row):
    match = RECRUITMENT_WANTED.fullmatch((row.get("title") or "").strip())
    if not match or len(occupation_terms().get(occupation_key(match["role"]), {}).get("en", ())) != 1:
        return ""
    place = match["place"]
    names = [part.strip() for location in (row, *row.get("locations", []))
             for value in (location.get("region"), location.get("country"))
             if isinstance(value, str) for part in value.split(",")]
    return place if any(occupation_key(place) == occupation_key(name) for name in names) else ""


def listing_field(row, kind, *, title_description=None):
    source = row.get('source') or ''
    hint = PUBLISHER_TITLE_LANGUAGES.get(source, '') if kind == 'title' else ''
    correction = None
    if kind == 'title':
        if source == 'platsbanken' and ' | ' in row[kind]:
            role, _, remainder = row[kind].partition(' | ')
            if remainder.strip() and set(occupation_terms().get(occupation_key(role), ())) == {'sv'}:
                hint = 'sv'
        titles = reviewed_titles().get(source, {})
        correction = titles.get(row[kind])
        if correction is None and titles and (plan := qualified_title(row[kind], source)):
            correction = titles.get(plan.role)
    company = row.get('company') or ''
    employer_specific = ((correction and 'employer' in correction) or
                         (kind == 'title' and named_employer_parts(row[kind], company) is not None) or
                         (kind == 'title' and source == 'platsbanken' and company == 'Allakando AB'
                          and row[kind].startswith('Allakando läxhjälp')) or
                         (kind == 'description' and (company in EMPLOYER_PASSAGES.get(source, {}) or
                          (source == 'platsbanken' and STAFFING_CLIENT in (row.get(kind) or '').casefold()))))
    employer = company if employer_specific else ''
    confirmed = ''
    if kind == 'title' and re.search(r'\bsökes till\b', row[kind], re.I):
        # A card and its details both carry the published employer and locations.
        match = re.search(r'\bsökes\s+(till\s+[^()!.]+)', row[kind], re.I)
        name = workplace_name(match[1].strip()) if match else None
        locations = [row, *row.get('locations', [])]
        if name and (name == company or any(name == place.get('region') for place in locations)):
            confirmed = name
        elif source == 'platsbanken' and name and (title := SITE_TITLE.fullmatch(row[kind])):
            description = title_description or row.get('description') or ''
            for sentence in re.split(r'(?<=[.!?])\s+|[\r\n]+', description):
                ad = SITE_HIRING.fullmatch(sentence.strip())
                if ad and ad['site'] == name and occupation_key(ad['role']) == occupation_key(title['role']):
                    confirmed = name
                    break
    if kind == 'title' and not confirmed:
        confirmed = recruitment_place(row)
    domain = ''
    if kind == 'title' and needs_relief_context(row) and clinical_social_work(title_description or row.get('description')):
        domain = 'clinical'
    if kind == 'title' and (property_place := property_management_context(row)) is not None:
        domain, confirmed = 'property_management', property_place
    return ListingField(kind, row[kind], hint, source, employer, confirmed, domain=domain)


def occupation_key(text):
    # Keep accents, words and their order. Employers vary case, nonbreaking spaces
    # and spacing around a slash when publishing the same occupational title.
    return re.sub(r'\s*/\s*', '/', ' '.join(normalize('NFC', text).lower().split()))


@lru_cache(maxsize=1)
def occupation_terms():
    entries = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'occupation_terms.json').read_text(encoding='utf-8'))
    index = {}
    for english, translations in entries.items():
        aliases = translations.get('aliases', {})
        terms = {'en': english, **{lang: word for lang, word in translations.items() if lang != 'aliases'}}
        for language in terms.keys() | aliases.keys():
            spellings = aliases.get(language, [])
            if language in terms:
                spellings = [terms[language], *spellings]
            for spelling in spellings:
                senses = index.setdefault(occupation_key(spelling), {}).setdefault(language, [])
                if terms not in senses:
                    senses.append(terms)
    return index


@lru_cache(maxsize=1)
def reviewed_titles():
    path = Path(__file__).resolve().parents[1] / 'data' / 'reviewed_titles.json'
    return json.loads(path.read_text(encoding='utf-8'))


@lru_cache(maxsize=1)
def reviewed_role_spellings():
    forms = {}
    for source, titles in reviewed_titles().items():
        for title, entry in titles.items():
            if 'employer' in entry:
                continue
            tag = TITLE_TAGS.search(title)
            role = title[:tag.start()] if tag else title
            values = {}
            for language, translation in entry['translations'].items():
                # Only reuse a tagged correction if we can account for its whole tag.
                if tag:
                    translated_tag = TITLE_TAGS.search(translation)
                    if not translated_tag or occupation_key(translated_tag[0]) != occupation_key(tag[0]):
                        continue
                    translation = translation[:translated_tag.start()]
                values[language] = translation
            forms.setdefault((source, occupation_key(role)), []).append((entry['language'], values))
    return forms


def reviewed_role(field, body, suffix, target):
    renderings = set()
    for language, translations in reviewed_role_spellings().get((field.source, occupation_key(body)), ()):
        if target == language:
            renderings.add(field.text)
        elif target in translations:
            value = translations[target] + suffix
            if facts_preserved(field.text, value):
                renderings.add(value)
    return renderings.pop() if len(renderings) == 1 else None


def german_gendered_senses(role):
    if match := GERMAN_GENDER_SUFFIX.fullmatch(role):
        return occupation_terms().get(occupation_key(match['stem']), {}).get('de')
    if match := GERMAN_GENDER_PAIR.fullmatch(role):
        first, second = (occupation_terms().get(occupation_key(match[name]), {}).get('de')
                         for name in ('first', 'second'))
        if first and first == second and occupation_key(match['first']) != occupation_key(match['second']):
            return first
    return None


def occupation_title(field, target):
    # A changed employer title is a different text and must never reuse this correction.
    correction = reviewed_titles().get(field.source, {}).get(field.text)
    if correction and ('employer' not in correction or correction['employer'] == field.employer):
        if target == correction['language']:
            return field.text
        if target in correction['translations']:
            return correction['translations'][target]
    body, suffix = title_parts(field, target)
    if value := reviewed_role(field, body, suffix, target):
        return value
    notice = NOTICE.fullmatch(body)
    role = ' '.join((notice[1] if notice else body).split())
    if licence := DRIVING_LICENCE.fullmatch(role):
        if not notice and target == 'fr':
            return field.text
        template = ('Driver with a category {category} licence and ADR qualification' if licence['adr']
                    else 'Driver with a category {category} licence')
        value = ui_text(target, template, category=licence['category'])
    else:
        candidates = occupation_terms().get(occupation_key(role))
        gendered = None if candidates or notice else german_gendered_senses(role)
        if gendered:
            candidates = {'de': gendered}
        if not candidates:
            return None
        source = 'de' if gendered else 'en' if notice else field.language
        if not source:
            vocabulary = TITLE_VOCABULARIES.get(field.source)
            if vocabulary in candidates:
                source = vocabulary
            elif role.isascii() and ' ' not in role and re.search('[A-Za-z]', role):
                # E.g. the English "Conductor" differs from the Spanish driving occupation.
                source = 'en'
        elif not notice and source not in candidates and (' ' in role or not role.isascii()):
            # A publisher's usual language is a hint. Employers also post recognized
            # foreign titles, including Swedish occupations on a Finnish listing.
            source = None
        senses = candidates.get(source, ()) if source else [terms for entries in candidates.values() for terms in entries]
        # Some languages use the same word for a singular and a plural, or for
        # distinct occupations. Reuse a spelling only if the readings agree here.
        in_target = candidates.get(target, ())
        values = {role if not notice and terms in in_target else terms[target] for terms in senses}
        if len(values) != 1:
            return None
        value = values.pop()
        if (notice and target == 'en') or (not notice and value == role):
            return field.text
    if notice:
        value = ui_text(target, 'Vacancy notice: {role}', role=value)
        if target == 'en' and value.casefold() == body.casefold():
            return field.text
    return value + suffix


def hiring_title(field, target):
    body, suffix = title_parts(field, target)
    for language, pattern in HIRING:
        if not (match := pattern.fullmatch(body)):
            continue
        role = match['role']
        translated = occupation_title(field._replace(text=role, language=language), target)
        if translated is None:
            return None
        if language == target and translated == role:
            return field.text
        ending = match['end']
        if target in ('ja', 'zh-Hans', 'zh-Hant'):
            ending = {'.': '。', '!': '！'}.get(ending, ending)
        return ui_text(target, 'Hiring: {role}', role=translated) + ending + suffix
    return None


class OccupationWithQualifier(NamedTuple):
    role: str
    heading: str
    detail: str
    suffix: str
    workplace: str | None
    confirmed: bool

    def display(self, detail):
        return self.heading + ' · ' + detail + self.suffix

    def reviewed(self, target):
        text = self.detail.rstrip('.!')
        message = INTERESTS.get(occupation_key(text))
        detail = ' '.join(text.split())
        if re.fullmatch(r'(?:till|på) arbetsmarknadsenheten', detail, re.I):
            return self.with_ending(REVIEWED_TERMS['employment_services_unit'][target], target)
        value = ui_text(target, message) if message else (care_unit(detail, target) or seasonal_assignment(detail, target))
        if self.workplace and self.confirmed:
            value = location_label(self.workplace, target)
        return self.with_ending(value, target) if value else None

    def with_ending(self, value, target):
        text = self.detail.rstrip('.!')
        ending = self.detail[len(text):]
        if target in ('ja', 'zh-Hans', 'zh-Hant'):
            ending = ending.translate(str.maketrans({'.': '。', '!': '！'}))
        return self.display(value + ending)


@lru_cache(maxsize=4096)
def swedish_title_qualifier(field, target):
    if len(field.text) > 300 or not re.search(r'\s(?:med|för|till|inom|på)\s', field.text, re.I):
        return None
    body, suffix = title_parts(field, target)
    match = SWEDISH_QUALIFIER.fullmatch(body)
    if not match or QUALIFIER_CONDITION.search(match['detail']):
        return None
    role = match['role']
    # An employer can write in Swedish in any country. Require a Swedish
    # occupation, even when the feed usually publishes in another language.
    key = occupation_key(role)
    if 'sv' not in occupation_terms().get(key, {}) and not any(
            lang == 'sv' for lang, _ in reviewed_role_spellings().get((field.source, key), ())):
        return None
    translated = occupation_title(field._replace(text=role, language='sv'), target)
    if not translated:
        return None
    heading = ui_text(target, 'Hiring: {role}', role=translated) if match['hiring'] else translated
    name = workplace_name(match['detail'].rstrip('.!')) if match['hiring'] else None
    confirmed = bool(name and (name == field.context or name.casefold() in swedish_countries()))
    return OccupationWithQualifier(translated, heading, match['detail'], suffix, name, confirmed)


def qualifier_name_preserved(detail, value):
    name = NAMED_DESTINATION.fullmatch(detail)
    return not name or re.search(rf'(?<![{LATIN_WORD}]){re.escape(name[1])}(?![{LATIN_WORD}])', value) is not None


def staffing_introduction(field, target):
    if not field.employer or not (match := STAFFING_INTRO.fullmatch(field.text)):
        return None
    # An agency may omit its legal suffix in its own prose. Preserve the spelling
    # it publishes and translate only a claim that matches the listing's employer.
    name = match['name']
    if name.casefold().removesuffix(' ab') != field.employer.casefold().removesuffix(' ab'):
        return None
    county = COUNTY_NAMES.get(match['county'])
    role = occupation_title(field._replace(kind='title', text=match['role'], language='sv'), target)
    if not county or not role:
        return None
    if target in ('cs', 'en', 'es', 'fr', 'ms', 'vi') and not role.split()[0].isupper():
        role = role[:1].lower() + role[1:]
    kind = 'staffing_summer' if match['kind'].casefold() == 'sommaruppdrag' else 'staffing_placement'
    service = 'intensive_care' if match['service'].casefold() == 'intensivvård' else 'imaging_and_physiology'
    return REVIEWED_TERMS['healthcare_staffing'][target].format(
        employer=name, role=role, county=county, assignment=REVIEWED_TERMS[kind][target],
        specialty=REVIEWED_TERMS[service][target])


def care_description(field, target):
    if field.source != 'platsbanken':
        return None
    if intro := staffing_introduction(field, target):
        return intro
    if wording := clinical_statement(field.text, target, REVIEWED_TERMS):
        return wording
    match = CARE_TRAINING.fullmatch(field.text) or CARE_LICENCE.fullmatch(field.text) or CARE_TEAM.fullmatch(field.text)
    if not match or 'sv' not in occupation_terms().get(occupation_key(match['role']), {}):
        return None
    role = occupation_title(field._replace(kind='title', language='sv', text=match['role']), target)
    if not role:
        return None
    if target in ('vi', 'en', 'fr', 'es', 'ms', 'cs'):
        role = role[:1].lower() + role[1:]
    if match.re is CARE_TRAINING:
        return ui_text(target, 'Required training: {role}.', role=role)
    if match.re is CARE_LICENCE:
        value = ui_text(target, 'You must be licensed to practise in this profession: {role}.', role=role)
        if match['preferred']:
            join = '' if target in ('ja', 'zh-Hans', 'zh-Hant') else ' '
            value += join + ui_text(target, 'Experience in this profession and with these patient groups is preferred.')
        return value
    unit = care_unit(match['unit'], target)
    if unit:
        return ui_text(target, 'Our team in {unit} is recruiting for this role: {role}. We are looking for experience in {specialty}.',
                       role=role, unit=unit, specialty=ui_text(target, SPECIALTIES[match['specialty'].casefold()]))
    return None


def structured_assignment_title(field, target):
    if field.source != 'platsbanken':
        return None
    body, suffix = title_parts(field, target)
    if not (match := SWEDISH_ASSIGNMENT_TITLE.fullmatch(body)):
        return None
    role = occupation_title(field._replace(kind='title', text=match['role'], language='sv'), target)
    assignment = regional_assignment(match['assignment'], target)
    if role and assignment:
        return role + ' · ' + assignment + suffix
    return None


def relief_title(field, target):
    if field.source != 'platsbanken' or not (match := relief_assignment(field.text)):
        return None
    parts = match.groupdict()
    unit = parts.get('unit')
    if unit and unit.casefold() not in CARE_UNITS:
        return None
    role = match['role']
    if role.casefold() == 'kurator':
        if field.domain != 'clinical' and (not unit or unit.casefold() not in ('medicinkliniken', 'rehabkliniken', 'rehabiliteringskliniken', 'barnavdelningen')):
            return None
        translated = ui_text(target, 'Healthcare social worker')
    else:
        if 'sv' not in occupation_terms().get(occupation_key(role), {}):
            return None
        translated = occupation_title(field._replace(text=role, language='sv'), target)
    if not translated:
        return None
    labels = [translated]
    if unit:
        labels.append(care_unit(unit, target))
    if year := parts.get('year'):
        labels.append(ui_text(target, 'Annual leave cover in {year}', year=year))
    else:
        labels.append(ui_text(target, 'Annual leave cover'))
    if place := parts.get('place'):
        labels.append(place)
    return ' · '.join(labels)


def czech_occupation_title(field, target):
    if field.language != 'cs' or len(field.text) > 300:
        return None
    text = field.text.strip()
    gender = CZECH_GENDER.search(text)
    if gender:
        text = text[:gender.start()]
    status = CZECH_STATUS.search(text)
    if status:
        text = text[:status.start()]
        if not gender and (gender := CZECH_GENDER.search(text)):
            text = text[:gender.start()]
    vehicle = CZECH_AUTOMOTIVE.search(text)
    if not (gender or status or vehicle):
        return None
    if vehicle:
        # The standalone "diagnostik" can also be a medical occupation.
        # A recognized vehicle role supplies its domain for this coordinated title.
        sections = re.split(r'\s+[-–—]\s+', text)
        result = []
        for section in sections:
            labels = []
            for part in section.split('/'):
                role = part.strip()
                if role.casefold() == 'diagnostik':
                    role = 'Diagnostik motorových vozidel'
                label = occupation_title(field._replace(text=role), target)
                if not label:
                    return None
                labels.append(label)
            result.append(' / '.join(labels))
        heading = ' · '.join(result)
    else:
        heading = occupation_title(field._replace(text=text), target)
    if not heading:
        return None
    if target == 'cs':
        return field.text
    if status:
        qualifier = {'': 'eligible_status', 'pouze': 'only_status', 'přednostně': 'preferred_status'}[
            (status['limit'] or '').casefold()]
        code = ''.join(status['status'].upper().split())
        heading += ' · ' + REVIEWED_TERMS[qualifier][target].format(status=code)
    if gender:
        heading += ' (' + REVIEWED_TERMS['gender_m_f'][target] + ')'
    return heading if facts_preserved(field.text, heading) else None


def taiwan_structured_title(field, target):
    if field.source != 'taiwanjobs':
        return None
    text = normalize('NFKC', field.text)
    prefix = TAIWAN_EVENT.match(text)
    event = prefix or TAIWAN_EVENT_SUFFIX.search(text)
    if event:
        try:
            month, day = map(int, event['date'].split('/'))
            date(2000, month, day)  # Validate the stated month/day without inventing a year.
        except ValueError:
            return None
        text = text[event.end():] if prefix else text[:event.start()]
    match = TAIWAN_SECURITY.fullmatch(text)
    office = TAIWAN_OFFICE_CLEANING.fullmatch(text)
    if not (match or office or event):
        return None
    if office:
        size = REVIEWED_TERMS[OFFICE_SIZES[office['size']]][target]
        parts = [REVIEWED_TERMS['office_cleaner_size'][target].format(size=size)]
    else:
        role = occupation_title(field._replace(text=match['role'] if match else text, language='zh-Hant'), target)
        if not role:
            return None
        parts = [role]
    if target == 'zh-Hant':
        return field.text
    if match:
        shift = {'日班/夜班': 'Day/night shifts', '日班': 'Day shift', '夜班': 'Night shift'}[''.join(match['shift'].split())]
        parts.extend((ui_text(target, shift), ui_text(target, TAIWAN_PLACES[match['place']])))
    if prefix:
        station = (TAIWAN_SIMPLIFIED_STATIONS[prefix['station']] if target == 'zh-Hans'
                   else prefix['station'] if target == 'ja' else TAIWAN_STATIONS[prefix['station']])
        parts.append(ui_text(target, 'Recruitment event {date} (MM/DD) at {station} Employment Service Station',
                             date=prefix['date'], station=station))
    elif event:
        parts.append(REVIEWED_TERMS['recruitment_event_date'][target].format(date=event['date']))
    value = ' · '.join(parts)
    return value if facts_preserved(field.text, value) else None


SCIENTIFIC_TITLE = re.compile(r"(?P<senior>senior )?scientist\s+[-–—]\s+(?P<specialty>asphalt applications|paints and coatings)", re.I)
SCIENTIFIC_SPECIALTIES = {"asphalt applications": "Asphalt applications", "paints and coatings": "Paints and coatings"}


def scientific_title(field, target):
    # Only translate exact known specialties. Do not reinterpret an unfamiliar
    # qualifier or infer a degree, seniority, employer, or research subject.
    body, suffix = title_parts(field, target)
    match = SCIENTIFIC_TITLE.fullmatch(body)
    if not match:
        return None
    if target == "en":
        return field.text
    message = "Senior scientist in {specialty}" if match["senior"] else "Scientist in {specialty}"
    return ui_text(target, message, specialty=ui_text(target, SCIENTIFIC_SPECIALTIES[match["specialty"].casefold()])) + suffix


FRENCH_HEAVY_VEHICLE_TITLE = re.compile(
    r"(?P<role>mécanicien(?:ne|\(ne\))? (?:PL|poids lourds?))\s+[-–—]\s+"
    r"(?P<employer>SDIS (?:de la |de l['’]|du |des |de )[^\n]{1,100})", re.I)
# Recognize the French occupational abbreviation only in a confirmed employer
# name, not arbitrary role qualifiers (e.g. alternance, a condition or location).
SDIS_EMPLOYERS = {
    "sdis de la réunion": "SDIS de La Réunion",
    "sdis de la guadeloupe": "SDIS de la Guadeloupe",
    "sdis de la martinique": "SDIS de la Martinique",
    "sdis de la guyane": "SDIS de la Guyane",
}


def french_heavy_vehicle_title(field, target):
    if field.source not in ("choisirpublic", "frdiplomatie", "leforem"):
        return None
    body, suffix = title_parts(field, target)
    match = FRENCH_HEAVY_VEHICLE_TITLE.fullmatch(body)
    if not match or occupation_key(match["employer"]) not in SDIS_EMPLOYERS:
        return None
    if target == "fr":
        return field.text
    role = occupation_title(field._replace(text=match["role"], language="fr"), target)
    if role:
        # Keep the actual employer name, including its original place name.
        return role + " · " + match["employer"] + suffix
    return None


SWEDISH_TEACHER = re.compile(r"gymnasielärare i (?P<subject>svenska|engelska|matematik|fysik|kemi|biologi)", re.I)
TEACHER_SUBJECTS = {"svenska": "Swedish language", "engelska": "English language",
                    "matematik": "Mathematics", "fysik": "Physics", "kemi": "Chemistry", "biologi": "Biology"}
TAIWAN_COST_ACCOUNTANT = re.compile(r"成本會計\s*\((?P<city>台北|臺北|台中|臺中|高雄)\)")
TAIWAN_CITY = {"台北": "Taipei", "臺北": "Taipei", "台中": "Taichung", "臺中": "Taichung", "高雄": "Kaohsiung"}


def subject_teacher_title(field, target):
    if field.source != "platsbanken":
        return None
    body, suffix = title_parts(field, target)
    match = SWEDISH_TEACHER.fullmatch(body)
    if not match:
        return None
    return ui_text(target, "Upper-secondary teacher of {subject}",
                   subject=ui_text(target, TEACHER_SUBJECTS[match["subject"].casefold()])) + suffix


def taiwan_accounting_title(field, target):
    if field.source != "taiwanjobs":
        return None
    match = TAIWAN_COST_ACCOUNTANT.fullmatch(normalize("NFKC", field.text))
    if not match:
        return None
    if target == "zh-Hant":
        return field.text
    role = occupation_title(field._replace(text="成本會計", language="zh-Hant"), target)
    if not role:
        return None
    return role + " · " + ui_text(target, TAIWAN_CITY[match["city"]])


LEAN_TITLE = re.compile(r"(?P<role>lean (?:manufacturing )?engineer)\s+[-–—]\s+(?P<industry>automotive|manufacturing)", re.I)
LEAN_INDUSTRIES = {"automotive": "Automotive industry", "manufacturing": "Manufacturing industry"}


def lean_engineer_title(field, target):
    body, suffix = title_parts(field, target)
    match = LEAN_TITLE.fullmatch(body)
    if not match:
        return None
    if target == "en":
        return field.text
    role = occupation_title(field._replace(text=match["role"], language="en"), target)
    if role:
        return role + " · " + ui_text(target, LEAN_INDUSTRIES[match["industry"].casefold()]) + suffix
    return None


ALLAKANDO_TUTOR = re.compile(
    r"Allakando läxhjälp,? (?P<city>[^,\d\n]+), privatlärare"
    r"(?: (?P<lessons>\d+(?:[-–]\d+)?) lektion(?:er)?/vecka)?, (?P<subject>[^,\n]+)")
TUTOR_SUBJECTS_VI = {"matematik": "môn Toán", "engelska": "tiếng Anh", "spanska": "tiếng Tây Ban Nha",
                     "franska": "tiếng Pháp", "generellt studiestöd": "hỗ trợ học tập",
                     "allmän läxhjälp": "hỗ trợ làm bài tập"}


def tutoring_title(field, target):
    if target != "vi" or field.source != "platsbanken" or field.employer != "Allakando AB":
        return None
    match = ALLAKANDO_TUTOR.fullmatch(field.text)
    if not match or not (subject := TUTOR_SUBJECTS_VI.get(match["subject"].casefold())):
        return None
    frequency = f" · {match['lessons']} buổi/tuần" if match["lessons"] else ""
    return f"Gia sư {subject} tại {match['city']} · Allakando{frequency}"


EEAS_TRAINEESHIP = re.compile(
    r"(?P<notice>EEAS vacancy:\s*)?funded traineeship(?P<plural>s?) for young graduates at the "
    r"(?:EU|European Union) (?:Delegation (?:to|in)|(?P<permanent>Permanent Mission) to) (?P<host>[^\n]+?)"
    r"(?:\s+[-–—]\s+(?P<section>Political, Press and Information Section|Multiple sections))?", re.I)
EEAS_HEADINGS = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'reviewed_eeas_traineeships.json').read_text(encoding='utf-8'))
EEAS_ORGANIZATIONS = {
    "the world trade organization": "wto",
    "the united nations and other international organizations in geneva": "un_geneva",
}
EEAS_REGIONS_VI = {
    "switzerland and liechtenstein": "phụ trách Thụy Sĩ và Liechtenstein",
    "guyana, suriname and caricom": "phụ trách Guyana, Suriname và Cộng đồng Caribe (CARICOM)",
}


# A trainee in a named department and a funded placement for graduates
# carry different claims. Translate only a complete, source-matched title.
EEAS_SECTION_TRAINEE = re.compile(
    r"Trainee at the (?P<unit>[^()]{1,80}?) Section of the (?:EU|European Union) Delegation "
    r"(?:to|in) (?P<host>.{4,80})", re.I)
EEAS_FUNDED_FR = re.compile(
    r"Stage subventionné pour jeunes diplômés au sein de la Délégation de l['’](?:UE|Union européenne) "
    r"(?P<location>.{1,90})", re.I)


def eeas_host_market(policy):
    markets = policy.get("markets", ())
    if policy.get("collector") == "eeas" and len(markets) == 1 and not policy.get("eeas_office"):
        return markets[0]
    return None


def eeas_grant_summary(field, target):
    # Only the complete, controlled French synopsis explicitly states both
    # facts. A mission's location alone implies neither citizenship nor pay.
    code = eeas_host_market(CATALOG.get(field.source, {}))
    source = EEAS_HEADINGS["fr"]
    words = EEAS_HEADINGS.get(target)
    if not words or code not in source["citizens"] or code not in words["citizens"]:
        return None
    expected = source["grant_summary"].format(citizens=source["citizens"][code])
    if normalize("NFC", field.text) != expected:
        return None
    if target == "fr":
        return field.text
    return words["grant_summary"].format(citizens=words["citizens"][code])


def eeas_country_placement(field, target, policy):
    code = eeas_host_market(policy)
    if not code or field.kind != "title" or target not in EEAS_HEADINGS:
        return None
    if len(field.text) > 260 or len(field.text.splitlines()) != 1:
        return None
    words = EEAS_HEADINGS[target]
    host = words["hosts"].get(code)
    if not host:
        return None
    text = " ".join(normalize("NFC", field.text).split())
    mission = words["delegation"].format(host=host)
    if match := EEAS_SECTION_TRAINEE.fullmatch(text):
        country = find_country(match["host"])
        unit = INSTITUTIONAL_TERMS["units"].get(occupation_key(match["unit"].replace("&", " and ")))
        if not country or country.code != code or not unit:
            return None
        if target == "en":
            return field.text
        heading = words["trainee"].format(unit=unit[target], mission=mission)
    elif match := EEAS_FUNDED_FR.fullmatch(text):
        if match["location"].casefold() != EEAS_HEADINGS["fr"]["hosts"].get(code, "").casefold():
            return None
        if target == "fr":
            return field.text
        heading = words["title"].format(placement=words["singular"], mission=mission)
    else:
        return None
    return heading if facts_preserved(field.text, heading) else None


def eeas_traineeship_title(field, target):
    policy = CATALOG.get(field.source, {})
    if policy.get("collector") != "eeas":
        return None
    match = EEAS_TRAINEESHIP.fullmatch(field.text.strip())
    if not match:
        return eeas_country_placement(field, target, policy)
    host = match["host"].casefold().replace("organisation", "organization")
    organization = EEAS_ORGANIZATIONS.get(host)
    if organization and target == "en":
        return field.text
    words = EEAS_HEADINGS.get(target)
    if not words:
        return None
    if organization:
        relationship = words[organization]
    elif target == "vi" and host in EEAS_REGIONS_VI:
        relationship = EEAS_REGIONS_VI[host]
    elif target == "vi" and (country := find_country(match["host"])) and (place := Locale.parse("vi").territories.get(country.code)):
        relationship = f"tại {place}"
    else:
        return None
    mission = words["permanent" if match["permanent"] else "delegation"].format(host=relationship)
    placement = words["plural" if match["plural"] else "singular"]
    section = (match["section"] or "").casefold()
    heading = words["multiple" if section == "multiple sections" else "title"].format(mission=mission, placement=placement)
    if section and section != "multiple sections":
        heading += f" ({words['section']})"
    return (words["notice"] + ": " if match["notice"] else "") + heading


# A vacancy title can name a hiring unit after the occupation. Do not treat
# "Section" as a document subdivision in that grammatical context. Resolve
# only reviewed institutional names and recognized roles, not an arbitrary
# string ending in Section. The same vocabulary works across publishers.
INSTITUTIONAL_SECTION_TITLE = re.compile(
    r"(?P<role>[^,()\r\n]{1,80}?)\s*"
    r"(?:\((?P<specialty>[A-Za-z][A-Za-z -]{0,40})\))?"
    r"(?P<relation>,\s*|\s+in\s+(?:the\s+)?|\s+[-–—]\s+)"
    r"(?P<unit>[^()\r\n]{1,100}?)(?:\s+\((?P<acronym>[A-Z][A-Z0-9]{1,10})\))?\s+Section",
    re.I)
# Reviewed department and specialty vocabulary is independent of the role.
# Keep the source acronym literally; translating GIN as a word is not valid.
INSTITUTIONAL_TERMS = json.loads((Path(__file__).resolve().parents[1] / 'data' /
                                  'reviewed_institutional_terms.json').read_text(encoding='utf-8'))


# A parenthetical policy portfolio is neither a department name nor a
# publication-language qualifier. Match a recognized policy occupation and
# a complete comma-separated list of reviewed policy areas. Do not discard
# unfamiliar qualifiers or infer additional fields of work.
POLICY_PORTFOLIO_TITLE = re.compile(
    r"(?P<role>Senior policy officer|Policy officer)\s+\((?P<areas>[A-Za-z][A-Za-z ,\-]{0,119})\)",
    re.I)


def policy_portfolio_title(field, target):
    if field.kind != "title" or target not in LANGUAGES:
        return None
    match = POLICY_PORTFOLIO_TITLE.fullmatch(field.text.strip())
    if not match:
        return None
    portfolios = INSTITUTIONAL_TERMS["portfolios"]
    keys = [occupation_key(area) for area in match["areas"].split(",")]
    if not (1 <= len(keys) <= 4 and len(set(keys)) == len(keys) and all(key in portfolios for key in keys)):
        return None
    role = occupation_title(field._replace(text=match["role"], language="en", employer="", context=""), target)
    if role is None:
        return None
    if target == "en":
        return field.text
    areas = [portfolios[key][target] for key in keys]
    if target in ("ja", "zh-Hans", "zh-Hant"):
        value = role + "（" + "、".join(areas) + "）"
    else:
        value = role + " (" + ", ".join(areas) + ")"
    return value if facts_preserved(field.text, value) else None


def institutional_role(role, target):
    # Secretary and political officer here are positions in a named unit or
    # staff category, not a secretary of state or a military political
    # officer. Elsewhere the usual occupation rules apply.
    if role == 'secretary':
        return INSTITUTIONAL_TERMS['secretary'][target]
    if role in INSTITUTIONAL_TERMS['roles']:
        return INSTITUTIONAL_TERMS['roles'][role][target]
    candidates = {terms[target] for terms in occupation_terms().get(role, {}).get('en', ()) if target in terms}
    return candidates.pop() if len(candidates) == 1 else None


# EEAS delegations publish locally recruited posts as "ROLE - LOCAL AGENT
# GROUP III". Local Agent is an EU staff category, not a sales agent, and
# the group is its grade. Some delegations (Jordan) write the long form
# "ROLE LOCAL AGENT GROUP I JOB POSITION NUMBER 231201– UNIT SECTION". Match
# only these complete forms, with a reviewed role and, when named, a reviewed unit.
EEAS_LOCAL_AGENT = re.compile(
    r"(?P<role>[A-Za-z][A-Za-z ]{1,60}?)\s+(?:[-–—]\s+)?LOCAL AGENT GROUP (?P<grade>I|II|III|IV|V|VI)"
    r"(?:\s+JOB POSITION NUMBER\s+(?P<number>[0-9]{3,8}))?"
    r"(?:\s*[-–—]\s*(?P<unit>[A-Za-z][A-Za-z &,]{2,80}?)\s+SECTION)?", re.I)


def eeas_local_agent_title(field, target):
    if field.kind != 'title' or target not in LANGUAGES:
        return None
    if CATALOG.get(field.source, {}).get('collector') != 'eeas':
        return None
    match = EEAS_LOCAL_AGENT.fullmatch(' '.join(field.text.split()))
    if not match:
        return None
    if target == 'en':
        return field.text
    role = institutional_role(occupation_key(match['role']), target)
    if role is None:
        return None
    value = INSTITUTIONAL_TERMS['local_agent'][target].format(role=role, grade=match['grade'].upper())
    if match['unit']:
        unit = INSTITUTIONAL_TERMS['units'].get(occupation_key(match['unit'].replace('&', ' and ').replace(',', ' and ')))
        if unit is None:
            return None
        value += ' · ' + unit[target]
    if match['number']:
        value += ' · ' + INSTITUTIONAL_TERMS['position_number'][target].format(number=match['number'])
    return value if facts_preserved(field.text, value) else None


def institutional_section_title(field, target):
    if field.kind != 'title' or target not in LANGUAGES:
        return None
    match = INSTITUTIONAL_SECTION_TITLE.fullmatch(field.text.strip())
    if not match:
        return None
    unit_key = occupation_key(match['unit'].replace('&', ' and '))
    units = INSTITUTIONAL_TERMS['units']
    if unit_key not in units:
        return None
    role = occupation_key(match['role'])
    wording = institutional_role(role, target)
    if wording is None:
        return None
    unit = units[unit_key][target]
    if match['specialty']:
        specialty = INSTITUTIONAL_TERMS['specialties'].get(occupation_key(match['specialty']))
        if role not in ('policy officer', 'senior policy officer') or not specialty:
            return None
        value = specialty[target].format(role=wording)
        wording = value
    acronym = match['acronym']
    if acronym:
        if not re.fullmatch(r'[A-Z][A-Z0-9]{1,10}', acronym):
            return None
        unit += f' ({acronym})'
    if target == 'en':
        return field.text
    # In Vietnamese an explicit "in" is natural as "tại". Other locales use
    # an unambiguous title separator between the occupation and named unit;
    # this avoids attributing the role itself to the section's name.
    if target == 'vi':
        join = ' tại ' if match['relation'].strip().casefold().startswith('in ') else ', '
    else:
        join = ' — '
    value = wording + join + unit
    return value if facts_preserved(field.text, value) else None


def named_employer_title(field, target):
    match = named_employer_parts(field.text, field.employer)
    if not match:
        return None
    if target == 'en':
        return field.text
    role = occupation_title(field._replace(text=match['role'], language='en', employer=''), target)
    if role is None:
        return None
    value = role + ' – ' + match['label']
    return value if facts_preserved(field.text, value) else None


def recruitment_wanted_title(field, target):
    match = RECRUITMENT_WANTED.fullmatch(field.text.strip())
    if field.kind != "title" or not match or not field.context or match["place"] != field.context:
        return None
    candidates = occupation_terms().get(occupation_key(match["role"]), {}).get("en", ())
    if len(candidates) != 1:
        return None
    if target == "en":
        return field.text
    role = occupation_title(field._replace(text=match["role"], language="en", context=""), target)
    if role is None:
        return None
    if target == "vi":
        role = role[:1].lower() + role[1:]
    ending = match["end"]
    if target in ("ja", "zh-Hans", "zh-Hant"):
        ending = {".": "。", "!": "！"}.get(ending, ending)
    value = REVIEWED_TERMS["recruitment_wanted_in"][target].format(role=role, place=match["place"]) + ending
    return value if facts_preserved(field.text, value) else None


def property_management_title(field, target):
    if field.kind != "title" or field.domain != "property_management" or target not in LANGUAGES:
        return None
    match = PROPERTY_OBJECT_ROLE.fullmatch(field.text.strip())
    if not match or (match["place"] or "") != field.context:
        return None
    role = occupation_title(field._replace(text="Property manager", language="en", context="", domain=""), target)
    if role is None:
        return None
    value = role + (" – " + match["place"] if match["place"] else "")
    return value if facts_preserved(field.text, value) else None


def reviewed_occupation(field, target):
    value = (czech_occupation_title(field, target) or occupation_title(field, target) or hiring_title(field, target)
             or french_heavy_vehicle_title(field, target) or subject_teacher_title(field, target)
             or taiwan_accounting_title(field, target) or scientific_title(field, target)
             or lean_engineer_title(field, target) or tutoring_title(field, target)
             or structured_assignment_title(field, target) or relief_title(field, target) or taiwan_structured_title(field, target)
             or assignment_heading(field.text, target))
    if value is None and (qualified := swedish_title_qualifier(field, target)):
        value = qualified.reviewed(target)
    return value


def fixed_translation(field, target):
    if field.kind == 'title':
        value = (embassy_internship_title(field.text, target, field.source)
                 or eeas_traineeship_title(field, target) or institutional_section_title(field, target)
                 or eeas_local_agent_title(field, target)
                 or policy_portfolio_title(field, target)
                 or named_employer_title(field, target) or recruitment_wanted_title(field, target)
                 or property_management_title(field, target) or swedish_driver_title(field, target)
                 or conservatoire_title(field, target, REVIEWED_TERMS['gender_m_f'])
                 or reviewed_occupation(field, target)
                 or school_title(field, target))
        if value is None and (plan := qualified_title(field.text, field.source)):
            role_field = field._replace(text=plan.role)
            role = reviewed_occupation(role_field, target)
            if role is not None:
                value = plan.render(field.text, role, target)
        return value if value is not None else qualified_role_title(field, target)
    if field.kind == 'salary_text':
        return published_pay(field.text, target, field.source)
    if field.kind == 'description':
        if field.text[:5].casefold() == 'stage':
            summary = eeas_grant_summary(field, target)
            if summary is not None:
                return summary
        if field.source == 'platsbanken':
            site = SITE_HIRING.fullmatch(field.text)
            ad = site or INDUSTRY_HIRING.fullmatch(field.text)
            if ad:
                role = occupation_title(field._replace(kind='title', text=ad['role'], language='sv'), target)
                if role is not None:
                    key = 'named_workplace_hiring' if site else 'industrial_workplace_hiring'
                    if target == 'vi' and role.split()[0].istitle():
                        role = role[:1].lower() + role[1:]
                    return REVIEWED_TERMS[key][target].format(**{**ad.groupdict(), 'role': role})
            value = (experience_activities(field.text, target, REVIEWED_TERMS)
                     or workplace_sentence(field.text, target, REVIEWED_TERMS))
            if value is not None:
                return value
        value = care_description(field, target) or published_description(field.text, target, field.source, field.employer)
        # Employers often repeat the vacancy headline on its own line in the description.
        if value is None and 'uppdrag' in field.text.casefold():
            heading = swedish_title_qualifier(field, target)
            return heading.reviewed(target) if heading else (structured_assignment_title(field, target) or assignment_heading(field.text, target))
        return value
    return None


def fact_matches(text):
    # SKLADNÍK/CE is an occupational gender spelling. A separate CE, including
    # the second licence in C/CE, is still protected. URLs remain whole matches.
    matches = FACT.finditer(text)
    if 'CE' in text and '/' in text:
        endings = {match.end() - 2 for match in CZECH_ROLE_ENDING.finditer(text)}
        return (match for match in matches if match.start() not in endings)
    return matches


def fact_counts(text, *, normalize_typography=False):
    values = (match[0] for match in fact_matches(text))
    if normalize_typography:
        # Compare semantic facts across languages. For provider HTML markers,
        # the default still requires the verbatim original token.
        values = (value.upper() if CASE_INSENSITIVE_CODE.fullmatch(value) else value for value in values)
        values = (re.sub(r"(?<=\d)[ \u00a0\u202f]+(?=[%‰]$)", "", value)
                  if value[0].isdigit() else value for value in values)
    return Counter(values)


def _literal_facts_preserved(source, value):
    return (fact_counts(source, normalize_typography=True) == fact_counts(value, normalize_typography=True)
            and re.findall(r'\d+', source) == re.findall(r'\d+', value))


NAMED_MONTHS = {name.casefold(): number for language in ('sv', 'en')
                for number, name in get_month_names('wide', locale=language).items()}
NAMED_DATE = re.compile(r'(?<![\w/-])(?P<day>\d{1,2})\s+(?P<month>' + '|'.join(NAMED_MONTHS) +
                        r')\s+(?P<year>\d{4})(?![\w/-])', re.I)
VI_DATE = re.compile(r'(?<![\w/-])(?P<day>\d{1,2})\s+tháng\s+(?P<month>\d{1,2})\s+năm\s+(?P<year>\d{4})(?![\w/-])', re.I)


def facts_preserved(source, value):
    if _literal_facts_preserved(source, value):
        return True
    # A written month can legitimately add a digit in Vietnamese. Compare
    # calendar dates in order and retain the exact fact checks on each side.
    if 'tháng' not in value.casefold() or not (targets := list(VI_DATE.finditer(value))):
        return False
    originals = list(NAMED_DATE.finditer(source))
    if len(originals) != len(targets):
        return False
    left = right = 0
    for a, b in zip(originals, targets):
        try:
            original = date(int(a['year']), NAMED_MONTHS[a['month'].casefold()], int(a['day']))
            rendered = date(int(b['year']), int(b['month']), int(b['day']))
        except ValueError:
            return False
        if original != rendered or not _literal_facts_preserved(source[left:a.start()], value[right:b.start()]):
            return False
        left, right = a.end(), b.end()
    return _literal_facts_preserved(source[left:], value[right:])


def same_wording(source, value):
    # Punctuation and spacing changes alone do not translate an occupation or sentence.
    return re.sub(r'[\W_]+', '', source.casefold()) == re.sub(r'[\W_]+', '', value.casefold())


# Neural decoders occasionally repeat the same word dozens of times (including in
# languages without spaces). Reject new repetition and leave the original available.
# Transliterated place names degrade sooner: "托托托托托" (one character five times)
# and "托科托科托科" (a pair three times) both came from one Finnish daycare name.
REPETITION = re.compile(r"([^\W\d_])\1{3,}|([^\W\d_]{2,12})(?:[ \t]*\2){2,}", re.I)
TECHNICAL_CODE = re.compile(r"(?<![A-Za-z0-9_])(?:[A-Z]{2,8}(?:&[A-Z]{1,6})+|QA/QC|HSE|QHSE|HSSE|IFO|5S)(?![A-Za-z0-9_])")


@lru_cache(maxsize=1)
def sponsorship_patterns():
    expressions = json.loads((CATALOGS / "visaSponsorship.json").read_text(encoding="utf-8"))
    return {language: re.compile(pattern, re.I) for language, pattern in expressions.items()}


@lru_cache(maxsize=1)
def sponsorship_offer_patterns():
    expressions = json.loads((CATALOGS / "visaSponsorshipOffers.json").read_text(encoding="utf-8"))
    return {language: re.compile(pattern, re.I) for language, pattern in expressions.items()}


def offers_sponsorship(text, language=None):
    patterns = sponsorship_offer_patterns()
    candidates = (patterns[language],) if language else patterns.values()
    # Only explicit standalone affirmative clauses count. Questions and
    # conditional offers must not be treated as unconditional sponsorship.
    return any(pattern.fullmatch(clause.strip()) for clause in re.split(r"[\n.!。！;；]+", text)
               for pattern in candidates)


# A model may append a company legal form or a language label that the
# publisher never wrote, e.g. "CYS Facility Director NF-04 GmbH" or
# "Test Automation Engineer (Java) (englisch)". Both assert new facts about
# the employer or the working language. Count them; never accept additions.
INVENTED_LEGAL_FORM = re.compile(
    r"(?<![\w&])(?:GmbH|Ltd|LLC|Inc|PLC|SARL|Pty)(?![\w&])\.?|株式会社|有限公司|有限會社", re.I)
INVENTED_LANGUAGE_NOTE = re.compile(
    r"[(（]\s*(?:englisch|english|anglais|ingl[eé]s|angli[cč]tina|anglicky|bahasa inggeris|inggeris|"
    r"tiếng anh|英語|英语|英文|niederländisch|dutch|néerlandais|neerland[eé]s|nizozemština|"
    r"schwedisch|swedish|suédois|sueco|švédština|tiếng thụy điển|スウェーデン語|瑞典语|瑞典語|"
    r"deutsch|german|allemand|alem[aá]n|němčina|tiếng đức|ドイツ語|德语|德語|"
    r"französisch|french|français|franc[eé]s|francouzština|tiếng pháp|フランス語|法语|法語)\s*[)）]", re.I)


def adds_unstated_claims(source, value):
    return any(len(pattern.findall(value)) > len(pattern.findall(source))
               for pattern in (INVENTED_LEGAL_FORM, INVENTED_LANGUAGE_NOTE))


# Swedish "X sökes (till Y)" is a passive hiring headline: X is wanted for Y.
# Models have rendered it as "X wanted to go to Y" or "X was looking for Y",
# which inverts who is hiring. Require the target's own hiring wording;
# otherwise keep the original rather than show the opposite meaning.
SWEDISH_WANTED = re.compile(r"(?<!\w)sökes(?!\w)"
                            # The English headline forms behave the same way:
                            # "Experienced Painters Wanted" became "họa sĩ ... muốn".
                            r"|\bwanted\s*(?:[-–—!:.]|$)|^\s*(?:we are|we're|now) hiring\b"
                            # "Surgeon wanted in Abu Dhabi" became "bị truy nã" (sought by police).
                            r"|\bwanted\s+(?:in|at|for)\s", re.I)
HIRING_WORDING = {
    "en": r"\b(?:wanted|hiring|looking for|seeking|sought|vacanc|needs?\b|required)",
    "cs": r"(?:hledá|hledám|hledan|nábor|přijm|volné místo)",
    "de": r"(?:gesucht|\bsuch(?:t|en)\b|stellenangebot|braucht|benötigt)",
    "es": r"(?:\bbusca|buscad[oa]s?\b|necesita|se requiere|vacante)",
    "fr": r"(?:recherch|recrut|\bcherch|besoin)",
    "ms": r"(?:dicari|mencari|diperlukan|pengambilan|kekosongan)",
    # "đang tìm kiếm Malta" (is searching for Malta) is the inverted reading.
    "vi": r"(?:tuyển|cần người|tìm người)",
    "ja": r"(?:募集|求む|求人|採用|探しています)",
    "zh-Hans": r"(?:招聘|诚聘|招募|招人|寻找|急聘)",
    "zh-Hant": r"(?:招聘|誠聘|招募|徵|尋找|急聘)",
}


# "Software Engineer to Geneva, Switzerland" names where the job is. In
# Vietnamese "đến Geneva" reads as travelling there (see #193). When the
# English title ends with "to <place>, <country>" or "to <country>", the
# Vietnamese must not render that destination with "đến".
TITLE_DESTINATION = re.compile(r"\bto\s+(?P<place>[^,()\n]{2,60}(?:,\s*[^,()\n]{2,60})?)\s*$")
MOTION = re.compile(r"\b(?:travel|travelling|traveling|relocat\w*|move|moving|trip|deploy\w*|transfer)\b", re.I)


def keeps_job_location(source, value, target):
    if target != 'vi' or 'đến' not in value:
        return True
    match = TITLE_DESTINATION.search(source.strip())
    if not match or MOTION.search(source):
        return True
    country = match['place'].split(',')[-1].strip()
    if not find_country(country):
        return True
    return not re.search(r"đến\s+\S", value)


def keeps_hiring_meaning(source, value, target):
    if target not in HIRING_WORDING or not SWEDISH_WANTED.search(source):
        return True
    return re.search(HIRING_WORDING[target], value, re.I) is not None


# An English job title that names a person must stay a person. Malay model output
# often turns the role into its activity: "Communications Intern" became
# "Latihan Komunikasi" (communications training) and "Supervisory Educational
# Technician" became "Penyeliaan Teknologi Pendidikan" (supervision of technology).
# Malay agent nouns end before the -an suffix of the activity noun, so whole-word
# matching keeps "penyelia" (supervisor) apart from "penyeliaan" (supervision).
ENGLISH_PERSON_ROLE = re.compile(
    r"\b(?:intern|trainee|apprentice|technician|advis[eo]r|consultant|counsell?or|attendant|operator|assistant|"
    r"officer|worker|grinder|clerk|specialist|designer|coordinator|manager|supervisor|cleaner|cook|chef|driver|"
    r"nurse|teacher|engineer|analyst|administrator|aide?|helper|mechanic|electrician|fitter|welder|inspector|"
    r"planner|developer|architect|accountant|auditor|secretary|receptionist|cashier|representative|director|"
    r"instructor|tutor|librarian|technologist|therapist|psychologist|scientist|researcher|lawyer|guard|"
    r"caretaker|porter|handler|installer|associate|labou?rer|strategist|programmer|editor|writer)s?\b", re.I)
PERSON_WORDS = {
    "ms": re.compile(
        r"\b(?:pegawai|pembantu|penolong|juru\w+|pekerja|pelatih|perantis|penasihat|perunding|pengendali|operator|"
        r"tukang|guru|pengajar|pendidik|pensyarah|pengurus|penyelia|pereka|pakar|ahli|kerani|setiausaha|pemandu|"
        r"cef|chef|penganalisis|pentadbir|mekanik|pemeriksa|perancang|pembangun|arkitek|akauntan|penyambut|ejen|"
        r"wakil|pengarah|ketua|tutor|pustakawan|saintis|penyelidik|peguam|pengawal|penjaga|kakitangan|staf|"
        r"pengasuh|pemasang|pemotong|pengisar|penyelaras|pembersih|petugas|atendan|eksekutif|pelukis|"
        r"pengaturcara|penyunting|penulis|buruh|pemangku|timbalan|penolong|pelayan|tenaga kerja|"
        r"pengamal|doktor|penyiasat|penterjemah|jurulatih|instruktur|koordinator|teknisi|teknisyen|inspektor|cikgu|konsultan|sekretari|supervisor|editor|arkitek|detektif|polis|bomba|askar|leftenan|kapten)\b", re.I),
}


def keeps_person_role(english, value, target):
    if not english or target not in PERSON_WORDS or not ENGLISH_PERSON_ROLE.search(english):
        return True
    return PERSON_WORDS[target].search(value) is not None


def plausible_output(source, value, target):
    if not facts_preserved(source, value) or not specialist_meaning_preserved(source, value, target):
        return False
    if Counter(TECHNICAL_CODE.findall(source)) != Counter(TECHNICAL_CODE.findall(value)):
        return False
    if (adds_unstated_claims(source, value) or not keeps_hiring_meaning(source, value, target)
            or not keeps_job_location(source, value, target)):
        return False
    # Never add or remove a recognized explicit sponsorship statement in either
    # leg of a pivot. Unrecognized source-language promises are ambiguous:
    # keep the original instead of asserting a new benefit or restriction.
    patterns = sponsorship_patterns()
    source_denial = any(p.search(source) for p in patterns.values())
    target_denial = bool(patterns[target].search(value))
    if source_denial != target_denial or offers_sponsorship(source) != offers_sponsorship(value, target):
        return False
    return all(
        match[0].casefold() in source.casefold() for match in REPETITION.finditer(value))
