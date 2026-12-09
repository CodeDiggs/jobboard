"""Protect publisher facts and supply grammatical employment terms before machine translation."""
import re
from dataclasses import dataclass
from datetime import date
from unicodedata import category, name

from babel.dates import format_date, format_skeleton, get_month_names

from utils.site_language import formatting_locale, ui_text
from utils.municipal_translation import clarify_workplace_senses
from utils.specialist_terms import employment_method_spans
from utils.swedish_assignments import COUNTY_NAMES, clinical_social_work
from utils.translation_text import BARE_WEB_PATH, REVIEWED_TERMS as TERMS, SWEDISH_TEACHER, TEACHER_SUBJECTS, TECHNICAL_CODE, fact_matches
from utils.translation_work_terms import EMPLOYEE_NUMBER, PSYCHOSOCIAL_TERMS, VIDEO, employment_spans

MONTHS = {v.casefold(): k for k, v in get_month_names("wide", locale="sv").items()}
MONTH = "|".join(map(re.escape, MONTHS))
WORKLOAD = re.compile(r"\b(?:tjänsten|anställningen|arbetstiden)\s+(?:motsvarar|omfattar|är på)\s+"
                      r"(?P<percent>\d{1,3}(?:[.,]\d+)?(?:\s*[-–]\s*\d{1,3}(?:[.,]\d+)?)?\s?%)"
                      r"(?:\s+av\s+(?:en\s+)?heltid)?(?=\s*[.!?;]|\s*$)", re.I)
START = re.compile(r"\b(?:tillträde|anställningsstart|startdatum)\s+(?:sker\s+)?enligt överenskommelse\b", re.I)
COVER = re.compile(r"\b(?:tjänsten|anställningen) är (?:en|ett) vikariat\b(?: under (?P<year>(?:19|20)\d\d)\b)?", re.I)
END = re.compile(rf"\b(?:(?P<assignment>uppdraget (?:löper|pågår)) )?(?:prel\.|preliminärt)\s+(?:fram\s+)?till\s+(?P<month>{MONTH})\s+(?P<year>(?:19|20)\d\d)\b", re.I)
EXTENT = re.compile(r"\bomfattningen är (?:cirka|ca\.?) (?P<percent>\d{1,3}(?:[.,]\d+)?\s?%)", re.I)
JOB_SCOPE = re.compile(r"\b(?:uppdraget|tjänsten|anställningen|arbetstiden)\b[^.!?]{0,160}$", re.I)
PLACE_LABEL = re.compile(r"(?i:placeringsort|stationeringsort):\s*(?P<place>[A-ZÅÄÖÉ][\w’'-]*(?:[ -][A-ZÅÄÖÉ][\w’'-]*){0,3})(?P<stop>[.!]?)$")
SUBJECT_END = r"\b(?!\s+(?:som andraspråk|skolor|kommuner|företag|organisationer|gymnasieskolor)\b)"
TEACHER = re.compile(r"\b(?:(?P<hiring>vi söker (?:dig som är|en) legitimerad) )?(?:" + SWEDISH_TEACHER.pattern + ")" + SUBJECT_END, re.I)
SUBJECTS = "|".join(TEACHER_SUBJECTS)
TEACHING_QUALIFICATION = re.compile(rf"\b(?:(?P<you>du är) )?gymnasielärare med ämnesbehörighet (?:inom|i) (?P<subject>{SUBJECTS}){SUBJECT_END}", re.I)
TEACH_ACTION = re.compile(rf"(?P<bullet>[-–•]\s*)?undervisa i (?P<subject>{SUBJECTS})(?P<stop>[.!]?)$", re.I)

# Disambiguate common job-ad senses in the *source language*. Both neural
# providers still translate the full surrounding sentence with its normal syntax.
MOTIVATION = re.compile(r"(\bengagemang (?:och|samt) )driv\b", re.I)
ADVANTAGE = re.compile(r"(\b(?:är det|det är|ses som|räknas som) )en merit\b", re.I)
ASPIRATION = re.compile(r"(\b(?:skapa|erbjuda) (?:en|ett) )([\w-]*(?:skola|utbildning|arbetsplats)) utöver det vanliga\b", re.I)
SV_APPLICATION = re.compile(r"\b(din|er) ansökan(?=[.,!?]|$| (?:har|nått|når|kommit)\b)", re.I)
SV_APPLICATIONS = re.compile(r"\bansökningar(?= (?:via|per) e-post\b)", re.I)
SV_RECRUITMENT = re.compile(r"\b(?:rekryter\w*|jobbansök\w*|jobbspecifik\w*|jobbannons\w*)\b", re.I)
EN_APPLICATION = re.compile(r"\byour (?:job |employment )?application(?=[.,!?]|$)", re.I)
EN_RECRUITMENT = re.compile(r"\b(?:recruitment|job application|employment application|job vacancy)\b", re.I)
UPPER_SCHOOL = re.compile(r"\bgymnasie(?:lärare|skol\w*|elev\w*)\b", re.I)
INDUSTRY = re.compile(r"\b(?:HSE(?:&S)?|(?i:processindustri\w*|produktionsanläggning\w*|tillverkningsindustri\w*))\b")
DIGITAL = re.compile(r"\b(?:webb\w*|e-handel\w*)\b", re.I)
SCHOOL_PUPIL = re.compile(r"\belev(?:erna|er|en)?\b", re.I)
OTHER_EDUCATION = re.compile(r"\b(?:universitet|högskol|grundskol|vuxenutbildn)\w*", re.I)
SOCIAL_SERVICES = re.compile(r"\b(?:socialsekreterare|individ- och familjeomsorg\w*|IFO:s vuxenmottagning)\b", re.I)
CLINICAL = re.compile(r"\b(?:barnsjukvård|vårdavdelning\w*|legitimerad dietist|rehabkliniken)\b", re.I)
COUNTY_RESIDENTS = re.compile(r"\bskapa livskvalitet för (" + '|'.join(map(re.escape, COUNTY_NAMES.values())) +
                              r")s invånare och växtkraft för (länet|regionen|kommunen)\b", re.I)
REGIONAL_GROWTH = re.compile(r"\bväxtkraft för (länet|regionen|kommunen)\b", re.I)
RESIDENTS_PLACE = re.compile(r"\binvånarna i (" + '|'.join(map(re.escape, COUNTY_NAMES.values())) + r")\b")
LOCAL_DEVELOPMENT = re.compile(r"förbättra livskvaliteten för invånarna i (" + '|'.join(map(re.escape, COUNTY_NAMES.values())) +
                               r") och skapa goda möjligheter för (länet|regionen|kommunen) att utvecklas\b")
DOMAIN_TERMS = {
    'clinical': ((re.compile(r'\bvårdavdelning(?:en|ar|arna)?\b', re.I), 'hospital inpatient ward'),),
    'social_services': (
        (re.compile(r'\bvuxenmottagning(?:en|sgruppen)?\b', re.I), 'adult social services intake'),
        (re.compile(r'\blönetillägg(?:et)?\b', re.I), 'pay supplement'),
    ),
}
VI_DOMAIN_TERMS = {
    'clinical': (
        (re.compile(r'\bdeltagande (?:på|i) ronder\b', re.I), 'tham gia đi buồng cùng ê-kíp điều trị'),
        (re.compile(r'\bnutritionsutredning\b', re.I), 'đánh giá tình trạng dinh dưỡng'),
    ),
    'social_services': (
        (re.compile(r'\bmyndighetsutövning\b', re.I), 'thực thi thẩm quyền hành chính'),
        (re.compile(r'\bsocialsekreterare\b', re.I), 'nhân viên công tác xã hội phụ trách hồ sơ'),
    ),
}

SWEDISH_METHOD_CONTEXT = re.compile(r'\b(?:kunskap om|erfarenhet av|metoder som)\b', re.I)


def source_domain(text):
    if UPPER_SCHOOL.search(text):
        return "school"
    if INDUSTRY.search(text):
        return "industry"
    if SOCIAL_SERVICES.search(text):
        return "social_services"
    if CLINICAL.search(text) or clinical_social_work(text):
        return "clinical"
    return ""


def contextual_source(text, target, domain, kind):
    if kind == "description":
        # Separate the employer's staff count from the number of occupations.
        # Each qualifier stays with its original quantity through a translation pivot.
        text = re.sub(rf"(?:^|(?<=[.!?])(?P<space>\s+))som största arbetsgivare med (?P<over>över )?(?P<count>{EMPLOYEE_NUMBER}) "
                      r"(?:medarbetare|anställda) i (?P<roles>[0-9]{1,5}) olika yrkesroller, erbjuder vi\b",
                      lambda m: f"{m['space'] or ''}Vi är den största arbetsgivaren. Vi har {m['over'] or ''}{m['count']} anställda. "
                                f"Personalen arbetar i {m['roles']} olika yrken. Vi erbjuder", text, flags=re.I)
        text = re.sub(r'\bdina arbetsuppgifter innefattar psykosocialt behandlingsarbete bestående av\b',
                      'Du arbetar med psykosocialt behandlingsarbete genom', text, flags=re.I)
        if target in ('zh-Hans', 'zh-Hant'):
            text = PSYCHOSOCIAL_TERMS['crisis counseling and supportive counseling'].sub('krissamtal och stödjande samtal', text)
            text = PSYCHOSOCIAL_TERMS['other healthcare providers'].sub('andra organisationer som tillhandahåller hälso- och sjukvård', text)
        text = COUNTY_RESIDENTS.sub(r"förbättra livskvaliteten för invånarna i \1 och skapa goda möjligheter för \2 att utvecklas", text)
        text = REGIONAL_GROWTH.sub(r"goda möjligheter för \1 att utvecklas", text)
        # An explicit headcount is the subject of these clauses. Keeping it in its own
        # sentence prevents a pivot model from dropping it or attaching it to a group name.
        text = re.sub(r"\bI (Region [A-ZÅÄÖ][\w-]*(?: [A-ZÅÄÖ][\w-]*){0,2}) är vi "
                      r"(\d+(?:[ \u00a0\u202f]\d{3})*) (medarbetare|anställda) som (ansvarar för|arbetar med)\b",
                      r"\1 har \2 \3. Vi \4", text)
        text = re.sub(r"\b(\d+ medarbetare) uppdelade i ([\w]+) grupper, (?=[\w-]+(?:gruppen|ningen)\b)",
                      r"\1. Medarbetarna är indelade i \2 grupper. Grupperna är ", text, flags=re.I)
        if domain == 'social_services' and target not in ('ja', 'vi'):
            text = re.sub(r'\bvuxenmottagningsgruppen\b', 'socialtjänstens mottagningsgrupp för vuxna', text, flags=re.I)
            text = re.sub(r'\bvuxenmottagning(?:en)?\b', 'socialtjänstens mottagning för vuxna', text, flags=re.I)
            text = re.sub(r'\blönetillägg(?:et)?\b', 'extra ersättning utöver grundlönen', text, flags=re.I)
        if domain == 'clinical' and target not in ('ja', 'vi'):
            text = re.sub(r'\bvårdavdelning(?:en)?\b', 'avdelning för inneliggande patienter på sjukhuset', text, flags=re.I)
    text = MOTIVATION.sub(r"\1motivation", text)
    text = ADVANTAGE.sub(r"\1en fördel", text)
    text = re.sub(r'\bär meriterande\b', 'är en fördel', text, flags=re.I)
    text = re.sub(r'\bmeriterande är (?=(?:minst |tidigare |erfarenhet\b))', 'Det är en fördel att ha ', text, flags=re.I)
    text = re.sub(r"(?i)\b(?:ses|betraktas|räknas) som meriterande\b", "räknas som en fördel", text)
    text = re.sub(r"\bsom sektionschef\b", "i rollen som chef för avdelningen", text, flags=re.I)
    text = re.sub(r"\b(?:det )?kollegiala lärandet\b|\bkollegialt lärande\b",
                  "gemensamt lärande mellan kollegor", text, flags=re.I)
    if kind == "description" and target in ("ja", "zh-Hans", "zh-Hant"):
        text = re.sub(r"\bsektionschef\b", "chef för avdelningen", text, flags=re.I)
    if kind == "description" and target == "ja":
        counts = {"två": "2", "tre": "3", "fyra": "4", "fem": "5", "sex": "6", "sju": "7", "åtta": "8", "nio": "9", "tio": "10"}
        text = re.sub(r"\b(" + "|".join(counts) + r")(?=\s+(?:grupper|verksamheter(?:na)?|dagar|års erfarenhet|ledstjärnor(?:na)?|skolor)\b)",
                      lambda m: counts[m[0].casefold()], text, flags=re.I)
        text = re.sub(r'\ben gång per vecka\b', '1 gång per vecka', text, flags=re.I)
    text = ASPIRATION.sub(r"\1framstående \2", text)
    text = re.sub(r"(?i)\b(ser fram emot) (din|er) ansökan(?=[.!?]|$)", r"\1 att få \2 ansökan om anställning", text)
    if SV_RECRUITMENT.search(text):
        text = SV_APPLICATION.sub(r"\1 ansökan om anställning", text)
        text = SV_APPLICATIONS.sub("ansökningar om anställning", text)
    if target != "en" and EN_RECRUITMENT.search(text):
        text = EN_APPLICATION.sub("your application for employment", text)
    if domain == "industry" and not DIGITAL.search(text):
        text = re.sub(r"\b5S(?=, daglig styrning\b)", "5S-metoden", text)
        text = re.sub(r"\bdriva(?= och utveckla förbättringsarbete\b)", "Leda", text, flags=re.I)
        if re.search(r"\b(?:järnvägsspår|skrot|stålverk|vågstation)\b", text, re.I):
            text = re.sub(r"\bvågsystem\b", "utrustning för vägning", text, flags=re.I)
            text = re.sub(r"\bradiakportal\b", "portal för mätning av radioaktiv strålning", text, flags=re.I)
            text = re.sub(r"\bglödskal\b", "järnoxid från ytan på upphettat stål", text, flags=re.I)
        for pattern, meaning in ((r"\bsiteledningen\b", "ledningen för anläggningen"),
                                 (r"\bsitens\b", "anläggningens"), (r"\bsiten\b", "anläggningen"),
                                 (r"\b(vår|denna) site\b", r"\1 anläggning")):
            text = re.sub(pattern, meaning, text, flags=re.I)
        for suffix, wording in (("teamet", "arbetsgruppen för"), ("team", "arbetsgrupp för"),
                                ("organisationen", "organisationen för"), ("arbete", "arbete med")):
            text = re.sub(r"\b([A-Z]{2,6})-" + suffix + r"\b", wording + r" \1", text)
        text = re.sub(r"(?i)\b(leda, )coacha( och )", r"\1handleda\2", text)
        text = re.sub(r"\bgör dig till en viktig aktör i\b", "ger dig en viktig roll i", text, flags=re.I)
    if domain == "school":
        text = re.sub(r"\bverksamheten når sina mål\b", "skolan når sina mål", text, flags=re.I)
        if target == "vi" and not OTHER_EDUCATION.search(text):
            text = SCHOOL_PUPIL.sub(lambda m: "skol" + m[0].lower(), text)
    return text


INITIAL = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:[-’'][^\W\d_]+)*"
ORGANISATION = re.compile(rf"(?<!\w)(?:{INITIAL}[ \t]+){{1,5}}(?:Gymnasiet|Gymnasium|Universitet|Aktiebolag|AB|GmbH|Ltd|LLC)(?!\w)")
NAMED_CONTACT = re.compile(rf"\b(?i:HR-administratör|HR-specialist|rekryteringschef) (?P<person>{INITIAL}(?: {INITIAL}){{1,3}})\b")
LEADING = re.compile(r"^(?:(?:At|By|From|In|Visit|Hos|Om|På|Till|Vid|Vi|Från|För|En|Ett)\s+)+")
ACRONYM = r"[A-Z]{2,}(?:[&/.-][A-Z]+)*"
ROLE_TITLE = re.compile(rf"(?:(?P<level>Senior|Junior) )?(?P<code>{ACRONYM})\s+(?P<role>Manager|Engineer|Analyst|Coordinator|Director|Specialist|Technician|Officer)")
TOKEN = re.compile(r"XQZ[0-9]+", re.I)
BOUNDED_TOKEN = re.compile(r"(?<![A-Za-z0-9_])XQZ[0-9]+(?![A-Za-z0-9_])")
BYTE_RUN = re.compile(r"(?:<0x[0-9A-Fa-f]{2}>)+")
HAN_LETTERS = ("CJK UNIFIED IDEOGRAPH",)
TARGET_SCRIPTS = {"ja": ("HIRAGANA", "KATAKANA", *HAN_LETTERS), "zh-Hans": HAN_LETTERS, "zh-Hant": HAN_LETTERS}


def decode_model_bytes(value, source, target=None):
    """Decode valid SentencePiece UTF-8 for copied text or letters of the target script."""
    if "<0x" not in value:
        return value
    if "<0x" in source:
        return None

    def decoded(match):
        raw = bytes(int(digits, 16) for digits in re.findall(r"<0x([\da-fA-F]{2})>", match[0]))
        chars = raw.decode("utf-8")
        scripts = TARGET_SCRIPTS.get(target, ("LATIN",))
        target_letters = target and all(not ch.isascii() and category(ch).startswith("L") and
                                        name(ch, "").startswith(scripts) for ch in chars)
        if not chars.isprintable() or (chars not in source and not target_letters):
            raise ValueError
        return chars

    try:
        value = BYTE_RUN.sub(decoded, value)
    except (UnicodeError, ValueError):
        return None
    return None if "<0x" in value else value


@dataclass(frozen=True)
class ConstrainedText:
    text: str
    replacements: tuple
    language: str
    literal_slots: tuple

    def restore(self, value):
        # A dropped, duplicated, invented or reordered marker invalidates this candidate.
        expected = [f"XQZ{i}" for i in range(len(self.replacements))]
        if TOKEN.findall(value) != expected or BOUNDED_TOKEN.findall(value) != expected:
            return None
        if not self.entirely_known and not re.search(r"[^\W\d_]", TOKEN.sub("", value)):
            return None
        return TOKEN.sub(lambda m: self.replacements[int(m[0][3:])], value)

    @property
    def entirely_known(self):
        return not re.search(r"\w", TOKEN.sub("", self.text))


def constrained_text(field, target):
    if field.kind not in ("title", "description") or TOKEN.search(field.text):
        return None
    domain = field.domain or source_domain(field.text)
    text = contextual_source(field.text, target, domain, field.kind)
    if field.source == 'platsbanken' and field.kind == 'description':
        text = clarify_workplace_senses(text)
    spans = []
    language = field.language
    if field.kind == 'description' and any(pattern.search(field.text) for pattern in PSYCHOSOCIAL_TERMS.values()):
        language = 'sv'

    def add(match, replacement, hint=""):
        nonlocal language
        spans.append((match.start(), match.end(), replacement))
        if hint:
            language = hint

    if target in ('vi', 'ja') and field.kind == 'description':
        for pattern, message in DOMAIN_TERMS.get(domain, ()):
            for match in pattern.finditer(text):
                value = ui_text(target, message)
                if match.start() == 0:
                    value = value[:1].upper() + value[1:]
                add(match, value, 'sv')
    if target == 'vi' and field.kind == 'description':
        for match in re.finditer(r'(?<=som )cnc-operatör(?:er)?(?= arbetar (?:du|ni|man)\b)', text, re.I):
            add(match, 'nhân viên vận hành máy CNC', 'sv')
        for match, wording in employment_method_spans(text):
            add(match, wording, 'sv' if SWEDISH_METHOD_CONTEXT.search(text) else '')
        if domain == 'clinical':
            for match in re.finditer(r'\bkurator\b', text, re.I):
                add(match, 'nhân viên công tác xã hội y tế', 'sv')
        for pattern, meaning in VI_DOMAIN_TERMS.get(domain, ()):
            for match in pattern.finditer(text):
                value = meaning[:1].upper() + meaning[1:] if match.start() == 0 else meaning
                add(match, value, 'sv')

    if field.kind == "description" and (heading := re.fullmatch(r"(?i:kontakt|contact|contacto)([:：]?)", text)):
        punctuation = ("：" if target in ("ja", "zh-Hans", "zh-Hant") else " :" if target == "fr" else ":") if heading[1] else ""
        add(heading, TERMS["contact_heading"][target] + punctuation)
    for match, wording in employment_spans(text, field.kind, target, TERMS):
        add(match, wording, "sv")
    if field.kind == "description" and (video := VIDEO.search(text)):
        wording = TERMS["company_video"][target].format(company=video["company"])
        spans.append((video.start("company"), video.end(), wording))

    for regex, key in ((WORKLOAD, "workload"), (START, "start_by_agreement"), (COVER, "cover_position"),
                       (END, "expected_until"), (EXTENT, "approximate_workload")):
        for m in regex.finditer(text):
            if key == "approximate_workload" and not JOB_SCOPE.search(text[:m.start()]):
                continue
            values = m.groupdict()
            term = key
            if key == "expected_until":
                month = date(int(m["year"]), MONTHS[m["month"].casefold()], 1)
                # Czech "do" takes the genitive month. Other locales choose their
                # own month/year order, including numeric months in East Asia.
                stamp = (format_date(month, "MMMM y", locale="cs") if target == "cs"
                         else format_skeleton("yMMMM", month, locale=formatting_locale(target)))
                values = {"date": stamp}
                if m["assignment"]:
                    term = "assignment_until"
            elif key == "cover_position" and m["year"]:
                term = "cover_during_year"
            add(m, TERMS[term][target].format(**values), "sv")
    for m in TEACHER.finditer(text):
        subject = ui_text(target, TEACHER_SUBJECTS[m["subject"].casefold()])
        role = (TERMS["seeking_licensed_teacher"][target].format(subject=subject) if m["hiring"]
                else ui_text(target, "Upper-secondary teacher of {subject}", subject=subject))
        if not m["hiring"] and m.start() and target not in ("de", "ja", "zh-Hans", "zh-Hant"):
            role = role[:1].lower() + role[1:]
        add(m, role, "sv")
    if m := PLACE_LABEL.fullmatch(text):
        add(m, ui_text(target, "Workplace: {place}", place=m["place"]) + m["stop"], "sv")
    for m in TEACHING_QUALIFICATION.finditer(text):
        subject = ui_text(target, TEACHER_SUBJECTS[m["subject"].casefold()])
        label = TERMS["teaching_qualification"][target].format(subject=subject)
        if m["you"]:
            label = TERMS["you_are"][target].format(role=label)
        add(m, label, "sv")
    if m := TEACH_ACTION.fullmatch(text):
        subject = ui_text(target, TEACHER_SUBJECTS[m["subject"].casefold()])
        label = TERMS["teach_subject"][target].format(subject=subject)
        add(m, ((m["bullet"].rstrip() + " ") if m["bullet"] else "") + label + m["stop"], "sv")
    if field.kind == "title" and (role := ROLE_TITLE.fullmatch(text)):
        role_term = "role_" + role["role"].lower()
        if not role["level"] and role_term in TERMS:
            add(role, TERMS[role_term][target].format(code=role["code"]))
        else:
            spans.append((*role.span("code"), role["code"]))
        language = "en"
    for m in ORGANISATION.finditer(text):
        name = LEADING.sub("", m[0])
        if " " in name:
            spans.append((m.end() - len(name), m.end(), name))
    for m in NAMED_CONTACT.finditer(text):
        spans.append((*m.span("person"), m["person"]))
    if target == 'vi' and field.kind == 'description':
        for match in LOCAL_DEVELOPMENT.finditer(text):
            residents = 'hạt ' + match[1] if match[2] == 'länet' else match[1]
            area = {'länet': 'địa phương', 'regionen': 'vùng', 'kommunen': 'địa phương'}[match[2]]
            add(match, f'nâng cao chất lượng cuộc sống của người dân {residents} và thúc đẩy sự phát triển của {area}', 'sv')
    if field.kind == 'description':
        for match in RESIDENTS_PLACE.finditer(text):
            spans.append((*match.span(1), match[1]))
    # Protect the whole contact token through every pivot. The surrounding sentence
    # still goes to the model. Azure already protects simple numeric facts as HTML.
    for m in fact_matches(text):
        if "@" in m[0] or "://" in m[0] or m[0].lower().startswith("www.") or BARE_WEB_PATH.fullmatch(m[0]):
            add(m, m[0])
    if field.kind == "description":
        for m in TECHNICAL_CODE.finditer(text):
            if "&" in m[0] or "/" in m[0] or m[0] == "IFO":
                add(m, m[0])
    for m in re.finditer(r"\blärarlegitimation\b", text, re.I):
        add(m, TERMS["teaching_licence"][target], "sv")
    if not spans and text == field.text and language == field.language:
        return None
    parts, replacements, literal_slots, end = [], [], [], 0
    for left, right, replacement in sorted(spans, key=lambda s: (s[0], -s[1])):
        if left >= end:
            marker = f"XQZ{len(replacements)}"
            parts.extend((text[end:left], marker))
            if replacement == text[left:right]:
                literal_slots.append((marker, replacement))
            replacements.append(replacement)
            end = right
    parts.append(text[end:])
    body = "".join(parts)
    # Swedish "drivs av" between two named organisations means "operated by".
    # In other contexts this verb can literally refer to power or propulsion.
    if len(replacements) == 2 and all(ORGANISATION.fullmatch(v) for v in replacements):
        body = re.sub(r"^(XQZ0) drivs av (XQZ1[.!]?)$", r"\1 förvaltas av \2", body, flags=re.I)
    return ConstrainedText(body, tuple(replacements), language, tuple(literal_slots))
