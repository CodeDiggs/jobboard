"""Reviewed wording for school job titles built from a closed vocabulary.

Queensland Education publishes "Teacher - Primary, Year 1, Chatswood Hills State School".
Every part except the school name must be in reviewed_school_terms.json; the school
name is kept as written. Anything else returns None, so the original title is shown:
a wrong translation is worse than none.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

TEACHER = re.compile(r'Teacher\s+-\s+(?P<rest>.+)')
# Kept as written: "Mount Cotton State School", "Kirwan State High School (Townsville)".
SCHOOL = re.compile(
    r"(?:[A-Z][\w'’.]*(?:[ -](?:[A-Z][\w'’.]*|of|the|and))*\s+)"
    r"(?:State\s+(?:High\s+|Special\s+|Secondary\s+|Community\s+)?(?:School|College)|Special\s+School|Secondary\s+College"
    r"|Environmental\s+Education\s+Centre)"
    r"(?:\s*-?\s*\([A-Z][A-Za-z ]+\))?")
YEARS = re.compile(
    r'(?:Year\s*)?(?P<a>Prep|P|\d{1,2})(?:\s*(?:-|–|to)\s*(?:Year\s*)?(?P<b>\d{1,2}))?', re.I)
ROLE_AT_SCHOOL = re.compile(r'(?P<role>[^\-–—()\[\],]{2,80}?)\s+[-–—]\s+(?P<school>.+)')


@lru_cache(maxsize=1)
def terms():
    return json.loads((Path(__file__).resolve().parents[1] / 'data' / 'reviewed_school_terms.json').read_text(encoding='utf-8'))


def year_label(text, target):
    match = YEARS.fullmatch(text.strip())
    # "Year" must be written, or the range must start at Prep: a bare "5" is not a year.
    if not match or not (re.match(r'\s*(?:Year|Prep)', text, re.I)):
        return None
    forms = terms()['years'][target]
    a, b = match['a'], match['b']
    if a.casefold() in ('prep', 'p'):
        return forms['prep_range'].format(b=b) if b else forms['prep']
    if b:
        return forms['range'].format(a=a, b=b) if int(a) < int(b) else None
    return forms['one'].format(n=a)


def school_name(text):
    text = ' '.join(text.split())
    return text if SCHOOL.fullmatch(text) else None


def teacher_school_title(field, target):
    if field.kind != 'title' or target == 'en' or target not in terms()['years']:
        return None
    match = TEACHER.fullmatch(' '.join(field.text.split()))
    if not match:
        return None
    parts = [part.strip() for part in match['rest'].split(',')]
    if len(parts) < 2:
        return None
    level = terms()['levels'].get(re.sub(r'\s*/\s*', '/', parts[0]).casefold())
    school = school_name(parts[-1])
    if not school:
        return None
    # "Teacher - Multiple Opportunities, X State High School": no level, a known part first.
    rendered = [level[target] if level else terms()['teacher'][target]]
    for part in parts[0 if level is None else 1:-1]:
        known = terms()['parts'].get(part.replace('&', 'and').casefold())
        value = known[target] if known else year_label(part, target)
        if value is None:
            return None
        rendered.append(value)
    return ' – '.join(rendered + [school])


def role_at_school_title(field, target):
    """A reviewed role followed by a school name: "Cleaner - Thornton State School"."""
    from utils.translation_text import occupation_title
    if field.kind != 'title' or target == 'en':
        return None
    match = ROLE_AT_SCHOOL.fullmatch(' '.join(field.text.split()))
    if not match or not (school := school_name(match['school'])):
        return None
    role = occupation_title(field._replace(text=match['role']), target)
    if not role or role.casefold() == match['role'].casefold():
        return None
    return role + ' – ' + school




# A short capitals code after a reviewed role: "(HLTA)", "(OA)", or a US pay plan and
# grade such as "NF-02" or "NA-06". The code is kept as written; nothing else may follow.
ROLE_WITH_CODE = re.compile(
    r'(?P<role>[^()\[\]]{2,80}?)\s*(?P<code>\((?:[A-Z0-9]{1,5}(?:[/&-][A-Z0-9]{1,5})?)\)|(?<=\s)[A-Z]{2}-\d{2}(?:/\d{2})?)')


def role_with_code_title(field, target):
    from utils.translation_text import occupation_title
    if field.kind != 'title' or target == 'en':
        return None
    match = ROLE_WITH_CODE.fullmatch(' '.join(field.text.split()))
    if not match:
        return None
    role = occupation_title(field._replace(text=match['role'].strip()), target)
    if not role or role.casefold() == match['role'].strip().casefold():
        return None
    return role + ' ' + match['code']


def school_title(field, target):
    return (teacher_school_title(field, target) or role_at_school_title(field, target)
            or role_with_code_title(field, target))
