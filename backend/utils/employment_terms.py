"""Read job levels and employment conditions only where the publisher separates them from the role."""
import re
from dataclasses import dataclass
from functools import lru_cache
from unicodedata import normalize

from utils.site_language import ui_text
from utils.swedish_schedules import swedish_schedule

# Each spelling has a meaning in a job title or a labelled employment field.
# Most notably, maternity leave itself is a benefit, not a vacancy covering someone else's leave.
TERMS = {
    "Full-time": {"en": ("full time",), "fr": ("temps plein", "à temps plein"), "sv": ("heltid",),
                  "de": ("Vollzeit",), "cs": ("plný úvazek", "na plný úvazek"),
                  "es": ("jornada completa", "a jornada completa"), "nl": ("voltijd",)},
    "Part-time": {"en": ("part time",), "fr": ("temps partiel", "à temps partiel"), "sv": ("deltid",),
                  "de": ("Teilzeit",), "cs": ("částečný úvazek", "zkrácený úvazek"),
                  "es": ("jornada parcial", "a tiempo parcial"), "nl": ("deeltijd",)},
    "Permanent": {"en": ("permanent", "permanent contract"), "fr": ("contrat à durée indéterminée",),
                  "sv": ("tillsvidareanställning", "fast anställning", "tillsvidare"),
                  "de": ("unbefristet",), "es": ("contrato indefinido",)},
    "Fixed-term contract": {"en": ("fixed term", "fixed term contract", "fixed term appointment"),
                            "fr": ("contrat à durée déterminée",),
                            "sv": ("visstidsanställning", "tidsbegränsad anställning"),
                            "de": ("befristet",), "es": ("contrato de duración determinada",)},
    "Temporary": {"en": ("temporary", "temporary contract"), "fr": ("contrat temporaire",),
                  "es": ("contrato temporal",)},
    "Temporary cover": {"sv": ("vikariat",), "en": ("temporary cover",)},
    "Maternity cover": {"en": ("maternity cover", "maternity leave cover"),
                        "fr": ("remplacement de congé maternité", "remplacement pour congé maternité")},
}
# On this Dutch government's vacancy feed, these *standalone parenthetical*
# labels identify a language version of the posting, not a citizenship,
# proficiency requirement or person's surname. Never interpret them on an
# unrelated publisher, inside a longer name, or as an unlabelled title suffix.
DUTCH_POSTING_SOURCES = {"werkennl", "werkencw", "werkensx"}
POSTING_LANGUAGE = {"engels": "English-language version", "nederlands": "Dutch-language version"}
SCHEDULE = {"Full-time", "Part-time"}
DURATION = {"Permanent", "Fixed-term contract", "Temporary", "Temporary cover"}
LABELS = {
    "contract type": ("Contract type: {value}", "en"), "employment type": ("Contract type: {value}", "en"),
    "anställningsform": ("Contract type: {value}", "sv"), "type de contrat": ("Contract type: {value}", "fr"),
    "vertragsart": ("Contract type: {value}", "de"), "tipo de contrato": ("Contract type: {value}", "es"),
    "working pattern": ("Working pattern: {value}", "en"), "work schedule": ("Working pattern: {value}", "en"),
    "omfattning": ("Working pattern: {value}", "sv"), "arbetstid": ("Working pattern: {value}", "sv"),
    "tjänstgöringsgrad": ("Working pattern: {value}", "sv"), "temps de travail": ("Working pattern: {value}", "fr"),
    "arbeitszeit": ("Working pattern: {value}", "de"), "jornada laboral": ("Working pattern: {value}", "es"),
}
HYPHENS = str.maketrans({"-": " ", "‐": " ", "‑": " "})


def key(text):
    return " ".join(normalize("NFC", text).casefold().translate(HYPHENS).split())


SPELLINGS = {key(alias): (message, language) for message, languages in TERMS.items()
             for language, aliases in languages.items() for alias in aliases}
TERM_PATTERN = "|".join(r"[\s‐‑-]+".join(re.escape(word) for word in alias.split())
                        for alias in sorted(SPELLINGS, key=len, reverse=True))
MARKER = rf"(?:{TERM_PATTERN}|level\s+[1-9][0-9]?)"
SEPARATOR = r"(?:\s*[,·:–—]\s*|\s+-\s*|\s*-\s+|\s+)"
PREFIX = re.compile(rf"^(?P<term>{MARKER})(?P<sep>{SEPARATOR})", re.I)
SUFFIX = re.compile(rf"(?P<sep>{SEPARATOR})(?P<term>{MARKER})$", re.I)
PARENTHESES = re.compile(r"\(([^()]*)\)$")
PERCENT = re.compile(r"[0-9]{1,3}(?:[.,][0-9]+)?\s?%")
LEVEL = re.compile(r"level ([1-9][0-9]?)")
UK_SUPPORT_ROLE = re.compile(r"(?:(?:senior|higher level|SEND|SEN|classroom|early years) )?(?:teaching|learning support) assistants?", re.I)
# Leave alternatives, negations and conditions attached to their original phrase.
CONNECTOR = r"(?:and|or|not|no|non|without|except|possibly|initially|to|for|with|covering|et|ou|pas|sans|och|eller|inte|ej|und|oder|nicht|kein|y|o|sin)"
DANGLING = re.compile(rf"(?:^(?:{CONNECTOR}\b|[/&+–—,])|(?:\b{CONNECTOR}|[/&+–—,])$)", re.I)
TITLE_TAGS = re.compile(r'(?:\s*\(\s*(?:zamk|modk|dpp|dpč|hpp|ičo|osvč|[mfwžhdx](?:\s*[/+]\s*[mfwžhdx]){1,2})\s*\))+\s*$', re.I)


def compatible(messages):
    if len(messages) != len(set(messages)):
        return False
    return len(SCHEDULE.intersection(messages)) <= 1 and len(DURATION.intersection(messages)) <= 1


def employment_line(text, target):
    if value := swedish_schedule(text, target):
        return value
    label, colon, raw = text.partition(":")
    heading = LABELS.get(label.strip().casefold()) if colon else None
    if not heading:
        return None
    value = raw.strip().removesuffix(".")
    if "\n" in value or "\r" in value:
        return None
    working_pattern = heading[0] == "Working pattern: {value}"
    swedish_contract = label.strip().casefold() == "anställningsform"
    allowed = SCHEDULE if working_pattern else DURATION | {"Maternity cover"}
    if swedish_contract:
        allowed |= SCHEDULE
        # Swedish publishers combine contract duration, workload and percentage.
        value = re.sub(r"\b((?:hel|del)tid)\s+(?=\d{1,3}(?:[.,]\d+)?\s?%)", r"\1, ", value, flags=re.I)
        value = re.sub(r"\s+på\s+(?=(?:hel|del)tid\b)", ", ", value, flags=re.I)
    rendered, messages, languages = [], [], {heading[1]}
    has_percentage = False
    for part in re.split(r"(?<!\d),|,(?!\d)", value):
        part = part.strip()
        term = SPELLINGS.get(key(part))
        # CDD and CDI are unambiguous in this labelled French contract field.
        # Do not treat these acronyms as job-title markers or generic words.
        if heading == ("Contract type: {value}", "fr"):
            term = {"cdd": ("Fixed-term contract", "fr"), "cdi": ("Permanent", "fr")}.get(key(part), term)
        if term:
            message, language = term
            if message not in allowed:
                return None
            messages.append(message)
            languages.add(language)
            rendered.append(ui_text(target, "Fixed-term" if message == "Fixed-term contract" else message))
        elif (working_pattern or swedish_contract) and not has_percentage and PERCENT.fullmatch(part):
            has_percentage = True
            rendered.append(part)
        else:
            return None
    if not compatible(messages):
        return None
    if languages == {target}:
        return text
    return ui_text(target, heading[0], value=" · ".join(rendered))


@dataclass(frozen=True)
class QualifiedTitle:
    role: str
    role_start: int
    level: str | None
    messages: tuple[str, ...]
    source_languages: frozenset[str]
    suffix: str
    separated: bool

    def render(self, original, role, target):
        if role == self.role and self.source_languages == {target}:
            return original
        title = ui_text(target, "{role} (level {level})", role=role, level=self.level) if self.level else role
        return " · ".join([title, *(ui_text(target, message) for message in self.messages)]) + self.suffix


@lru_cache(maxsize=4096)
def qualified_title(text, source):
    if len(text) > 350:
        return None
    tag = TITLE_TAGS.search(text)
    role, suffix = (text[:tag.start()].strip(), tag[0]) if tag else (text.strip(), "")
    role_start = len(text) - len(text.lstrip())
    if source == "dfevacancies" and (ref := re.search(r"\s*\([0-9]{4,8}\)$", role)):
        suffix = ref[0] + suffix
        role = role[:ref.start()].rstrip()
    before, after = [], []
    separated = True
    while role:
        group = PARENTHESES.search(role)
        if group:
            forms = [key(part) for part in group[1].split(",")]
            language_marker = (source in DUTCH_POSTING_SOURCES and len(forms) == 1
                               and forms[0] in POSTING_LANGUAGE)
            if language_marker or all(form in SPELLINGS or LEVEL.fullmatch(form) for form in forms):
                after = forms + after
                role = role[:group.start()].rstrip()
                continue
        tail = SUFFIX.search(role)
        if tail and (tail["sep"].strip() or key(tail["term"]) not in {"permanent", "temporary"}):
            after.insert(0, key(tail["term"]))
            separated = separated and bool(tail["sep"].strip())
            role = role[:tail.start()].rstrip()
            continue
        head = PREFIX.match(role)
        # Permanent Secretary and Temporary Works Engineer are occupations in their own right.
        if not head or (not head["sep"].strip() and key(head["term"]) in {"permanent", "temporary", "maternity cover"}):
            break
        before.append(key(head["term"]))
        separated = separated and bool(head["sep"].strip())
        remainder = role[head.end():]
        role = remainder.lstrip()
        role_start += head.end() + len(remainder) - len(role)
    forms = before + after
    if not forms or not role or DANGLING.search(role) or role.endswith("-") or role.startswith("-"):
        return None
    messages, languages, level = [], set(), None
    posting_language = None
    for form in forms:
        if form in POSTING_LANGUAGE:
            if source not in DUTCH_POSTING_SOURCES or posting_language:
                return None
            posting_language = POSTING_LANGUAGE[form]
            messages.append(posting_language)
            languages.add("nl")
        elif match := LEVEL.fullmatch(form):
            if level or source != "dfevacancies" or not UK_SUPPORT_ROLE.fullmatch(role):
                return None
            level = match[1]
            languages.add("en")
        else:
            message, language = SPELLINGS[form]
            messages.append(message)
            languages.add(language)
    if not compatible(messages):
        return None
    return QualifiedTitle(role, role_start, level, tuple(messages), frozenset(languages), suffix, separated)
