"""Reviewed specialist terminology in listings, including model output and multi-sentence paragraphs."""
import json
import re
from dataclasses import dataclass

from utils.site_language import CATALOGS


@dataclass(frozen=True)
class Term:
    source: re.Pattern
    text: str | None
    meaning: re.Pattern
    employment_method: bool


GLOSSARIES = {
    language: tuple(Term(re.compile(entry['source'], re.I), entry.get('term'), re.compile(entry['meaning'], re.I),
                         entry.get('employmentMethod', False))
                    for entry in entries)
    for language, entries in json.loads((CATALOGS / 'specialistTerms.json').read_text(encoding='utf-8')).items()
}
PATTERNS = {language: re.compile('|'.join(term.source.pattern for term in terms), re.I)
            for language, terms in GLOSSARIES.items()}
METHODS = re.compile('|'.join(term.source.pattern for term in GLOSSARIES['vi'] if term.text), re.I)
EMPLOYMENT_METHODS = tuple(term for term in GLOSSARIES['vi'] if term.employment_method)
SENTENCE_BREAK = re.compile(r'(?<=[.!?])(?=[ \t]+[A-ZÅÄÖ])')
# A frame applies to the entire sentence. Missing conditions and different obligations must remain visible.
SWEDISH_FRAMES = {
    '': '{terms}',
    'vi arbetar med': 'Chúng tôi áp dụng {terms}',
    'vi arbetar utifrån': 'Chúng tôi làm việc dựa trên {terms}',
    'kunskap om': 'Kiến thức về {terms}',
    'har kunskap om': 'Có kiến thức về {terms}',
    'har förståelse för': 'Hiểu về {terms}',
    'erfarenhet av': 'Kinh nghiệm về {terms}',
    'har erfarenhet av': 'Có kinh nghiệm về {terms}',
    'du har erfarenhet av': 'Bạn có kinh nghiệm về {terms}',
    'du måste ha erfarenhet av': 'Bạn bắt buộc phải có kinh nghiệm về {terms}',
    'har kunskap om eller erfarenhet av': 'Có kiến thức hoặc kinh nghiệm về {terms}',
    'det är meriterande om du har erfarenhet av': 'Có kinh nghiệm về {terms} là một lợi thế',
    'du behöver inte ha erfarenhet av': 'Bạn không cần có kinh nghiệm về {terms}',
}
JOINS = {'och': ' và ', 'samt': ' và ', 'eller': ' hoặc '}
EXPECTATION = {'förväntas': 'Nhà tuyển dụng mong bạn', 'ska': 'Bạn phải', 'behöver': 'Bạn cần', 'kan': 'Bạn có thể'}
ACTIVITY = {'ditt stöd': 'cách hỗ trợ', 'stödet': 'cách hỗ trợ', 'aktiviteterna': 'các hoạt động',
            'insatserna': 'các biện pháp hỗ trợ'}
PERSON = {'varje persons': 'từng người', 'personens': 'người đó', 'individens': 'người đó',
          'brukarens': 'người được hỗ trợ', 'kundens': 'khách hàng', 'elevens': 'học sinh'}
SUPPORT = re.compile(
    rf"du (?P<modal>{'|'.join(EXPECTATION)}) (?P<work>arbeta strukturerat och metodiskt,? (?:samt|och) )?"
    rf"anpassa (?P<activity>{'|'.join(ACTIVITY)}) (?:efter|utifrån|till) (?P<person>{'|'.join(PERSON)}) "
    r"(?P<basis>behov|förutsättningar) och dagsform(?P<punct>\.?)")
EXERCISE = {'träningen': 'việc tập luyện', 'övningarna': 'các bài tập', 'aktiviteterna': 'các hoạt động'}
TRAINING = re.compile(r'(?:(?P<therefore>därför är våra pass utformade så att )|(?P<sessions>våra pass är utformade så att ))?'
                      rf"deltagarna kan anpassa (?P<activity>{'|'.join(EXERCISE)}) efter sin egen "
                      r'(?P<basis>nivå|förmåga) och dagsform(?P<punct>\.?)')


def specialist_sentences(text, target):
    pattern = PATTERNS.get(target)
    if pattern and pattern.search(text):
        pieces = SENTENCE_BREAK.split(text)
        if len(pieces) > 1:
            return pieces
    return None


def specialist_meaning_preserved(source, value, target):
    return all(not term.source.search(source) or term.meaning.search(value)
               for term in GLOSSARIES.get(target, ()))


def employment_method_spans(text):
    # An expanded name identifies the method. IPS alone can be a display type,
    # and ordinary supported employment need not refer to the named model.
    named = [(match, term.text) for term in EMPLOYMENT_METHODS for match in term.source.finditer(text)]
    yield from named
    if named:
        for match in re.finditer(r'\bSupported Employment\b', text):
            if all(match.end() <= other.start() or match.start() >= other.end() for other, _ in named):
                yield match, 'mô hình việc làm có hỗ trợ'


def reviewed_specialist_sentence(text, target):
    if target != 'vi' or '\n' in text or '\r' in text:
        return None
    if text[:3].casefold() == 'du ' and (match := SUPPORT.fullmatch(text.casefold())):
        work = 'làm việc có tổ chức, có phương pháp và ' if match['work'] else ''
        basis = 'nhu cầu' if match['basis'] == 'behov' else 'khả năng'
        return (f"{EXPECTATION[match['modal']]} {work}điều chỉnh {ACTIVITY[match['activity']]} cho phù hợp với "
                f"{basis} và tình trạng của {PERSON[match['person']]} trong ngày hôm đó{match['punct']}")
    if text[:3].casefold() in ('där', 'vår', 'del') and (match := TRAINING.fullmatch(text.casefold())):
        opening = 'Vì vậy, ' if match['therefore'] else ''
        if match['therefore'] or match['sessions']:
            opening += 'các buổi tập của chúng tôi được thiết kế để '
        basis = 'trình độ' if match['basis'] == 'nivå' else 'khả năng'
        value = (f"{opening}người tham gia có thể điều chỉnh {EXERCISE[match['activity']]} cho phù hợp với "
                 f"{basis} và thể trạng của mình hôm đó{match['punct']}")
        return value[:1].upper() + value[1:]
    return reviewed_methods(text)


def reviewed_methods(text):
    first = METHODS.search(text)
    if not first:
        return None
    prefix = text[:first.start()]
    bullet = re.match(r'[ \t]*(?:[•*–-][ \t]*)?', prefix)[0]
    frame = re.sub(r'\b(?:ett|en)$', '', prefix[len(bullet):].strip().casefold()).strip()
    if frame not in SWEDISH_FRAMES:
        return None
    parts, stop = [], first.start()
    for match in METHODS.finditer(text, stop):
        if parts:
            join = JOINS.get(re.sub(r'\s+(?:ett|en)$', '', text[stop:match.start()].strip().casefold()))
            if join is None:
                return None
            parts.append(join)
        term = next(t for t in GLOSSARIES['vi'] if t.source.fullmatch(match[0]))
        parts.append(term.text)
        stop = match.end()
    ending = text[stop:]
    if ending.strip() not in ('', '.'):
        return None
    value = SWEDISH_FRAMES[frame].format(terms=''.join(parts))
    return bullet + value[:1].upper() + value[1:] + ending
