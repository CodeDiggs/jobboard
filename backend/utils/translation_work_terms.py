"""Occupational functions, school subjects and contract modality in Swedish postings."""
import re
from datetime import date
from decimal import Decimal

from babel.dates import format_date
from babel.lists import format_list
from babel.numbers import format_currency, format_decimal

from utils.site_language import formatting_locale, ui_text
from utils.translation_text import TEACHER_SUBJECTS

HOME_STUDIES = "hem- och konsumentkunskap"
SUBJECTS = "|".join(map(re.escape, (HOME_STUDIES, *TEACHER_SUBJECTS)))
SCHOOL_NAME = r"(?-i:[A-ZÅÄÖÉ][\w’'-]*(?:[ -][A-ZÅÄÖÉ][\w’'-]*){0,3}(?i:skolan|skola))"
GRADE_BODY = r"årskurs(?:erna)? (?P<low>\d{1,2})\s*[-–]\s*(?P<high>\d{1,2})\b"
TEACHER = re.compile(rf"\b(?:(?P<qualities>trygg och engagerad) )?(?P<role>grundskollärare|lärare) (?:i )?(?P<subject>{SUBJECTS})\b"
                     r"(?!\s+(?:som andraspråk|skolor|kommuner|företag)\b)"
                     rf"(?: till (?P<school>{SCHOOL_NAME}))?(?: (?:till|för|i) {GRADE_BODY})?", re.I)
LICENCE = re.compile(rf"\blärarlegitimation och behörighet att undervisa i (?P<subject>{SUBJECTS}) i {GRADE_BODY}", re.I)
PERMANENT = re.compile(r"\b(?:tjänsten|anställningen) är en tillsvidareanställning på (?P<percent>\d{1,3}(?:[,.]\d+)?\s?%)"
                       r"(?: (?P<qualified>under förutsättning att du uppfyller behörighetskraven(?: för tjänsten)?))?"
                       r"(?=\s*[.!?]|\s*$|\s+under förutsättning att\b)", re.I)
FIXED_TERM = re.compile(r"\bom behörighet saknas kan anställningen (?:komma att )?tidsbegränsas\b", re.I)
DEPARTMENTS = {"interna transporter": "internal_transport", "transport": "transport", "transporter": "transport",
               "utlastning": "outbound_loading", "infrastruktur": "infrastructure", "logistik": "logistics", "planering": "planning"}
DEPARTMENT = "(?:" + "|".join(sorted(DEPARTMENTS, key=len, reverse=True)) + ")"
FUNCTION_LIST = re.compile(rf"\b{DEPARTMENT}(?:(?:, | och ){DEPARTMENT})+\b", re.I)
HEAD = re.compile(rf"sektionschef(?: (?:för )?(?P<departments>{DEPARTMENT}(?: och {DEPARTMENT})*))?"
                  rf"(?: med ansvar för (?P<also>{DEPARTMENT}))?", re.I)
# A dangling hyphen in e.g. "kullager-, transport- och tillverkningsindustrin"
# shares the final 'industry' with the first two nouns.
INDUSTRIES = {"kullager": "ball_bearing_industry", "transport": "transport_industry", "tillverknings": "manufacturing_industry"}
STEM = "(?:" + "|".join(INDUSTRIES) + ")"
INDUSTRY_LIST = re.compile(rf"\b(?P<first>{STEM}(?:-, {STEM})*)- och (?P<last>{STEM})industrin\b", re.I)
VIDEO = re.compile(r"(?:(?<=,)|^)\s*(?P<company>[A-ZÅÄÖ][\w’'-]*(?: [A-ZÅÄÖ][\w’'-]*){0,3}) Company Video$")
GRADES = re.compile(r"\b" + GRADE_BODY, re.I)
HEADCOUNT = re.compile(r"(?<![\w.,+−–-])(?P<count>[1-9]\d{0,2}(?:[ \u00a0\u202f]\d{3})+)\s+(?:anställda|medarbetare)\b", re.I)
MILLION_EURO = re.compile(r"(?<![\w.,+−–-])(?P<amount>\d{1,6}(?:[,.]\d{1,4})?)\s+miljon(?:er)? euro\b", re.I)
ISO_DATE = re.compile(r"(?<![\w-])\d{4}-\d{2}-\d{2}(?![\w-])")
APPLICATION_DATE_CONTEXT = re.compile(r"\b(?:sista ansökningsdag(?:en)?(?: är)?|senast(?: den)?)\s+$", re.I)
POLICE_RECORDS = r"belastnings- och misstankeregist(?:er|ret|ren)"
RECORD_BEFORE_EMPLOYMENT = re.compile(
    rf"\butdrag ur Polismyndighetens {POLICE_RECORDS} (?:ska|skall) uppvisas (?:före|innan) anställning\b", re.I)
LEAVE_TYPES = {
    'lediga dagar': 'days_off', 'extra lediga dagar': 'additional_days_off',
    'extra ledighet': 'additional_leave', 'extra betald ledighet': 'additional_paid_leave',
    'fler semesterdagar': 'more_annual_leave_days', 'extra semesterdagar': 'more_annual_leave_days',
}
LEAVE_EXCHANGE = re.compile(
    r"\b(?:(?:(?P<offer>vidare erbjuds|vi erbjuder även|vi erbjuder våra medarbetare förmåner så ?som) )?"
    r"(?P<with_wellness>friskvårdsbidrag (?:och|samt) ))?"
    r"(?P<option>möjlighet(?:en)? att |möjlighet(?:en)? till (?=utbyte av ))?"
    r"(?:byta(?: ut)?|växla|utbyte av) (?:ditt |sitt )?(?P<pay>semester(?:dags)?tillägg)(?:et)? "
    r"(?:mot|till) (?P<leave>" + '|'.join(LEAVE_TYPES) + r")\b", re.I)
HR_ROLES = {'hr-administratör': 'hr_administrator', 'hr-specialist': 'hr_specialist', 'rekryteringschef': 'recruitment_manager'}
CONTACT_NAME = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:[-’'][^\W\d_]+)*"
PROTECTED_CONTACT = re.compile(
    r"\b(?i:för dig med skyddade personuppgifter hänvisar vi till) (?P<role>(?i:" + '|'.join(HR_ROLES) +
    rf")) (?P<person>{CONTACT_NAME}(?: {CONTACT_NAME}){{1,3}}) (?i:för (?:vidare|mer) information (?:kring|om) hur du ansöker)\b")
PROTECTED_CONTACT_IN_AD = re.compile(
    r"\bom du har skyddade personuppgifter ber vi dig (?:att )?kontakta (?:den )?kontaktpersonen "
    r"som (?:finns |är )?angiven i annonsen\b", re.I)
PSYCHOSOCIAL_TERMS = {
    'psychosocial treatment': re.compile(r'\bpsykosocialt behandlingsarbete\b', re.I),
    'crisis counseling and supportive counseling': re.compile(r'\bkris-? och stödsamtal\b', re.I),
    'other healthcare providers': re.compile(r'\bandra vårdgivare\b', re.I),
}
BENEFITS = {'friskvårdsbidrag': 'wellness_allowance', 'utökad föräldraledighet': 'extended_parental_leave',
            'ett bra försäkringsskydd': 'good_insurance_cover'}
BENEFIT_EXAMPLES = re.compile(r'du har (?:flera (?:fina )?)?anställningsförmåner, till exempel (?P<items>[^.!?:;\n]+)\.', re.I)
EMPLOYEE_NUMBER = r"(?:[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3}){1,3}|[0-9]{1,12})"
EMPLOYER_HEADCOUNT = re.compile(rf"\bvi har över (?P<count>{EMPLOYEE_NUMBER}) (?:medarbetare|anställda)(?=[.!?]|$)", re.I)
SOCIAL_WORK_PLACEMENT = re.compile(r"\bvi söker dig som har socionomexamen (?:alternativt|eller) "
                                   r"(?:avslutad|genomförd) VFU (?:på|inom) socionomprogrammet\b", re.I)
CNC_DUTIES = re.compile(r'arbetet (?:innefattar|omfattar) bland annat (?P<tasks>[^.!?;\n]{1,260})\.', re.I)
MACHINING_TASKS = {'cnc-bearbetning': 'cnc_machining', 'verktygsbyten': 'machine_tool_changes',
                  'enklare justeringar': 'minor_machine_adjustments', 'kontrollmätning': 'dimensional_checks',
                  'löpande kontroll av detaljer': 'ongoing_parts_inspection'}


def employment_spans(text, kind, target, terms):
    def term(key, **values):
        return terms[key][target].format(**values)

    def subject_label(match):
        subject = match['subject'].casefold()
        return term('home_consumer_studies') if subject == HOME_STUDIES else ui_text(target, TEACHER_SUBJECTS[subject])

    def grades(match):
        low, high = int(match['low']), int(match['high'])
        return term('grade_range', low=low, high=high) if 1 <= low <= high <= 13 else None

    def functions(value):
        labels = [term(DEPARTMENTS[x]) for x in re.split(r", | och ", value.casefold())]
        return format_list(labels, locale=locale)

    locale = formatting_locale(target)
    if kind == 'description':
        if match := CNC_DUTIES.fullmatch(text):
            tasks = re.split(r',\s*|\s+och\s+', match['tasks'].casefold())
            if 'cnc-bearbetning' in tasks and all(task in MACHINING_TASKS for task in tasks):
                wording = format_list([term(MACHINING_TASKS[task]) for task in tasks], locale=locale)
                yield match, term('machining_tasks_include', tasks=wording)
        if match := BENEFIT_EXAMPLES.fullmatch(text):
            items = re.split(r', | och ', match['items'].casefold())
            if all(item in BENEFITS for item in items):
                labels = [term(BENEFITS[item]) for item in items]
                yield match, term('employment_benefit_examples', benefits=format_list(labels, locale=locale))
        for match in EMPLOYER_HEADCOUNT.finditer(text):
            count = int(''.join(match['count'].split()))
            yield match, term('employ_more_than', count=format_decimal(count, locale=locale))
        if target not in ('zh-Hans', 'zh-Hant'):
            for message, pattern in PSYCHOSOCIAL_TERMS.items():
                for match in pattern.finditer(text):
                    yield match, ui_text(target, message)
        for match in SOCIAL_WORK_PLACEMENT.finditer(text):
            # The sentence supplies its own final punctuation after the protected span.
            label = ui_text(target, 'We are looking for someone with a degree in social work or who has completed the supervised placement in a social work degree program.')
            yield match, label.rstrip('.。')

    for match in LICENCE.finditer(text):
        if grade_span := grades(match):
            yield match, term('licence_for_grades', subject=subject_label(match), grades=grade_span)
    for match in TEACHER.finditer(text):
        subject = match['subject'].casefold()
        if subject != HOME_STUDIES and not match['qualities'] and match['role'].casefold() != 'grundskollärare':
            continue
        role = 'compulsory_teacher' if match['role'].casefold() == 'grundskollärare' else 'subject_teacher'
        wording = term(role, subject=subject_label(match))
        if match['low']:
            grade_span = grades(match)
            if not grade_span:
                continue
            wording = term('teacher_for_grades', role=wording, grades=grade_span)
        if match['qualities']:
            wording = term('confident_dedicated_teacher', role=wording)
        if kind == 'description' and match.start() > 0 and target not in ('de', 'ja', 'zh-Hans', 'zh-Hant'):
            wording = wording[:1].lower() + wording[1:]
        if match['school']:
            wording += ' · ' + match['school']
        yield match, wording
    for match in re.finditer(re.escape(HOME_STUDIES), text, re.I):
        yield match, term('home_consumer_studies')
    for match in PERMANENT.finditer(text):
        wording = term('permanent_hours', percent=match['percent'])
        if match['qualified']:
            wording = term('position_if_qualified', position=wording)
        yield match, wording
    for match in FIXED_TERM.finditer(text):
        yield match, term('fixed_term_if_unqualified')
    for match in GRADES.finditer(text):
        if grade_span := grades(match):
            yield match, grade_span
    for match in HEADCOUNT.finditer(text):
        count = int("".join(match['count'].split()))
        yield match, term('employee_count', count=format_decimal(count, locale=locale))
    for match in MILLION_EURO.finditer(text):
        millions = Decimal(match['amount'].replace(',', '.'))
        if target == 'vi':
            yield match, format_decimal(millions, locale=locale, decimal_quantization=False) + ' triệu euro'
        else:
            yield match, format_currency(millions * 1000000, 'EUR', locale=locale, currency_digits=False, decimal_quantization=False)
    for match in ISO_DATE.finditer(text):
        if not APPLICATION_DATE_CONTEXT.search(text[:match.start()]):
            continue
        try:
            deadline = date.fromisoformat(match[0])
        except ValueError:
            continue
        # Replace only the unambiguous date. The source decides whether this
        # is an application deadline or an 'at the latest' condition.
        yield match, format_date(deadline, format="d MMMM 'năm' y" if target == 'vi' else 'long', locale=locale)
    for match in re.finditer(r'\bkoldioxidavtryck\b', text, re.I):
        yield match, term('carbon_footprint')
    if kind == 'title' and (match := HEAD.fullmatch(text)):
        role = term('section_head')
        if match['departments']:
            role = term('head_of_function', scope=functions(match['departments']))
        if match['also']:
            role = term('with_responsibility', role=role, scope=term(DEPARTMENTS[match['also'].casefold()]))
        yield match, role
    if kind == 'description':
        for match in re.finditer(r'\bfriskvårdsbidrag(?:et)?\b', text, re.I):
            yield match, term('wellness_allowance')
        for match in LEAVE_EXCHANGE.finditer(text):
            pay = 'leave_pay_per_day' if match['pay'].casefold() == 'semesterdagstillägg' else 'leave_pay_supplement'
            template = 'leave_exchange_option' if match['option'] else 'leave_exchange'
            wording = term(template, pay=term(pay), leave=term(LEAVE_TYPES[match['leave'].casefold()]))
            if match['with_wellness']:
                wording = format_list([term('wellness_allowance'), wording], locale=locale)
                if match['offer']:
                    offer = 'employee_benefits_include' if 'förmåner' in match['offer'].casefold() else 'additional_benefits_include'
                    wording = term(offer, benefits=wording)
            yield match, wording
        for match in PROTECTED_CONTACT.finditer(text):
            yield match, term('protected_contact_application', person=match['person'], role=term(HR_ROLES[match['role'].casefold()]))
        for match in PROTECTED_CONTACT_IN_AD.finditer(text):
            yield match, term('protected_contact_in_ad')
        for match in FUNCTION_LIST.finditer(text):
            yield match, functions(match[0])
        for match in re.finditer(r'\bengagerad och drivande sektionschef\b', text, re.I):
            yield match, term('proactive_section_head')
        for match in re.finditer(r'\bvälkommen med (?:din|er) ansökan(?P<today> (?:redan )?i ?dag)?(?=[.!?]|$)', text, re.I):
            yield match, term('invite_application_today' if match['today'] else 'invite_application')
        for match in RECORD_BEFORE_EMPLOYMENT.finditer(text):
            yield match, term('present_police_records_before_employment')
        for match in re.finditer(rf'\b{POLICE_RECORDS}\b', text, re.I):
            yield match, term('criminal_and_suspect_registers')
    for match in re.finditer(r'\bsektionschef\b', text, re.I):
        role = term('section_head')
        if match.start() and target not in ('de', 'ja', 'zh-Hans', 'zh-Hant'):
            role = role[:1].lower() + role[1:]
        yield match, role
    for match in re.finditer(r'\butlastning(?:en)?\b', text, re.I):
        yield match, term('outbound_loading')
    for match in INDUSTRY_LIST.finditer(text):
        stems = [*match['first'].casefold().split('-, '), match['last'].casefold()]
        yield match, format_list([term(INDUSTRIES[s]) for s in stems], locale=formatting_locale(target))
    if match := re.fullmatch(r'infrastrukturansvar', text, re.I):
        yield match, term('infrastructure_duties')
