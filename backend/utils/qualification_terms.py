"""Keep an employer's stated requirement attached to the qualification it describes."""
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from babel.lists import format_list

from utils.site_language import CATALOGS, formatting_locale, ui_text


REQUIRED = 'Required: {item}'
PREFERRED = 'Preferred: {item}'
OPTIONAL = 'Preferred but not required: {item}'
UNNEEDED = 'Not required: {item}'
FOR_ROLE = 'Required for this role: {item}'
STRONGLY = 'Strongly preferred: {item}'

# More-specific expressions come first so a negative or optional statement cannot match as required.
PREDICATES = {
    'sv': (
        (OPTIONAL, r'är (?:meriterande|ett plus|en fördel),? men (?:det är )?(?:inget|inte (?:ett|något)) krav'),
        (OPTIONAL, r'är (?:inget|inte (?:ett|något)) krav,? men (?:är )?meriterande'),
        (UNNEEDED, r'(?:är (?:inget|inte (?:ett|något)) krav|krävs inte)'),
        (FOR_ROLE, r'(?:är ett krav|krävs) för (?:tjänsten|rollen)'),
        (STRONGLY, r'är (?:starkt|mycket) meriterande'),
        (PREFERRED, r'är (?:meriterande|ett plus|en fördel)'),
        (REQUIRED, r'(?:är (?:ett )?krav|krävs)'),
    ),
    # Exact, unconditional qualification predicates from French, German and Czech.
    # Unknown subjects in these languages remain in free-text translation rather
    # than being assigned a requirement strength by a partial match.
    'fr': (
        (OPTIONAL, r"(?:est )?(?:souhaité(?:e|s|es)?|un atout|apprécié(?:e|s|es)?),? mais (?:n['’]est pas |non |pas )(?:exigé(?:e|s|es)?|obligatoire|requis(?:e|es)?)"),
        (UNNEEDED, r"n['’]est pas (?:exigé(?:e|s|es)?|obligatoire|requis(?:e|es)?|nécessaire)"),
        (FOR_ROLE, r"(?:est )?(?:exigé(?:e|s|es)?|obligatoire|requis(?:e|es)?) pour (?:ce|le) poste"),
        (STRONGLY, r"(?:est )?(?:vivement|fortement) (?:souhaité(?:e|s|es)?|apprécié(?:e|s|es)?)"),
        (PREFERRED, r"(?:est )?(?:souhaité(?:e|s|es)?|un atout|apprécié(?:e|s|es)?)"),
        (REQUIRED, r"(?:est )?(?:exigé(?:e|s|es)?|obligatoire|requis(?:e|es)?)"),
    ),
    'de': (
        (OPTIONAL, r"(?:ist )?(?:von Vorteil|erwünscht),? aber (?:nicht erforderlich|keine Voraussetzung|nicht zwingend erforderlich)"),
        (UNNEEDED, r"(?:ist |sind )?(?:nicht erforderlich|nicht notwendig|keine Voraussetzung)"),
        (FOR_ROLE, r"(?:ist |sind )?(?:für diese Stelle erforderlich|Voraussetzung für diese Stelle)"),
        (STRONGLY, r"(?:ist |sind )?(?:besonders erwünscht|sehr erwünscht)"),
        (PREFERRED, r"(?:ist |sind )?(?:von Vorteil|erwünscht|wünschenswert)"),
        (REQUIRED, r"(?:ist |sind )?(?:zwingend erforderlich|erforderlich|Voraussetzung|notwendig)"),
    ),
    'cs': (
        (OPTIONAL, r"(?:je )?výhodou,? (?:nikoli|nikoliv|ale není|ne však) podmínkou"),
        (UNNEEDED, r"(?:není (?:podmínkou|nutn[áéý]|povinn[áéý]|požadován[áé]?))"),
        (FOR_ROLE, r"(?:je )?(?:podmínkou|nutn[áéý]) pro tuto pozici"),
        (STRONGLY, r"(?:je )?velkou výhodou"),
        (PREFERRED, r"(?:je )?výhodou"),
        (REQUIRED, r"(?:je )?(?:podmínkou|nutn[áéý]|povinn[áéý]|požadován[áé]?)"),
    ),
    'en': (
        (OPTIONAL, r'(?:is |are )?(?:preferred|desirable),? but (?:is |are )?not (?:required|mandatory|essential)'),
        (UNNEEDED, r'(?:is|are) not (?:required|necessary|mandatory)'),
        (FOR_ROLE, r'(?:is|are) (?:required|mandatory) for (?:this|the) (?:role|position)'),
        (STRONGLY, r'(?:is|are) (?:strongly|highly) preferred'),
        (PREFERRED, r'(?:is|are) (?:preferred|desirable)'),
        (REQUIRED, r'(?:is|are) (?:required|mandatory|essential)'),
    ),
}
ENDINGS = tuple((lang, strength, re.compile(r'\s+(?:' + pattern + ')$', re.I))
                for lang, forms in PREDICATES.items() for strength, pattern in forms)
NO_EXPERIENCE = (
    ('en', re.compile(r'no (?P<item>.+?) (?:is )?(?:required|needed|necessary)', re.I)),
    ('sv', re.compile(r'(?:du behöver ingen (?P<unneeded>.+)|ingen (?P<item>.+?) (?:krävs|behövs))', re.I)),
)
HEADINGS = tuple((lang, message, re.compile(pattern, re.I)) for lang, message, pattern in (
    ('sv', 'Required qualifications', r'kvalifikationskrav|de krav vi har är'),
    ('sv', 'Preferred experience', r'(?:det är meriterande|vi ser (?:det|detta) som meriterande) om du (?:(?:också|även) )?har erfarenhet av'),
    ('sv', 'Preferred qualifications', r'följande är meriterande|det är meriterande (?:med|om du(?: (?:(?:också|även) )?har)?)'
                                       r'|vi ser (?:det|detta) som meriterande om du(?: (?:(?:också|även) )?har)?'),
    ('fr', 'Required qualifications', r'qualifications requises|conditions obligatoires|exigences obligatoires'),
    ('fr', 'Preferred qualifications', r'qualifications souhaitées|qualifications appréciées'),
    ('de', 'Required qualifications', r'Anforderungen|zwingende Voraussetzungen'),
    ('de', 'Preferred qualifications', r'wünschenswerte Qualifikationen|erwünschte Qualifikationen'),
    ('cs', 'Required qualifications', r'povinné požadavky|požadované kvalifikace'),
    ('cs', 'Preferred qualifications', r'výhodou|vítané kvalifikace'),
    ('en', 'Required qualifications', r'required qualifications|mandatory requirements|requirements'),
    ('en', 'Preferred qualifications', r'preferred qualifications|desirable qualifications'),
    ('en', 'Preferred experience', r'preferred experience'),
    ('en', 'Experience required', r'experience required'),
))
SIGNAL = re.compile(r'krav|krävs|behövs|behöver ingen|meriterande|ett plus|en fördel|requir|prefer|mandatory|desirable|essential|needed|necessary'
                    r'|exig|obligatoire|requis|souhait|atout|appréci|nécessaire'
                    r'|erforderlich|voraussetzung|anforderungen|erwünscht|wünschenswert|notwendig|von vorteil'
                    r'|výhodou|podmínkou|nutn|povinn|požadován|vítané', re.I)
EMPLOYER_PREFERENCE = re.compile(r'(?:har du (?P<inverted>.+?),? (?:så )?ser vi (?:det|detta) som meriterande'
                                 r'|(?:det är meriterande|vi ser (?:det|detta) som meriterande) om du har (?P<direct>.+))', re.I)
BREAK = re.compile(r'(?<=[.!?])(?i:(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\bt\.ex\.)(?<!\bbl\.a\.)(?<!\bdvs\.)(?<!\bvs\.))'
                   r'(?=[ \t]+[A-ZÅÄÖÉ])')
BULLET = re.compile(r'^(?:(?:[•▪*–-]|🚗|✅)[ \t\xa0]*)')
NOTES = {'sv': 'observera att ', 'en': 'please note that '}

# Unknown topics can be translated independently only inside a recognisable noun phrase.
TOPIC = {
    'sv': re.compile(r'(?:(?:tidigare|relevant|dokumenterad|praktisk|god|goda) )*(?:erfarenhet (?:av|från|inom|som)|kunskap(?:er)? (?:i|om|inom)|utbildning (?:i|inom))\s+(?=\S)', re.I),
    'en': re.compile(r'(?:(?:prior|previous|relevant|practical|professional|demonstrated) )*(?:experience (?:in|with|as|of)|knowledge of|proficiency in|familiarity with|certification in)\s+(?=\S)', re.I),
}
UNSAFE = re.compile(r'[.!?;:\n]|\b(?:krav|krävs|kräver|inte|inget|ingen|utan|om|endast|måste|men|är|behöver|meriterande|obligatorisk\w*|frivillig\w*|valfri\w*|not|no|never|except|unless|if|only|but|must|required|preferred|mandatory|optional|is|are|should)\b', re.I)
STRENGTH = {lang: re.compile(pattern, re.I) for lang, pattern in
            json.loads((CATALOGS / 'qualificationStrength.json').read_text(encoding='utf-8')).items()}

ALIASES = {
    'sv': {
        'specialist training in the care of children and adolescents': ('specialistutbildning inom barn och ungdomar',),
        'previous work experience in healthcare': ('tidigare erfarenhet från arbete inom hälso- och sjukvården',
                                                   'tidigare arbetslivserfarenhet inom hälso- och sjukvården'),
        'experience': ('erfarenhet',), 'previous experience': ('tidigare erfarenhet',),
        'work experience': ('arbetslivserfarenhet',), 'previous work experience': ('tidigare arbetslivserfarenhet',),
        'sales experience': ('säljerfarenhet', 'erfarenhet av försäljning'),
        'previous sales experience': ('tidigare säljerfarenhet', 'tidigare erfarenhet av försäljning'),
        'experience in a similar role': ('erfarenhet av liknande arbete', 'erfarenhet från liknande arbete'),
        'other language skills': ('övriga språkkunskaper', 'ytterligare språkkunskaper'),
        'spoken and written Swedish': ('svenska i tal och skrift',),
        'a forklift training certificate': ('truckkort',),
        'Swedish citizenship': ('svenskt medborgarskap',),
    },
    'fr': {
        'experience': ('expérience',), 'previous experience': ('expérience préalable', 'expérience antérieure'),
        'work experience': ('expérience professionnelle',),
        'sales experience': ('expérience en vente', 'expérience dans la vente'),
        'experience in a similar role': ('expérience dans un poste similaire',),
        'a forklift training certificate': ('certificat de formation à la conduite de chariots élévateurs',),
    },
    'de': {
        'experience': ('erfahrung',), 'previous experience': ('vorherige erfahrung', 'bisherige erfahrung'),
        'work experience': ('berufserfahrung',), 'sales experience': ('verkaufserfahrung', 'erfahrung im verkauf'),
        'experience in a similar role': ('erfahrung in einer ähnlichen position',),
    },
    'cs': {
        'experience': ('zkušenosti',), 'previous experience': ('předchozí zkušenosti',),
        'work experience': ('praxe', 'pracovní zkušenosti', 'pracovní praxe'),
        'previous work experience': ('předchozí praxe',),
        'sales experience': ('zkušenosti s prodejem', 'praxe v prodeji'),
        'experience in a similar role': ('praxe na obdobné pozici', 'zkušenosti na podobné pozici'),
    },
    'en': {
        'experience': ('experience',), 'previous experience': ('previous experience', 'prior experience'),
        'work experience': ('work experience',), 'previous work experience': ('prior work experience', 'previous work experience'),
        'sales experience': ('sales experience', 'experience in sales'),
        'previous sales experience': ('prior sales experience', 'previous sales experience', 'previous experience in sales'),
        'previous restaurant experience': ('prior restaurant experience', 'previous restaurant experience'),
        'previous experience in a hospital setting': ('previous experience in a hospital setting', 'prior experience in a hospital setting'),
        'experience in a similar role': ('experience in a similar role',),
        'a forklift training certificate': ('a forklift training certificate', 'forklift training certificate'),
        'Swedish citizenship': ('swedish citizenship',),
    },
}
WORDS = {lang: {form: message for message, forms in entries.items() for form in forms} for lang, entries in ALIASES.items()}
CATEGORY = r'(?:AM|A[12]?|B1?|BE|C1?E?|D1?E?)'
SV_LICENCE = re.compile(rf'(?P<valid>giltigt )?(?:(?P<prefix>{CATEGORY})[ ‐‑-]*körkort|körkort(?: (?:med behörighet )?(?P<suffix>{CATEGORY}))?)', re.I)
EN_LICENCE = re.compile(rf"(?:(?:a|an) )?(?P<valid>valid )?(?:(?:category |class )?(?P<category>{CATEGORY}) )?(?:driving|driver['’]s) licen[cs]e", re.I)
OTHER_LICENCES = {
    'fr': re.compile(rf"(?:(?:un|le) )?permis de conduire(?: (?:de (?:la )?catégorie )?(?P<category>{CATEGORY}))?(?P<valid> en cours de validité| valide)?", re.I),
    'de': re.compile(rf"(?:(?:ein|der) )?(?P<valid>gültiger )?führerschein(?: (?:der )?klasse (?P<category>{CATEGORY}))?", re.I),
    'cs': re.compile(rf"(?P<valid>platný )?(?:řidičský průkaz|řidičské oprávnění)(?: (?:skupiny|sk\.) (?P<category>{CATEGORY}))?", re.I),
}
SWEDISH_CEFR = re.compile(r'språkkunskap(?:er)? i svenska (?P<spoken>i tal och skrift )?(?:motsvarande lägst|lägst motsvarande|på lägst|lägst) nivå (?P<level>[ABC][12]) enligt Europarådets nivåskala', re.I)
LICENCE_CONDITIONS = {
    'sv': {' för manuell bil': '{licence} for manual vehicles', ' (manuell)': '{licence} for manual vehicles',
           ' och bil': '{licence} and a car', ' och egen bil': '{licence} and your own car',
           ' och tillgång till bil': '{licence} and access to a car'},
    'en': {' for manual vehicles': '{licence} for manual vehicles', ' and a car': '{licence} and a car',
           ' and your own car': '{licence} and your own car', ' and access to a car': '{licence} and access to a car'},
}


def reviewed_subject(text, language, target):
    key = ' '.join(text.casefold().split())
    if message := WORDS.get(language, {}).get(key):
        return ui_text(target, message)
    if language == 'sv':
        if wording := technical_experience(key, target):
            return wording
    if language == 'sv' and (match := SWEDISH_CEFR.fullmatch(text)):
        message = ('spoken and written Swedish at CEFR level {level} or higher' if match['spoken']
                   else 'Swedish at CEFR level {level} or higher')
        return ui_text(target, message, level=match['level'])
    return licence_subject(text, language, target)


MACHINING_TERMS = json.loads((Path(__file__).resolve().parents[1] / 'data' /
                               'reviewed_machining_experience.json').read_text(encoding='utf-8'))
MACHINING_EXPERIENCE = re.compile(r'erfarenhet av både (fräsning|svarvning) och (fräsning|svarvning)'
                                  r'( och att arbeta med korta ställtider)?')
CNC_ALTERNATIVES = re.compile(r'(tidigare )?erfarenhet av cnc-maskiner, (fräsning|svarvning) eller (fräsning|svarvning)'
                              r'(, alternativt en teknisk utbildning eller erfarenhet från industrin)?')
PROJECT_TOPICS_VI = {'produktutveckling': 'phát triển sản phẩm', 'internationella projekt': 'các dự án quốc tế',
                     'etablerade projektstyrningsmetoder och verktyg': 'các phương pháp và công cụ quản lý dự án đã được áp dụng'}
PROJECT_TOPIC = '|'.join(map(re.escape, PROJECT_TOPICS_VI))
PROJECT_EXPERIENCE = re.compile(rf'erfarenhet av (?P<items>(?:{PROJECT_TOPIC})(?:, (?:{PROJECT_TOPIC}))*)'
                                rf'(?: (?P<join>eller|och) (?P<last>{PROJECT_TOPIC}))?')


def technical_experience(text, target):
    # In this machining context, svarvning is lathe turning. Use reviewed
    # process vocabulary in every language, and preserve both/either, prior
    # experience and the alternative training/industry qualification.
    terms = MACHINING_TERMS.get(target)
    if not terms:
        return None
    cutting = {'fräsning': terms['milling'], 'svarvning': terms['turning']}
    if (match := MACHINING_EXPERIENCE.fullmatch(text)) and match[1] != match[2]:
        skills = terms['both'].format(first=cutting[match[1]], second=cutting[match[2]])
        return skills + (terms['short_setup'] if match[3] else '')
    if (match := CNC_ALTERNATIVES.fullmatch(text)) and match[2] != match[3]:
        frame = terms['prior_alternatives'] if match[1] else terms['alternatives']
        skills = frame.format(first=cutting[match[2]], second=cutting[match[3]])
        return skills + (terms['other_qualifications'] if match[4] else '')
    # The reviewed project-management expressions are currently Vietnamese.
    if target == 'vi' and (match := PROJECT_EXPERIENCE.fullmatch(text)):
        items = [PROJECT_TOPICS_VI[topic] for topic in match['items'].split(', ')]
        if match['last']:
            items.append(PROJECT_TOPICS_VI[match['last']])
            return 'kinh nghiệm về ' + format_list(items, style='or' if match['join'] == 'eller' else 'standard', locale='vi')
        return 'kinh nghiệm về ' + ', '.join(items)
    return None


def technical_experience_vi(text):
    return technical_experience(text, 'vi')


def licence_subject(text, language, target):
    template = '{licence}'
    for suffix, condition in LICENCE_CONDITIONS.get(language, {}).items():
        if text.casefold().endswith(suffix):
            text, template = text[:-len(suffix)], condition
            break
    pattern = SV_LICENCE if language == 'sv' else EN_LICENCE if language == 'en' else OTHER_LICENCES.get(language)
    if pattern is None or not (match := pattern.fullmatch(text)):
        return None
    category = (match['prefix'] or match['suffix']) if language == 'sv' else match['category']
    if category:
        message = 'a valid category {category} driving licence' if match['valid'] else 'a category {category} driving licence'
        licence = ui_text(target, message, category=category)
    else:
        licence = ui_text(target, 'a valid driving licence' if match['valid'] else 'a driving licence')
    return ui_text(target, template, licence=licence)


def licence_bullet(text, target):
    # In a list, the heading supplies the requirement. A bare credential cannot supply it.
    if len(text) > 150 or '\n' in text or '\r' in text or not re.search(r'körkort|licen[cs]e', text, re.I):
        return None
    bullet = match[0] if (match := BULLET.match(text)) else ''
    item = text[len(bullet):].removesuffix('.')
    language = 'sv' if 'körkort' in item.casefold() else 'en'
    if language == 'sv':
        item = re.sub(r'^(?:du )?har ', '', item, flags=re.I)
    if value := licence_subject(item, language, target):
        if target == language:
            return text
        ending = ('。' if target in ('ja', 'zh-Hans', 'zh-Hant') else '.') if text.endswith('.') else ''
        return bullet + value[:1].upper() + value[1:] + ending
    return None


@dataclass(frozen=True)
class Qualification:
    language: str
    message: str
    item: str
    bullet: str
    punctuation: str
    note: bool = False

    def frame(self, target):
        text = ui_text(target, self.message, item='{item}')
        if self.note:
            text = ui_text(target, 'Please note: {condition}', condition=text)
        punctuation = self.punctuation
        if target in ('ja', 'zh-Hans', 'zh-Hant'):
            punctuation = {'.': '。', ':': '：', ';': '；'}.get(punctuation, punctuation)
        elif target == 'fr' and punctuation in (':', ';'):
            punctuation = '\u00a0' + punctuation
        before, _, after = text.partition('{item}')
        return self.bullet + before, after + punctuation

    def render(self, original, target):
        if self.language == target:
            return original
        value = reviewed_subject(self.item, self.language, target) if self.item else ''
        if value is None:
            return None
        before, after = self.frame(target)
        return before + value + after


def qualification(text):
    if len(text) > 420 or '\n' in text or '\r' in text or not SIGNAL.search(text):
        return None
    return _qualification(text)


@lru_cache(maxsize=4096)
def _qualification(text):
    bullet = match[0] if (match := BULLET.match(text)) else ''
    raw = text[len(bullet):]
    punctuation = raw[-1:] if raw[-1:] in ('.', ':', ';') else ''
    body = (raw[:-1] if punctuation else raw).rstrip()
    for language, message, heading in HEADINGS:
        if heading.fullmatch(body):
            return Qualification(language, message, '', bullet, punctuation)
    if match := EMPLOYER_PREFERENCE.fullmatch(body):
        item = match[match.lastgroup]
        if safe_topic(item, 'sv') or reviewed_subject(item, 'sv', 'en') is not None:
            return Qualification('sv', PREFERRED, item, bullet, punctuation)
    for language, pattern in NO_EXPERIENCE:
        if match := pattern.fullmatch(body):
            item = match[match.lastgroup]
            if reviewed_subject(item, language, 'en') is not None or safe_topic(item, language):
                return Qualification(language, UNNEEDED, item, bullet, punctuation)
            return None
    for language, strength, ending in ENDINGS:
        if not (predicate := ending.search(body)):
            continue
        item = body[:predicate.start()]
        note_prefix = NOTES.get(language)
        note = bool(note_prefix and item.casefold().startswith(note_prefix))
        if note:
            item = item[len(note_prefix):]
        if reviewed_subject(item, language, 'en') is not None or safe_topic(item, language):
            return Qualification(language, strength, item, bullet, punctuation, note)
    return None


ACTIVITIES = {
    'arbetsgivarkontakter': 'employer_liaison', 'arbetsmarknadsinsatser': 'employment_support_measures',
    'matchning': 'job_matching', 'samordning': 'coordination_activity', 'annat liknande arbete': 'similar_work',
}
EXPERIENCE_LIST = re.compile(r'(?P<bullet>(?:[•▪*–-][ \t]*)?)du har erfarenhet av (?P<activities>[^.!?:;\r\n]{1,200})(?P<end>\.?)', re.I)


def experience_activities(text, target, terms):
    match = EXPERIENCE_LIST.fullmatch(text)
    if not match:
        return None
    # A final conjunction scopes the whole comma-separated list. Mixed conjunctions,
    # exclusions and unrecognized subjects go through the ordinary translation path.
    parts = re.split(r' (eller|och) ', match['activities'].casefold())
    if len(parts) != 3:
        return None
    leading, conjunction, last = parts
    topics = [word.strip() for word in leading.rstrip(',').split(',')] + [last.strip()]
    if any(topic not in ACTIVITIES for topic in topics):
        return None
    if 'matchning' in topics and not {'arbetsgivarkontakter', 'arbetsmarknadsinsatser'}.intersection(topics):
        return None
    labels = [terms[ACTIVITIES[topic]][target] for topic in topics]
    style = 'or' if conjunction == 'eller' else 'standard'
    activities = format_list(labels, style=style, locale=formatting_locale(target))
    statement = terms['experience_in_activities'][target].format(activities=activities)
    ending = '。' if match['end'] and target in ('ja', 'zh-Hans', 'zh-Hant') else match['end']
    return match['bullet'] + statement + ending


def safe_topic(item, language):
    pattern = TOPIC.get(language)
    head = pattern.match(item) if pattern else None
    return len(item) <= 180 and head is not None and not UNSAFE.search(item, head.end())


def qualification_sentences(text):
    if SIGNAL.search(text):
        sentences = []
        for sentence in BREAK.split(text):
            clauses = re.split(r'(?<=;)(?=[ \t]+\S)', sentence)
            if len(clauses) > 1 and all(qualification(clause.strip()) for clause in clauses):
                sentences.extend(clauses)
            else:
                sentences.append(sentence)
        if len(sentences) > 1 and any(qualification(sentence.strip()) for sentence in sentences):
            return sentences
    return None
