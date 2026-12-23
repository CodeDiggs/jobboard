"""A reviewed role followed by a reviewed specialty, in brackets or after a dash.

USAJOBS writes "Medical Support Assistant (Office Automation)" and "Physician - Primary
Care"; UK schools write "Teaching Assistant - EYFS". Both the role and the specialty
must be reviewed. Anything else returns None, so the original title is shown.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

QUALIFIED = re.compile(r'(?P<role>[^()\[\]–—-]{2,80}?)\s*(?:\((?P<paren>[^()]{2,60})\)|\s[-–—]\s(?P<dash>[^()\[\]–—-]{2,60}))')


def key(text):
    return ' '.join(text.casefold().replace('-', ' ').split())


@lru_cache(maxsize=1)
def qualifiers():
    entries = json.loads((Path(__file__).resolve().parents[1] / 'data' / 'reviewed_title_qualifiers.json').read_text(encoding='utf-8'))
    return {key(name): value for name, value in entries.items() if not name.startswith('_')}


def qualified_role_title(field, target):
    from utils.translation_text import occupation_title
    if field.kind != 'title' or target == 'en':
        return None
    match = QUALIFIED.fullmatch(' '.join(field.text.split()))
    if not match:
        return None
    raw = match['paren'] or match['dash']
    entry = qualifiers().get(key(raw))
    if entry is None:
        return None
    detail = raw if entry.get('keep') else entry.get(target)
    role = occupation_title(field._replace(text=match['role'].strip()), target)
    if not detail or not role or role.casefold() == match['role'].strip().casefold():
        return None
    if match['paren']:
        return f'{role}（{detail}）' if target in ('ja', 'zh-Hans', 'zh-Hant') and not entry.get('keep') else f'{role} ({detail})'
    return f'{role} · {detail}'
