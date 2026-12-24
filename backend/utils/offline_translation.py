"""Translate public display fields in a short-lived process with one model in memory."""
import json
import os
import re
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from utils.site_language import ui_text
from utils.translation_constraints import OTHER_EDUCATION, SCHOOL_PUPIL
from utils.translation_decoding import translate_line
from utils.translation_models import load_model, manifest
from utils.translation_text import ListingField, NOTICE, facts_preserved, keeps_person_role, occupation_title, plausible_output, same_wording, title_parts
from utils.specialist_terms import specialist_meaning_preserved

MODEL_LANG = {'zh-Hans': 'zh', 'zh-Hant': 'zh_hant'}
GENDER_NEUTRAL_TITLES = {'en', 'ja', 'ms', 'vi', 'zh', 'zh_hant'}
REPEATED_ROLE = re.compile(
    r'(?<!\w)(?P<role>[^\W\d_]{2,}(?:[ \t]+[^\W\d_]{2,}){0,3})[ \t]*/[ \t]*(?P=role)(?!\w)',
    re.IGNORECASE,
)
MAX_FIELD = 12000
# "Policy Officer - Fusion Energy": a reviewed role followed by a qualifier.
# A code such as "(SEMH SRB)", "(T5)" or "- SEND": capitals and digits only, no word longer than four letters.
CODE_LABEL = re.compile(r'(?P<open>\(\s*)?[A-Z0-9]{1,4}(?:[/&.\s-]+[A-Z0-9]{1,4}){0,3}(?(open)\s*\))')
# "(SEND Team)": a capitals word inside an ordinary qualifier is an abbreviation;
# alone, the model reads it as the English verb ("Team SENDEN").
QUALIFIER_CODE = re.compile(r'(?<![\w-])[A-Z]{2,5}(?![\w-])')
# Abbreviations that are also English words ("SEND Class" -> "ENVIAR Clase")
# and platform names the decoder garbles (".NET" -> "MỐI LỖI") stay as written in any title.
WORD_CODE = re.compile(r'(?<![\w.-])(?:SEND|SENCO|SEN)(?![\w-])|(?<![\w.])\.NET(?!\w)|(?<!\w)[CF]#')
REVIEWED_HEAD = re.compile(r'(?P<head>[^\-–—()\[\]]{2,80}?)(?:\s+[-–—]\s+(?P<rest>\S.*)|\s*(?P<paren>\(.+\)))')
# The web process starts this child only with this much memory free (listing_translation.memory_available).
CHILD_ADDRESS_LIMIT = 256 * 1024**2
HAN_ONLY = re.compile(r'(?=[^\u3040-\u30ff\uac00-\ud7af]*[\u4e00-\u9fff])[\u4e00-\u9fff0-9A-Za-z\s()（）/／・、,.:：\-–]+')
# Keep qualification and technology abbreviations intact in all-caps publisher headlines.
ACRONYMS = {'ABAP', 'ACCA', 'CCNA', 'CCNP', 'CIMA', 'CNC', 'CPA', 'CSCS', 'GCSE', 'HACCP', 'HVAC', 'IEC', 'ISO', 'ISTQB', 'ITIL', 'NEBOSH', 'TEFL', 'TESOL'}


@lru_cache(maxsize=2)
def chinese_converter(direction):
    from opencc import OpenCC
    return OpenCC(direction)


@lru_cache(maxsize=64)
def nearby_language(text):
    return source_language(text, '')


def source_language(text, hint, context=''):
    from fast_langdetect import detect
    guesses = detect(' '.join(text[:1500].split()), model='lite', k=3 if context else 2)
    if not guesses:
        return hint or None
    best = guesses[0]
    second = guesses[1]['score'] if len(guesses) > 1 else 0
    if hint and (best['score'] < 0.80 or best['score'] < 3 * second):
        return hint
    if best['score'] < 0.50 or best['score'] < 1.8 * second:
        # Short headings are ambiguous. Use nearby prose only if the local
        # detector already considers its language a plausible reading of the heading.
        if context:
            nearby = nearby_language(context)
            base = 'zh' if nearby == 'zh_hant' else nearby
            if any(g['lang'] == base and g['score'] >= max(0.10, best['score'] / 3) for g in guesses):
                return nearby
        return None
    if best['lang'] == 'zh' and chinese_converter('t2s').convert(text) != text:
        return 'zh_hant'
    return best['lang']


def title_case(text, headline=None):
    # Newspaper-style capitals can turn the occupation into another word during a pivot.
    # headline is the whole title when only part of it (a qualifier) is translated.
    headline = text if headline is None else headline
    if not headline.isupper() or len(headline.split()) < 2:
        return text
    lowered = re.sub(r'(?u)\b[^\W\d_]{4,}\b', lambda m: m[0] if m[0] in ACRONYMS else m[0].lower(), text)
    return lowered[:1].upper() + lowered[1:]


def leg(pair, fields, store, literal_maps=None):
    if not fields:
        return
    try:
        engine = load_model(pair, store)
    except (OSError, EOFError, ValueError) as error:
        print(f'Listing translation model {pair} unavailable ({type(error).__name__})', file=sys.stderr)
        return
    destination = pair.split("-", 1)[1]
    target = {"zh": "zh-Hans", "zh_hant": "zh-Hant"}.get(destination, destination)
    for index, source in fields.items():
        try:
            paragraphs = []
            for line in source.split('\n'):
                clauses = re.split(r'[.!?。！？]', line)
                if any(len(clause) > 600 or sum('\u3400' <= char <= '\u9fff' for char in clause) > 160 for clause in clauses):
                    break  # Very long sentence units may be silently truncated by the model.
                value = translate_line(engine, line, target, (literal_maps or {}).get(index, ())) if line.strip() else line
                if value is None:
                    break
                paragraphs.append(value)
            else:
                value = '\n'.join(paragraphs).strip()
                if (value and not same_wording(source, value)
                        and plausible_output(source, value, target)):
                    yield index, value
        except (ValueError, RuntimeError):
            continue


def pivot_batches(items):
    # Finish both legs of a batch before the process budget can cut off a long
    # description. The second model loads after the first model has been released.
    batch, length = {}, 0
    for index, text in items.items():
        if batch and length + len(text) > 3000:
            yield batch
            batch, length = {}, 0
        batch[index] = text
        length += len(text)
    if batch:
        yield batch


def translate(fields, target, store, emit, *, pivots=None, emit_pivot=None):
    destination = MODEL_LANG.get(target, target)
    pivots = {} if pivots is None else pivots
    groups = defaultdict(dict)
    literal_maps = {i: field.literal_slots for i, field in enumerate(fields) if field.literal_slots}
    cached_english = {}
    notices = set()
    heads = {}
    codes = {}
    suffixes = {}
    for index, field in enumerate(fields):
        if not field.text.strip() or len(field.text) > MAX_FIELD:
            continue
        body, suffix = title_parts(field, target) if field.kind == 'title' else (field.text, '')
        notice = NOTICE.fullmatch(body) if field.kind == 'title' else None
        # Reviewed wording for the role must not depend on whether the publisher
        # added a qualifier: "Policy Officer" was reviewed, while "Policy Officer -
        # Fusion Energy" became "Politický referent" (political officer). Keep the
        # reviewed role and send only the qualifier to the model.
        head = REVIEWED_HEAD.fullmatch(body.strip()) if field.kind == 'title' and not notice and not pivots.get(index) else None
        reviewed = head and occupation_title(field._replace(text=head['head'].strip()), target)
        qualifier = None
        if reviewed and reviewed.casefold() != head['head'].strip().casefold():
            qualifier = head['rest'] or head['paren']
            # Some publishers repeat the role: "Policy Officer - Policy Officer - Pharmaceuticals".
            repeated = re.match(re.escape(head['head'].strip()) + r'\s+[-–—]\s+(?=\S)', qualifier, re.I)
            if repeated:
                qualifier = qualifier[repeated.end():]
            # A code such as "(SEMH SRB)" or "- SEND" is a label, not words to translate.
            if CODE_LABEL.fullmatch(qualifier):
                value = reviewed + (' – ' if head['rest'] else ' ') + qualifier + suffix
                if plausible_output(field.text, value, target):
                    emit(index, value)
                continue
            heads[index] = reviewed + (' – ' if head['rest'] else ' ')
        try:
            language = 'en' if notice else source_language(field.detection_text or body, field.language, field.context)
        except (ValueError, RuntimeError):
            continue
        # Short headings written only in Han characters often read as Japanese,
        # or as undecided, to the detector. For a Chinese reader, script conversion keeps every
        # character's meaning, while the Japanese model invents a transliteration.
        if language in (None, 'ja') and destination in ('zh', 'zh_hant') and HAN_ONLY.fullmatch(field.text):
            language = 'zh_hant' if chinese_converter('t2s').convert(field.text) != field.text else 'zh'
        if not language:
            continue
        if language == destination:
            if specialist_meaning_preserved(field.text, field.text, target):
                emit(index, field.text)
            continue
        if language in ('zh', 'zh_hant') and destination in ('zh', 'zh_hant'):
            value = chinese_converter('t2s' if destination == 'zh' else 's2t').convert(field.text)
            if facts_preserved(field.text, value):
                emit(index, value)
            continue
        if notice:
            notices.add(index)
        suffixes[index] = suffix
        if pivots.get(index):
            cached_english[index] = pivots[index]
            continue
        text = notice[1] if notice else (qualifier or body)
        if field.kind == 'title' and not text.isupper():
            pattern = QUALIFIER_CODE if qualifier else WORD_CODE
            found = list(dict.fromkeys(pattern.findall(text)))
            if found:
                codes[index] = {f'XQZ{90 + n}': code for n, code in enumerate(found)}
                text = pattern.sub(lambda m: f'XQZ{90 + found.index(m[0])}', text)
        groups[language][index] = title_case(text, body) if field.kind == 'title' else text

    alternatives = {i for i in suffixes if destination in GENDER_NEUTRAL_TITLES
                    and fields[i].kind == 'title' and '/' in fields[i].text}

    pivot_text = {}

    def finish(index, value):
        if index in alternatives:
            value = REPEATED_ROLE.sub(r'\g<role>', value)
        if index in notices:
            value = ui_text(target, 'Vacancy notice: {role}', role=value)
        for marker, code in codes.get(index, {}).items():
            if value.count(marker) != 1:
                return
            value = value.replace(marker, code)
        value = heads.get(index, '') + value + suffixes[index]
        if fields[index].kind == 'title' and not keeps_person_role(pivot_text.get(index), value, target):
            return
        if value.casefold() != fields[index].text.strip().casefold() and plausible_output(fields[index].text, value, target):
            emit(index, value)

    def from_english(intermediate):
        for index in alternatives.intersection(intermediate):
            intermediate[index] = REPEATED_ROLE.sub(r'\g<role>', intermediate[index])
        # English "student" covers both school pupils and university students.
        # The Swedish original and the school context distinguish them before
        # the Vietnamese decoder chooses its own grammar and word order.
        if target == 'vi':
            for index, value in intermediate.items():
                original = fields[index].detection_text or fields[index].text
                if fields[index].domain == 'school' and SCHOOL_PUPIL.search(original) and not OTHER_EDUCATION.search(original):
                    value = re.sub(r'(?i)\b(?:school )?(?:student|pupil)(s?)\b', r'pupil\1', value)
                    if re.search(r'\bnärvaro\b', original, re.I):
                        value = re.sub(r'\battendance\b(?! (?:at|in)\b)', 'attendance at school', value, flags=re.I)
                    intermediate[index] = value
        pivot_text.update(intermediate)
        for index, value in leg('en-' + destination, intermediate, store, literal_maps):
            finish(index, value)

    def to_english(source, batch):
        for index, value in leg(source + '-en', batch, store, literal_maps):
            # A qualifier-only pivot, or one with code markers, is not the English of the whole title.
            if emit_pivot and index in pivots and index not in heads and index not in codes:
                emit_pivot(index, value)
            yield index, value

    english = groups.pop('en', {})
    if destination == 'en':
        for index, value in cached_english.items():
            finish(index, value)
    else:
        english.update(cached_english)
    for source, items in groups.items():
        if source + '-en' not in manifest():
            continue
        if destination == 'en':
            for index, value in to_english(source, items):
                finish(index, value)
            continue
        for batch in pivot_batches(items):
            intermediate = dict(to_english(source, batch))
            if english:
                intermediate.update(english)
                english = {}
            from_english(intermediate)
    if english:
        from_english(english)


def prefer_as_oom_victim():
    # If the instance runs out of memory anyway (an importer can grow while this child
    # runs), the kernel must stop this disposable child first, not the web process.
    # A polling watchdog in the web process cannot do this: the child can grow 135 MiB
    # in 100 ms, and a large parse in the web process holds the GIL (IJB-SRE-0210).
    try:
        with open('/proc/self/oom_score_adj', 'w') as adj:
            adj.write('1000')
    except OSError:
        pass


def run():
    if sys.platform.startswith('linux'):
        prefer_as_oom_victim()
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (CHILD_ADDRESS_LIMIT, CHILD_ADDRESS_LIMIT))
        resource.setrlimit(resource.RLIMIT_CPU, (12, 14))
        os.nice(4)
    payload = json.load(sys.stdin)
    pivots = {int(index): value for index, value in payload.get('pivots', {}).items()}
    translate([ListingField(*item) for item in payload['fields']], payload['target'], Path(sys.argv[1]),
              lambda index, value: print(json.dumps([index, value], ensure_ascii=False), flush=True),
              pivots=pivots,
              emit_pivot=lambda index, value: print(json.dumps([index, value, 'pivot'], ensure_ascii=False), flush=True))


if __name__ == '__main__':
    run()
