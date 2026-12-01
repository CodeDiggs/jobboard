"""Published facts and board-authored phrases that can be rendered exactly."""
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from babel import Locale

from utils.site_language import ui_text

FACT = re.compile(
    r"https?://[^\s<>]+|[\w.%+\-]+@[\w.\-]+\.\w+"
    r"|(?<![A-Za-z0-9])(?:(?i:zamk|modk)|[A-Z]+[-/]?\d+[A-Z0-9/-]*|USD|EUR|GBP|CZK|MYR|JPY|CNY|VND|Kč)(?![A-Za-z0-9])"
    r"|\d+(?:(?:[,.\-–/:]|[ \u00a0\u202f](?=\d{3}(?!\d)))\d+)*(?:\s?[%‰])?|[$€£¥₹₩₫]"
)
PAY = re.compile(r"(?P<amount>[A-Z]{3} [\d,.]+(?: – [\d,.]+)?) (?P<period>monthly|hourly|yearly|weekly|daily)")
REFERENCE = re.compile(r"Search the Czech Labour Office for vacancy (\d+)\.")
NOTICE = re.compile(r"(?:vacancy (?:notice|announcement)|job (?:opening|vacancy))\s*[:：]\s*(\S.*)", re.I)

# Copy short publisher tags verbatim. The other contents of parentheses are prose.
TITLE_TAGS = re.compile(r'(?:\s*\(\s*(?:zamk|modk|dpp|dpč|hpp|ičo|osvč|[mfwžhdx](?:\s*/\s*[mfwžhdx]){1,2})\s*\))+$', re.I)
PUBLISHER_TITLE_LANGUAGES = {'uradprace': 'cs', 'werkencw': 'nl'}


class ListingField(NamedTuple):
    kind: str
    text: str
    language: str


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
    # Hints describe the original publisher's title field. Pay and other fields can use another language.
    hint = PUBLISHER_TITLE_LANGUAGES.get(row.get('source'), '') if kind == 'title' else ''
    return ListingField(kind, row[kind], hint)


@lru_cache(maxsize=1)
def occupation_terms():
    entries = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'occupation_terms.json').read_text(encoding='utf-8'))
    index = {}
    for english, translations in entries.items():
        terms = {'en': english, **{lang: word for lang, word in translations.items() if lang != 'aliases'}}
        spellings = {language: [term] for language, term in terms.items()}
        for language, aliases in translations.get('aliases', {}).items():
            spellings.setdefault(language, []).extend(aliases)
        for language, forms in spellings.items():
            for spelling in forms:
                key = spelling.casefold()
                index.setdefault(key, (terms, set()))[1].add(language)
    return index


def fixed_translation(field, target):
    if field.kind == 'title':
        body, suffix = title_parts(field, target)
        notice = NOTICE.fullmatch(body)
        role = notice[1] if notice else body
        normalized = ' '.join(role.split()).casefold()
        entry = occupation_terms().get(normalized)
        if entry:
            terms, languages = entry
            source = 'en' if notice else field.language
            if not source and ' ' not in normalized and re.search('[A-Za-zÀ-ž]', normalized):
                # A single word can name unrelated occupations in different languages, e.g. Conductor.
                source = 'en'
            if source and source not in languages:
                return None
            if notice:
                return field.text if target == 'en' else ui_text(target, 'Vacancy notice: {role}', role=terms[target]) + suffix
            return field.text if target in languages else terms[target] + suffix
    if field.kind == 'salary_text' and (match := PAY.fullmatch(field.text)):
        return ui_text(target, '{amount} ' + match['period'], amount=match['amount'])
    if field.kind == 'description' and (match := REFERENCE.fullmatch(field.text)):
        return ui_text(target, 'Search the Czech Labour Office for vacancy {number}.', number=match[1])
    return None


def facts_preserved(source, value):
    return (Counter(FACT.findall(source)) == Counter(FACT.findall(value))
            and Counter(re.findall(r'\d+', source)) == Counter(re.findall(r'\d+', value)))
