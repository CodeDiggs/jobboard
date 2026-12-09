"""Translate the participants and actions in Swedish clinical job descriptions."""
import re


RECIPIENTS = r'patienter(?: och (?:deras )?(?P<relation>närstående|anhöriga))?'
COUNSELING = r'kris-? och stödsamtal'
TREATMENT = re.compile(
    r'dina arbetsuppgifter (?:innefattar|omfattar) psykosocialt behandlingsarbete bestående av '
    + COUNSELING + r' med ' + RECIPIENTS +
    r'(?P<advice>, rådgivning och vägledning i sociala frågor)?'
    r'(?P<coordination> (?:samt|och) kontakter med andra vårdgivare och samarbetspartners?)?\.', re.I)
MEETINGS = re.compile(r'arbetet innebär bland annat att du träffar ' + RECIPIENTS + r' för ' + COUNSELING + r'\.', re.I)
PATIENT_FOCUS = re.compile(r'du arbetar på ett professionellt sätt (?:där du|och du) (?:ständigt|alltid) har patienten i fokus\.', re.I)
PERSONAL_FIT = re.compile(r'(?:stor vikt läggs vid|vi lägger stor vikt vid) personlig lämplighet\.', re.I)
PEOPLE = {'närstående': 'patients_and_loved_ones', 'anhöriga': 'patients_and_relatives'}


def clinical_statement(text, target, terms):
    if PATIENT_FOCUS.fullmatch(text):
        return terms['patient_centered_work'][target]
    if PERSONAL_FIT.fullmatch(text):
        return terms['importance_of_personal_fit'][target]
    match = TREATMENT.fullmatch(text) or MEETINGS.fullmatch(text)
    if not match:
        return None
    # Each language uses the same grammatical case for the recipient in both
    # frames. A patient alone, a relative and a person close to them are distinct.
    relation = (match['relation'] or '').casefold()
    recipients = terms[PEOPLE.get(relation, 'patients_only')][target]
    if match.re is MEETINGS:
        return terms['counseling_meetings'][target].format(recipients=recipients)
    sentences = [terms['psychosocial_counseling'][target].format(recipients=recipients)]
    if match['advice']:
        sentences.append(terms['social_advice_and_guidance'][target])
    if match['coordination']:
        sentences.append(terms['contact_care_providers_and_partners'][target])
    return ('' if target in ('ja', 'zh-Hans', 'zh-Hant') else ' ').join(sentences)
