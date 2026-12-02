"""Published facts and exact occupational terms kept separate from free-text translation."""
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from babel import Locale

from utils.employment_terms import TITLE_TAGS, qualified_title
from utils.published_fields import EMPLOYER_PASSAGES, published_description, published_pay
from utils.site_language import CATALOGS, ui_text
from utils.specialist_terms import specialist_meaning_preserved

FACT = re.compile(
    r"https?://[^\s<>]+|[\w.%+\-]+@[\w.\-]+\.\w+"
    r"|(?<![A-Za-z0-9])(?:(?i:zamk|modk)|[A-Z]+[-/]?\d+[A-Z0-9/-]*|ADR|CE|HVAC|CNC|ABAP|CTAP|ICTAP|RPL|ICMR|ITSM|GRC|SVPO|HRF|MES"
    r"|SQL|dbt|ETL|ELT|AWS|CI/CD|DevOps|Kubernetes|Dagster"
    r"|USD|EUR|GBP|CZK|MYR|JPY|CNY|VND|TWD|SEK|HKD|CAD|AUD|NZD|CHF|PLN|NOK|DKK|Kč)(?![A-Za-z0-9])"
    r"|\d+(?:(?:[,.\-–/:]|[ \u00a0\u202f](?=\d{3}(?!\d)))\d+)*(?:\s?[%‰])?|[$€£¥₹₩₫]"
)
NOTICE = re.compile(r"(?:vacancy (?:notice|announcement)|job (?:opening|vacancy))\s*[:：]\s*(\S.*)", re.I)
DRIVING_LICENCE = re.compile(r"chauffeur\s+(?:permis\s+)?(?P<category>CE|C)(?P<adr>\s+ADR)?", re.I)
# Used only to disambiguate exact glossary entries. Employers can write the rest of a
# listing in any language, including within the same publisher's feed.
TITLE_VOCABULARIES = {"leforem": "fr", "choisirpublic": "fr", "frdiplomatie": "fr", "platsbanken": "sv", "werkennl": "nl"}


PUBLISHER_TITLE_LANGUAGES = {'uradprace': 'cs', 'werkencw': 'nl', 'frdiplomatie': 'fr'}


class ListingField(NamedTuple):
    kind: str
    text: str
    language: str
    source: str = ''
    employer: str = ''
    context: str = ''


def title_parts(field, target):
    tag = TITLE_TAGS.search(field.text)
    role, suffix = (field.text[:tag.start()], tag[0]) if tag else (field.text, '')
    # This Dutch publisher appends the workplace to the occupation in its headlines.
    island = re.search(r'\s+cura[cç]ao$', role, re.I) if field.language == 'nl' else None
    if island:
        place = Locale.parse(target, sep='-').territories['CW']
        return role[:island.start()], f' · {place}{suffix}'
    return role, suffix


def listing_field(row, kind):
    source = row.get('source') or ''
    hint = PUBLISHER_TITLE_LANGUAGES.get(source, '') if kind == 'title' else ''
    correction = None
    if kind == 'title':
        titles = reviewed_titles().get(source, {})
        correction = titles.get(row[kind])
        if correction is None and titles and (plan := qualified_title(row[kind], source)):
            correction = titles.get(plan.role)
    company = row.get('company') or ''
    employer_specific = ((correction and 'employer' in correction) or
                         (kind == 'description' and company in EMPLOYER_PASSAGES.get(source, {})))
    employer = company if employer_specific else ''
    return ListingField(kind, row[kind], hint, source, employer)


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
                candidates = index.setdefault(' '.join(spelling.split()).casefold(), {})
                if language in candidates and candidates[language] is not terms:
                    raise ValueError(f'Ambiguous glossary entry for {language}: {spelling}')
                candidates[language] = terms
    return index


@lru_cache(maxsize=1)
def reviewed_titles():
    path = Path(__file__).resolve().parents[1] / 'data' / 'reviewed_titles.json'
    return json.loads(path.read_text(encoding='utf-8'))


def occupation_title(field, target):
    # A changed employer title is a different text and must never reuse this correction.
    correction = reviewed_titles().get(field.source, {}).get(field.text)
    if correction and ('employer' not in correction or correction['employer'] == field.employer):
        if target == correction['language']:
            return field.text
        if target in correction['translations']:
            return correction['translations'][target]
    body, suffix = title_parts(field, target)
    notice = NOTICE.fullmatch(body)
    role = ' '.join((notice[1] if notice else body).split())
    if licence := DRIVING_LICENCE.fullmatch(role):
        if not notice and target == 'fr':
            return field.text
        template = ('Driver with a category {category} licence and ADR qualification' if licence['adr']
                    else 'Driver with a category {category} licence')
        value = ui_text(target, template, category=licence['category'])
    else:
        candidates = occupation_terms().get(role.casefold())
        if not candidates:
            return None
        source = 'en' if notice else field.language
        if not source:
            vocabulary = TITLE_VOCABULARIES.get(field.source)
            if vocabulary in candidates:
                source = vocabulary
            elif ' ' not in role and re.search('[A-Za-zÀ-ž]', role):
                # E.g. the English "Conductor" differs from the Spanish driving occupation.
                source = 'en'
        if source:
            terms = candidates.get(source)
        else:
            first = next(iter(candidates.values()))
            terms = first if all(entry is first for entry in candidates.values()) else None
        if terms is None:
            return None
        if (notice and target == 'en') or (not notice and candidates.get(target) is terms):
            return field.text
        value = terms[target]
    if notice:
        value = ui_text(target, 'Vacancy notice: {role}', role=value)
        if target == 'en' and value.casefold() == body.casefold():
            return field.text
    return value + suffix


def fixed_translation(field, target):
    if field.kind == 'title':
        value = occupation_title(field, target)
        if value is None and (plan := qualified_title(field.text, field.source)):
            role = occupation_title(field._replace(text=plan.role), target)
            if role is not None:
                value = plan.render(field.text, role, target)
        return value
    if field.kind == 'salary_text':
        return published_pay(field.text, target, field.source)
    if field.kind == 'description':
        return published_description(field.text, target, field.source, field.employer)
    return None


def facts_preserved(source, value):
    return (Counter(FACT.findall(source)) == Counter(FACT.findall(value))
            and re.findall(r'\d+', source) == re.findall(r'\d+', value))


def same_wording(source, value):
    # Punctuation and spacing changes alone do not translate an occupation or sentence.
    return re.sub(r'[\W_]+', '', source.casefold()) == re.sub(r'[\W_]+', '', value.casefold())


# Neural decoders occasionally repeat the same word dozens of times (including in
# languages without spaces). Reject new repetition and leave the original available.
REPETITION = re.compile(r"([^\W\d_]{2,12})(?:[ \t]*\1){3,}", re.I)


@lru_cache(maxsize=1)
def sponsorship_patterns():
    expressions = json.loads((CATALOGS / "visaSponsorship.json").read_text(encoding="utf-8"))
    return {language: re.compile(pattern, re.I) for language, pattern in expressions.items()}


def plausible_output(source, value, target):
    if not facts_preserved(source, value) or not specialist_meaning_preserved(source, value, target):
        return False
    # An explicit refusal of visa sponsorship must survive both legs of a pivot.
    patterns = sponsorship_patterns()
    if any(p.search(source) for p in patterns.values()) and not patterns[target].search(value):
        return False
    return all(
        match[0].casefold() in source.casefold() for match in REPETITION.finditer(value))
