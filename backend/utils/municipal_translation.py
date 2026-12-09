"""Disambiguate Swedish workplace and municipal service terms using the source grammar."""
import re

from babel.lists import format_list

from utils.site_language import formatting_locale

DEPARTMENT = r"(?P<department>socialförvaltningen|utbildningsförvaltningen)"
POSITION = re.compile(rf"tjänsten är placerad (?:på|inom|vid) {DEPARTMENT}\b", re.I)
# Municipal names are copied with their publisher spelling, including hyphens and accents.
PLACE = r"(?P<place>(?-i:[A-ZÅÄÖÉ][^\W\d_]*(?:[- ][A-ZÅÄÖÉ][^\W\d_]*){0,3}))"
MUNICIPAL_QUESTION = re.compile(rf"vill du (?:jobba|arbeta) i {PLACE} kommun\?", re.I)
JOB_INVITATION = re.compile(r'då har vi (?:jobbet|tjänsten) (?:som )?du söker[!.]', re.I)
NAME = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:[-’'][^\W\d_]+)*"
WORKSITE = rf"{NAME}(?: {NAME}){{0,3}}"
SITE_HIRING = re.compile(rf'(?i:just nu söker vi|vi söker nu) (?i:en|ett) (?P<role>[\w -]{{2,65}}?) '
                         rf'(?i:till) (?P<site>{WORKSITE}) (?i:i) (?P<town>{WORKSITE})\.')
SITE_TITLE = re.compile(rf'(?P<role>[\w -]{{2,65}}?) (?i:sökes till) (?P<site>{WORKSITE})[.!]?')
INDUSTRY_HIRING = re.compile(r'vi söker nu (?P<role>[\w -]{2,65}) till en etablerad industriverksamhet\.', re.I)
CONTACT_PHONE = re.compile(rf'(?P<person>{NAME}(?: {NAME}){{1,3}}), (?i:telefon)\s*:?\s+(?P<phone>\+?\d[\d ()–-]{{5,25}}\d)')
RESIDENTS = re.compile(rf" som arbetar för att erbjuda invånarna i {PLACE} kommun en god och tillgänglig service "
                       r"utifrån individens egna behov", re.I)
EDUCATION = re.compile(rf" som är en av {PLACE} kommuns sex förvaltningar och ansvarar för förskola, grundskola, "
                       r"gymnasieskola, anpassad grund- och gymnasieskola och vuxenutbildning", re.I)
SERVICES = {
    'disability_support': r'funktionsnedsättning',
    'home_support_and_healthcare': r'hemtjänst och hälso- och sjukvård i hemmet',
    'individual_and_family_services': r'individ- och familjeomsorg(?: \(IFO\))?',
    'residential_care': r'vård- och omsorgsboenden',
}
SERVICE = re.compile('|'.join(f'(?P<{key}>{pattern})' for key, pattern in SERVICES.items()), re.I)
SERVICE_ITEM = '(?:' + '|'.join(SERVICES.values()) + ')'
WELFARE = re.compile(rf'sektor välfärd består av de fyra verksamheterna (?P<items>{SERVICE_ITEM}'
                     rf'(?:(?:, |,? (?:samt|och) ){SERVICE_ITEM}){{3}})', re.I)
CANDIDATE = re.compile(r'(?P<perspective>för att lyckas i rollen tror vi att )?du är en trygg och engagerad '
                       r'(?P<role>person|ledare) som har lätt för att skapa (?P<relationships>förtroendefulla relationer'
                       r'|förtroende och bygga starka samarbeten)', re.I)
LISTENING = re.compile(r"du är lyhörd, tålmodig och uthållig och har förmåga att motivera människor även när "
                       r"utvecklingen tar tid", re.I)
PERSONAL_QUALITY = re.compile(r"\b(du är en )trygg( och engagerad (?:person|ledare)\b)", re.I)
TRUSTING_RELATIONS = re.compile(r"\bsom har lätt för att skapa förtroendefulla relationer\b", re.I)
ATTENTIVE = re.compile(r"\b(du är )lyhörd(?=, tålmodig och uthållig\b)", re.I)


def clarify_workplace_senses(text):
    # Supply an unambiguous noun or verb to both neural providers for other continuations.
    # A digital service and a position's security classification use different constructions.
    if match := POSITION.match(text):
        text = 'Den här anställningen är knuten till ' + match['department'] + text[match.end():]
    text = PERSONAL_QUALITY.sub(r"\1självsäker\2", text)
    text = TRUSTING_RELATIONS.sub("som lätt bygger förtroendefulla relationer", text)
    return ATTENTIVE.sub(r"\1bra på att lyssna på andra", text)


def workplace_sentence(text, target, terms):
    if JOB_INVITATION.fullmatch(text):
        return terms['job_you_are_looking_for'][target]
    if place := MUNICIPAL_QUESTION.fullmatch(text):
        return terms['work_in_municipality'][target].format(place=place['place'])
    if contact := CONTACT_PHONE.fullmatch(text):
        return terms['telephone_after_name'][target].format(**contact.groupdict())
    if not text.endswith('.'):
        return None
    body = text[:-1]
    joiner = '' if target in ('ja', 'zh-Hans', 'zh-Hant') else ' '
    if position := POSITION.match(body):
        department = 'position_social_services' if position['department'].lower() == 'socialförvaltningen' else 'position_education'
        placement = terms[department][target]
        remainder = body[position.end():]
        if not remainder:
            return placement
        for pattern, key in ((RESIDENTS, 'services_for_residents'), (EDUCATION, 'municipal_education_remit')):
            if match := pattern.fullmatch(remainder):
                return placement + joiner + terms[key][target].format(place=match['place'])
        return None
    if match := WELFARE.fullmatch(body):
        items = list(SERVICE.finditer(match['items']))
        if {item.lastgroup for item in items} != SERVICES.keys():
            return None
        names = []
        for item in items:
            name = terms[item.lastgroup][target]
            if item[0].upper().endswith('(IFO)'):
                name += ' (IFO)' if joiner else '（IFO）'
            names.append(name)
        return terms['four_welfare_services'][target].format(services=format_list(names, locale=formatting_locale(target)))
    if candidate := CANDIDATE.fullmatch(body):
        role = 'leader' if candidate['role'].lower() == 'ledare' else 'candidate'
        skill = ('readily_build_trusting_relationships' if candidate['relationships'].lower() == 'förtroendefulla relationer'
                 else 'readily_build_trust_and_collaboration')
        description = terms[role + '_confident_and_dedicated'][target] + terms[skill][target]
        return terms['candidate_profile_for_role'][target] + joiner + description if candidate['perspective'] else description
    if LISTENING.fullmatch(body):
        return terms['listen_and_motivate'][target]
    return None
