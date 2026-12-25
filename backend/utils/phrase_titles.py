"""Recurring title phrases from single publishers, with reviewed wording.

Japanese fixed-term civil service posts (jinji) and Queensland teacher
posts (qldeducation) give a reviewed head and keep the rest as published.
Swedish truck-driver adverts (platsbanken) are rendered whole from
reviewed catalogue phrases; the town name stays as written.
"""
import re

from utils.site_language import ui_text

JAPANESE_FIXED_TERM = re.compile(
    r'(?P<special>特定)?任期付(?P<mofa>外務省)?職員の募集(?:について)?(?P<tail>[（(].+[)）])?')
QUEENSLAND_TEACHER = re.compile(
    r'Teacher\s*[-–,]\s*(?:(?P<stage>Primary|Secondary)\b(?!\s*/)\s*[-–,]?\s*)?(?P<tail>\S.*)', re.I)
SWEDISH_DRIVER = re.compile(
    r'(?P<category>CE|C)-chaufför(?:er)?\s+sökes\s+för\s+(?:sommarjobb|sommaruppdrag)\s+(?P<year>20\d\d)'
    r'\s+–\s+(?P<shift>dagtid|natt)(?:\s+i\s+(?P<place>[A-ZÅÄÖ][\w-]+))?!?'
    r'|(?P<category2>CE|C)-chaufför\s+–\s+nattjobb\s+i\s+(?P<place2>[A-ZÅÄÖ][\w-]+)\s+–\s+Heltid')


def phrase_head(field, target):
    """Return (reviewed head, published tail) for a known phrase, or None."""
    text = ' '.join(field.text.split())
    if field.source == 'jinji' and target != 'ja' and (match := JAPANESE_FIXED_TERM.fullmatch(text)):
        if match['mofa']:
            key = ('Fixed-term specialist post, Ministry of Foreign Affairs of Japan' if match['special']
                   else 'Fixed-term post, Ministry of Foreign Affairs of Japan')
        else:
            key = 'Fixed-term specialist civil service post' if match['special'] else 'Fixed-term civil service post'
        return ui_text(target, key), match['tail'] or ''
    if field.source == 'qldeducation' and target != 'en' and (match := QUEENSLAND_TEACHER.fullmatch(text)):
        stage = (match['stage'] or '').casefold()
        key = {'primary': 'Primary teacher', 'secondary': 'Secondary teacher'}.get(stage, 'School teacher')
        return ui_text(target, key), match['tail']
    return None


def swedish_driver_title(field, target):
    if field.kind != 'title' or field.source != 'platsbanken':
        return None
    match = SWEDISH_DRIVER.fullmatch(' '.join(field.text.split()))
    if not match:
        return None
    category = match['category'] or match['category2']
    parts = [ui_text(target, 'Driver with a category {category} licence', category=category)]
    if match['year']:
        parts.append(f"{ui_text(target, 'Summer')} {match['year']}")
        parts.append(ui_text(target, 'Night shift' if match['shift'] == 'natt' else 'Day shift'))
        place = match['place']
    else:
        parts += [ui_text(target, 'Night shift'), ui_text(target, 'Full-time')]
        place = match['place2']
    if place:
        parts.append(place)
    return ' · '.join(parts)
