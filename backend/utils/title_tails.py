"""Show a reviewed role with the rest of the title left as published.

"Registered Nurse - Operating Room" has reviewed wording for "Registered
Nurse" but not for the whole title. The role is shown in the reader's
language and the tail keeps the publisher's wording, marked as original.
The split is refused where the tail could change what the job is: a
level word (manager, director, Leitung, ...), a second occupation, or a
role word whose reviewed sense does not hold across employers.
"""
import re

SEPARATOR = re.compile(r'\s+[-–—|]\s+|\s+\(|(?<=[\u3000-\u9fff\uff00-\uffef])[(（]|,\s+|\s+/\s+|:\s+')
GENDER = re.compile(r'\s*\((?:[mwdfžxhv]|div)(?:\s*[/+,]\s*(?:[mwdfžxhv]|div))+\)', re.I)
LEVEL = re.compile(
    r'(?:\b(?:manager|management|director|directeur|lead|leader|head|chief|supervis\w*|superintendent|'
    r'coordinator|chef|ansvarig|\w*ledare|\w*leder|teamleider|manažer|principal|deputy|assistant|vedouc\w*)\b)'
    r'|leitung|leiter|主任|組長|經理|課長|部長', re.I)
SECOND_JOB = re.compile(r'\b(?:pracovník|pracovnice|worker|officer|technician|specialist|assistent\w*|'
                        r'mitarbeiter\w*|referent\w*|sachbearbeit\w*)\b', re.I)
# Employment conditions belong to the reviewed conditions path
# (utils.employment_terms); a tail that states or negates one stays whole.
CONDITION = re.compile(
    r'\b(?:permanent|temporary|part[- ]?time|full[- ]?time|fixed[- ]?term|term[- ]?time|maternity|paternity|'
    r'parental|cover|hours?|fte|contract|seasonal|not|must|befristet|unbefristet|teilzeit|vollzeit|'
    r'vikariat|tillsvidare|deltid|heltid|visstid|tijdelijk|vast|parttime|fulltime|zkráceným|úvazek|'
    r'dobu\s+určitou|dobu\s+neurčitou)\b|兼職|正職|全職|時薪|月薪|約聘|臨時', re.I)
# Reviewed senses that are wrong for many employers using the same word.
AMBIGUOUS_ROLES = ('prüfer', 'administrator', 'ošetřovatel')
# "Enseignant (e) de Piano": a spaced feminine ending belongs to the role,
# and what follows it is the role's own specialty, not a separate tail.
WORD_ENDING = re.compile(r'\((?:e|ne|le|se|ère|euse|rice|trice|ka|in|innen)\)', re.I)


def tail_is_safe(tail):
    if LEVEL.search(tail) or CONDITION.search(tail):
        return False
    return not (SECOND_JOB.search(tail) and not tail.lstrip().startswith(('(', '（')))


def role_with_original_tail(field, target, lookup):
    """Return (display, (start, end)) with the tail's range, or None.

    lookup(role_field) gives reviewed wording for the role alone.
    """
    if field.kind != 'title' or target == field.language:
        return None
    from utils.phrase_titles import phrase_head
    if head := phrase_head(field, target):
        value, tail = head
        if not tail:
            return None
        display = f'{value} · {tail}'
        start = len(value) + len(' · ')
        return display, (start, start + len(tail))
    text = field.text
    cuts = sorted((m.start() for m in SEPARATOR.finditer(text) if m.start() > 0), reverse=True)
    for cut in cuts:
        role, tail = text[:cut].strip(), text[cut:].lstrip()
        if len(role) < 3 or not tail.strip(' -–—|,:/') or role.casefold().startswith(AMBIGUOUS_ROLES):
            continue
        if WORD_ENDING.match(tail):
            continue
        if not tail_is_safe(tail):
            continue
        value = lookup(field._replace(text=role)) or lookup(field._replace(text=GENDER.sub('', role).strip()))
        if not value or value.casefold() == role.casefold():
            continue
        tail = tail.lstrip(' -–—|,:/') if not tail.startswith(('(', '（')) else tail
        display = f'{value} · {tail}'
        start = len(value) + len(' · ')
        return display, (start, start + len(tail))
    return None
