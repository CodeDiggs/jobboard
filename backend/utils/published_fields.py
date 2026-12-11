"""Render pay and board-authored reference text without interpreting publisher values."""
import json
import re
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from string import Formatter
from unicodedata import normalize

from babel.dates import format_date, format_skeleton
from babel.numbers import format_decimal

from utils.countries import find_country
from utils.employment_terms import employment_line
from utils.industrial_translation import industrial_statement, industrial_parts
from utils.english_listing_translation import english_short_statement
from utils.internship_translation import internship_allowance, internship_summary
from utils.qualification_terms import licence_bullet, qualification
from utils.specialist_terms import reviewed_specialist_sentence
from utils.site_language import formatting_locale, ui_text
from utils.taiwan_pay import pay_disclosure

AMOUNT = r"[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?"
PAY = re.compile(rf"(?:(?P<bound>From|Up to) )?(?P<amount>[A-Z]{{3}} {AMOUNT}(?: – {AMOUNT})?)(?: (?P<period>.+))?")
# These feeds build their pay strings from numeric columns using feed_common.pay_range.
FEED_CURRENCIES = {"uradprace": "CZK", "usajobs": "USD", "nycjobs": "USD", "nva": "EUR", "taiwanjobs": "TWD"}
NUMBER_SEPARATORS = str.maketrans(",.", ".,")
PERIODS = {alias.casefold(): message for message, aliases in {
    "{amount} hourly": ("hourly", "Per Hour", "時薪"),
    "{amount} daily": ("daily", "Per Day", "日薪"),
    "{amount} weekly": ("weekly", "Per Week", "週薪"),
    "{amount} monthly": ("monthly", "Per Month", "月薪"),
    "{amount} yearly": ("yearly", "annual", "Per Year", "年薪"),
    "{amount} per piece": ("論件計酬",),
    "{amount} monthly (part-time)": ("部分工時(月薪)",),
    "{amount} on a fee basis": ("Fee Basis",),
    "{amount} per school year": ("School Year",),
    "{amount} (student stipend)": ("Student Stipend Paid",),
}.items() for alias in aliases}

DATE = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
REFERENCES = (
    (re.compile(r"Search the Czech Labour Office for vacancy (?P<number>[0-9]+)\."),
     "Search the Czech Labour Office for vacancy {number}."),
    (re.compile(r"Search Jobs NYC for job ID (?P<reference>[0-9]+)\."),
     "Search Jobs NYC for job ID {reference}."),
    (re.compile(r"Search the NVA vacancies portal for reference (?P<reference>[^\r\n]+)\."),
     "Search the NVA vacancies portal for reference {reference}."),
    (re.compile(rf"Search Choisir le service public for reference (?P<reference>[^\r\n]+)\. Source snapshot dated (?P<date>{DATE})\."),
     "Search Choisir le service public for reference {reference}. Source snapshot dated {date}."),
    (re.compile(r"Search Government Vacancies for job number (?P<reference>[0-9]+)\."),
     "Search Government Vacancies for job number {reference}."),
    (re.compile(r"Workplace: (?P<place>[^\r\n]+)"), "Workplace: {place}"),
)

CLOSING = "Applications close {date}. See the official announcement for eligibility and duties."
CLOSING_PATTERN = re.compile(re.escape(CLOSING).replace(re.escape("{date}"), f"(?P<date>{DATE})"))
# Commas inside formal programme names are part of the name.
ITEM_SEPARATOR = re.compile(r", (?![^()]*\))")
GROUPS = {
    "The public", "Internal to an agency", "Career transition (CTAP, ICTAP, RPL)", "Veterans",
    "Federal employees - Competitive service", "Military spouses", "Federal employees - Excepted service",
    "Land and base management", "Individuals with disabilities", "National Guard and reserves",
    "Special authorities", "Peace Corps & AmeriCorps Vista", "Family of overseas employees",
    "Native Americans", "Students", "Recent graduates", "Senior executives",
}
OFFICIAL_VALUES = {
    "Hiring paths": GROUPS, "Who may apply": GROUPS,
    "Appointment": {"Permanent", "Multiple", "Temporary", "Intermittent", "Term", "Internships",
                    "Temporary promotion", "Detail", "Seasonal", "Recent graduates", "Agency Employees Only",
                    "ICTAP Only", "Summer"},
    "Schedule": {"Full-time", "Intermittent", "Part-time", "Multiple Schedules", "Shift work"},
}


SWEDISH_PAY = {
    "Enlig ö.k": "Pay as agreed.",
    "Enligt avtal": "Pay as agreed.",
    "Enligt överenskommelse": "Pay as agreed.",
    "Enligt överenskommelse, med lönevillkor som överstiger kollektivavtalets nivåer":
        "Pay as agreed, on terms above the levels in the collective agreement.",
    "Fast timlön enligt överenskommelse och övriga ersättningar sker enligt riktlinjer för branchstandard.":
        "Fixed hourly pay as agreed. Other compensation follows industry guidelines.",
    "Individuell lönesättning baserat på utbildning och erfarenhet.": "Pay is set individually based on education and experience.",
    "Individuell lönesättning.": "Pay is set individually.",
    "Konkurrenskraftig lön med OB och semesterersättning":
        "Competitive pay with a supplement for unsocial hours and compensation for annual leave.",
    "Lön Timlön": "Hourly pay.", "Timlön": "Hourly pay.",
    "Lön enligt avtal HRF.": "Pay under the HRF agreement.",
    "Lön enligt kollektivavtal.": "Pay under the collective agreement.",
    "Lön, OB-ersättning och övriga anställningsvillkor följer kollektivavtalet.":
        "Pay, supplements for unsocial hours and other employment terms follow the collective agreement.",
    "See free text": "See the job description for pay details.",
    "Vi tillämpar individuell lönesättning och sex månaders provanställning.":
        "We set pay individually and use a six-month probationary period.",
}
SWEDISH_GROSS = re.compile(r"Lön: fr\.o\.m\. (?P<amount>[0-9][0-9., ]* SEK) brutto, beroende på yrkeserfarenhet och kvalifikation")
SWEDISH_HEADINGS = {"kvalifikationer": "Qualifications", "meriterande": "Preferred qualifications",
                   "krav": "Required qualifications", "arbetsbeskrivning": "Job description"}
SWEDISH_APPLICATION_HEADINGS = {
    "uppdraget": "assignment_heading",
    "om uppdraget": "assignment_heading",
    "villkor": "conditions_heading",
}
SWEDISH_LANGUAGES = {"svenska": "sv", "engelska": "en", "tyska": "de", "franska": "fr", "finska": "fi",
                     "danska": "da", "norska": "no", "spanska": "es", "vietnamesiska": "vi", "arabiska": "ar"}
LANGUAGE_LINE = re.compile(r"Språk: (\w+)(?: (och|eller) (\w+))?\.?", re.IGNORECASE)
SWEDISH_MONTHS = {month: n for n, month in enumerate(
    "januari februari mars april maj juni juli augusti september oktober november december".split(), 1)}
MONTH_NAME = "(?:" + "|".join(SWEDISH_MONTHS) + ")"
SWEDISH_DATE = rf"[0-9]{{1,2}} {MONTH_NAME} [0-9]{{4}}"
MONTH_START = re.compile(rf"(?:start|tillträde):\s*(?P<month>{MONTH_NAME}) (?P<year>[0-9]{{4}}) eller enligt överenskommelse\.?", re.I)
SWEDISH_WEEKS = r"\(v\. (?P<first>\d{1,2})\s*[–-]\s*(?P<last>\d{1,2})\)"
APPROX_HOURS = r"(?:cirka|ca\.?) (?P<hours>\d{1,4}) timmar"
SUMMER_PART_TIME = re.compile(
    rf"sommaren (?P<year>[0-9]{{4}}), (?P<start_day>\d{{1,2}}) (?P<start_month>{MONTH_NAME})\s*[–-]\s*"
    rf"(?P<end_day>\d{{1,2}}) (?P<end_month>{MONTH_NAME}) {SWEDISH_WEEKS}, deltid \({APPROX_HOURS} under perioden\)\.?", re.I)
HOLIDAY_HOURS = re.compile(
    rf"(?P<start_day>\d{{1,2}}) (?P<start_month>{MONTH_NAME}) (?P<start_year>[0-9]{{4}})\s*[–-]\s*"
    rf"(?P<end_day>\d{{1,2}}) (?P<end_month>{MONTH_NAME}) (?P<end_year>[0-9]{{4}}) {SWEDISH_WEEKS}, "
    rf"{APPROX_HOURS} över jul och nyår\.?", re.I)
APPLICATION_TERMS = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "reviewed_application_terms.json").read_text(encoding="utf-8"))
CONTRACT_DATES = re.compile(rf"tillträde tidigast (?P<start>{SWEDISH_DATE}|{DATE})\s+eller enligt överenskommelse "
                            rf"till och med (?P<end>{SWEDISH_DATE}|{DATE})"
                            r"(?P<extension> med (?:eventuell )?möjlighet till förlängning)?\.", re.I)
ROLLING_SELECTION = re.compile(r"urval kan (?:komma att )?ske löpande,? så "
                               r"(?P<prompt>vänta inte med din ansökan|tveka inte (?:att )?skicka in din ansökan redan idag)!", re.I)
SWEDISH_DATE_NOTICES = (
    (re.compile(rf"varaktighet:\s*tillsvidare,\s*tillträde:\s*(?P<start>{DATE}|{SWEDISH_DATE})\s+eller enligt överenskommelse\.", re.I),
     "Permanent employment. Start date: {start}, or as agreed."),
    (CONTRACT_DATES, "The earliest start is {start}, or another date by agreement. The contract runs through {end}."),
    (re.compile(rf"Uppdragsperiod: (?P<start>{SWEDISH_DATE}) [–-] (?P<end>{SWEDISH_DATE})"),
     "Assignment period: {start} – {end}"),
    (re.compile(rf"Sista ansökningsdag: (?P<date>{SWEDISH_DATE})"), "Application deadline: {date}"),
    (re.compile(rf"Kandidater ska vara tillgängliga för rekryteringsprocessen omgående eller inom två veckor\. Planerad start är (?P<date>{SWEDISH_DATE})\."),
     "Candidates must be available for the recruitment process immediately or within two weeks. The planned start date is {date}."),
)

# Exact employer sentences, including the wording and punctuation of the source.
# Never infer sponsorship or work authorisation from a country or occupation.
VISA_SENTENCES = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "reviewed_visa_sentences.json").read_text(encoding="utf-8"))
EMPLOYER_PASSAGES = json.loads(
    (Path(__file__).resolve().parents[1] / "data" / "reviewed_employer_passages.json").read_text(encoding="utf-8"))
CONTACT_NAME = r"(?P<contact>[^\W\d_]+(?:[ '\-][^\W\d_]+){1,6})"
CONTACT_EMAIL = r"(?P<email>[\w.%+\-]+@[\w.\-]+\.\w+)"
EARLY_FILL = re.compile(r"vi rekryterar löpande, så (?:uppdraget|tjänsten) kan tillsättas före sista ansökningsdag\.?", re.I)
EMAIL_OR_SITE = re.compile(rf"ansök genom att mejla ditt cv till {CONTACT_EMAIL} eller via "
                           r"""(?P<site>(?:https?://)?(?:[a-z0-9-]+\.)+[a-z]{2,24}(?:/[^\s<>"'()]*?)?)\.?""", re.I)
ENGLISH_WORK_LOCATION = re.compile(r"Location: (?P<locality>[^\W\d_][\w ’'.,-]{0,100}), (?P<country>[^\W\d_][\w ’'-]+)")
# Union names, a representative's name and an email address are already usable
# in their published spelling. Match only a whole attribution line.
UNION_CONTACT = re.compile(rf"(?:Unionen|Akademikerna): {CONTACT_NAME} [–-] {CONTACT_EMAIL}")
HASHTAGS_ONLY = re.compile(r"(?:#[^\W_][\w]*)(?:[ \t]+#[^\W_][\w]*)*")
PASSAGE_VALUES = (
    (re.compile(rf"If you have any questions about the recruitment process or your application or need assistance, please contact: {CONTACT_EMAIL}"),
     "If you have any questions about the recruitment process or your application or need assistance, please contact: {email}"),
    (re.compile(rf"Annual wellness allowance of (?P<amount>{AMOUNT} SEK)\."),
     "Annual wellness allowance of {amount}."),
    (re.compile(rf"Har du frågor om livet som veteran, vänligen kontakta {CONTACT_EMAIL}\."),
     "Har du frågor om livet som veteran, vänligen kontakta {email}."),
    (re.compile(rf"Skicka din ansökan till rekryteringsansvarig: Leg\. Hälso- och sjukvårdskurator {CONTACT_NAME}, "
                rf"telefon: (?P<phone>\+?[0-9][0-9 ()\-]{{3,28}}[0-9]) mejl: {CONTACT_EMAIL}"),
     "Skicka din ansökan till rekryteringsansvarig: Leg. Hälso- och sjukvårdskurator {contact}, telefon: {phone} mejl: {email}"),
    (re.compile(rf"Vid frågor om arbetsplatsen, tjänsten och arbetsuppgifter, kontakta {CONTACT_NAME}\."),
     "Vid frågor om arbetsplatsen, tjänsten och arbetsuppgifter, kontakta {contact}."),
)
VISA_SENTENCE_PATTERN = re.compile(
    r"(?:^|(?<=[\r\n])|(?<=[.!?] ))(" + "|".join(
        re.escape(text) + (r"(?=\s|$)" if text.endswith(".") else r"(?=[ \t]*(?:[\r\n]|$))")
        for text in VISA_SENTENCES) + r")"
)


# Some employers place these clauses immediately after a different sentence in one paragraph.
# Match only at a sentence boundary so a negation or condition cannot be separated from its verb.
SWEDISH_CLAUSE = re.compile(
    r"((?:^|(?<=[.!?\r\n]))[^\S\r\n]*(?:du (?:ska|måste) vara legitimerad\b|krav:\s*utbildning som\b|"
    r"dina arbetsuppgifter (?:innefattar|omfattar) psykosocialt\b|arbetet innebär bland annat att du träffar patienter\b|"
    r"du arbetar på ett professionellt sätt\b|(?:stor vikt läggs vid|vi lägger stor vikt vid) personlig lämplighet\b|"
    r"tjänsten är placerad (?:på|inom|vid) (?:social|utbildnings)förvaltningen\b|sektor välfärd består av\b|"
    r"(?:för att lyckas i rollen tror vi att )?du är en trygg och engagerad (?:person|ledare)\b|"
    r"du är lyhörd, tålmodig och uthållig\b|"
    r"(?:just nu söker vi|vi söker nu)\b|vill du (?:jobba|arbeta) i\b|"
    r"arbetet (?:innefattar|omfattar) bland annat\b|"
    r"vi söker en [\w -]{1,60} med erfarenhet av\b|tillträde tidigast\b|vi rekryterar löpande\b|urval kan (?:komma att )?ske löpande\b)"
    r"[^.!?\r\n]{0,280}[.!?](?=\s|$))", re.I)


def reviewed_description_parts(text, source):
    if source != "platsbanken":
        return None
    blocks = VISA_SENTENCE_PATTERN.split(text) if "visa sponsorship" in text and text not in VISA_SENTENCES else [text]
    parts = [piece for block in blocks for piece in SWEDISH_CLAUSE.split(block) if piece]
    parts = [piece for block in parts for piece in industrial_parts(block)]
    return parts if len(parts) > 1 else None


# This feed includes employer disclosures in several languages and currencies.
DISCLOSURE_NUMERAL = r"(?:[0-9]{1,3}(?:[ \u00a0\u202f][0-9]{3}){1,4}|[0-9]{1,15})(?:,[0-9]{2})?"


def compile_salary_disclosures():
    path = Path(__file__).resolve().parents[1] / "data" / "reviewed_salary_disclosures.json"
    patterns = []
    for template, entry in json.loads(path.read_text(encoding="utf-8")).items():
        parts = []
        for literal, field, _, _ in Formatter().parse(template):
            parts.append(re.escape(literal))
            if field:
                parts.append(f"(?P<{field}>{DISCLOSURE_NUMERAL})")
        patterns.append((re.compile("".join(parts)), entry))
    return patterns


SALARY_DISCLOSURES = compile_salary_disclosures()


@lru_cache(maxsize=256)
def salary_disclosure(text):
    for pattern, entry in SALARY_DISCLOSURES:
        if match := pattern.fullmatch(text):
            return entry, match.groupdict()
    return None


def render_disclosed_pay(text, target, disclosure):
    entry, numbers = disclosure
    if entry["language"] == target:
        return text
    figures = {}
    for field, published in numbers.items():
        amount = Decimal("".join(published.split()).replace(",", "."))
        pattern = "#,##0.00" if "," in published else "#,##0"
        figures[field] = format_decimal(amount, format=pattern, locale=formatting_locale(target))
    return entry["translations"][target].format(**figures)


def published_pay(text, target, source):
    if (allowance := internship_allowance(text, target)) is not None:
        return allowance
    if source == "taiwanjobs" and (disclosure := pay_disclosure(text, target)) is not None:
        return disclosure
    if source == "platsbanken":
        if text in SWEDISH_PAY:
            return ui_text(target, SWEDISH_PAY[text])
        if disclosure := salary_disclosure(text):
            return render_disclosed_pay(text, target, disclosure)
        if match := SWEDISH_GROSS.fullmatch(text):
            return ui_text(target, "Gross pay from {amount}, depending on professional experience and qualifications.",
                           amount=match["amount"])
    match = PAY.fullmatch(text)
    if not match:
        return None
    currency, figures = match["amount"].split(" ", 1)
    bound = match["bound"]
    if bound and " – " in figures:
        return None
    amount = (f"{figures.translate(NUMBER_SEPARATORS)} {currency}"
              if target == "vi" and FEED_CURRENCIES.get(source) == currency else match["amount"])
    period = match["period"]
    if period:
        template = PERIODS.get(period.casefold())
        if not template:
            return None
        if target == "en" and period.isascii():
            return text
        amount = ui_text(target, template, amount=amount)
    if bound:
        return ui_text(target, "From {pay}" if bound == "From" else "Up to {pay}", pay=amount)
    return amount


def employer_passage(text, target, source, employer):
    catalog = EMPLOYER_PASSAGES.get(source, {}).get(employer)
    if not catalog:
        return None
    key = normalize("NFC", text.strip())
    messages = catalog["passages"].get(key) if "{" not in key else None
    values = {}
    if messages is None:
        for pattern, template in PASSAGE_VALUES:
            if template in catalog["passages"] and (match := pattern.fullmatch(key)):
                messages, values = catalog["passages"][template], match.groupdict()
                break
    if messages is not None:
        if target == catalog["language"]:
            return text
        if target in messages:
            if target == "vi" and "amount" in values:
                values["amount"] = values["amount"].translate(NUMBER_SEPARATORS)
            return messages[target].format(original=text, **values)
    return None


def swedish_language_notice(text, target):
    match = LANGUAGE_LINE.fullmatch(text)
    if not match:
        return None
    first, conjunction, second = match.groups()
    locale = formatting_locale(target)
    def name(word):
        code = SWEDISH_LANGUAGES.get(word.casefold())
        if code:
            value = locale.languages[code]
            return value.replace("Tiếng ", "tiếng ", 1) if target == "vi" else value
    first_name = name(first)
    if not first_name:
        return None
    if second is None:
        return ui_text(target, "Language: {first}", first=first_name)
    second_name = name(second)
    if second_name:
        template = "Languages: {first} and {second}" if conjunction.lower() == "och" else "Languages: {first} or {second}"
        return ui_text(target, template, first=first_name, second=second_name)
    return None


def swedish_date_notice(text, target):
    if match := MONTH_START.fullmatch(text):
        year = int(match["year"])
        if year < 1:
            return None
        month = date(year, SWEDISH_MONTHS[match["month"].lower()], 1)
        label = format_skeleton("yMMMM", month, locale=formatting_locale(target))
        return APPLICATION_TERMS["month_start"][target].format(month=label)
    if match := SUMMER_PART_TIME.fullmatch(text) or HOLIDAY_HOURS.fullmatch(text):
        summer = match.re is SUMMER_PART_TIME
        start_year, end_year = (match["year"], match["year"]) if summer else (match["start_year"], match["end_year"])
        try:
            start = date(int(start_year), SWEDISH_MONTHS[match["start_month"].lower()], int(match["start_day"]))
            end = date(int(end_year), SWEDISH_MONTHS[match["end_month"].lower()], int(match["end_day"]))
        except ValueError:
            return None
        first, last = int(match["first"]), int(match["last"])
        if end < start or not (1 <= first <= 53 and 1 <= last <= 53) or (start.year == end.year and last < first):
            return None
        locale = formatting_locale(target)
        if summer:
            start_label, end_label = (format_skeleton("MMMMd", day, locale=locale) for day in (start, end))
        else:
            date_format = "d 'tháng' M 'năm' y" if target == "vi" else "long"
            start_label, end_label = (format_date(day, format=date_format, locale=locale) for day in (start, end))
        return APPLICATION_TERMS["summer_part_time" if summer else "holiday_hours"][target].format(
            year=start.year, start=start_label, end=end_label, first=match["first"], last=match["last"], hours=match["hours"])
    if match := ROLLING_SELECTION.fullmatch(text):
        key = ('Applications may be assessed as they arrive, so please apply today!' if match['prompt'].casefold().endswith('idag')
               else 'Applications may be assessed as they arrive, so please apply promptly!')
        return ui_text(target, key)
    for pattern, message in SWEDISH_DATE_NOTICES:
        match = pattern.fullmatch(text)
        if not match:
            continue
        dates = {}
        try:
            for name, value in match.groupdict().items():
                if name == 'extension':
                    continue
                if re.fullmatch(DATE, value):
                    dates[name] = date.fromisoformat(value)
                else:
                    day, month, year = value.casefold().split()
                    dates[name] = date(int(year), SWEDISH_MONTHS[month], int(day))
        except ValueError:
            return None
        if "end" in dates and dates["end"] < dates["start"]:
            return None
        date_format = "d 'tháng' M 'năm' y" if target == "vi" else "long"
        value = ui_text(target, message, **{k: format_date(v, format=date_format, locale=formatting_locale(target))
                                           for k, v in dates.items()})
        if pattern is CONTRACT_DATES and match['extension']:
            join = '' if target in ('ja', 'zh-Hans', 'zh-Hant') else ' '
            value += join + ui_text(target, 'An extension may be possible.')
        return value
    return None


# These aliases represent whole section headings, not qualification or benefit claims.
DESCRIPTION_HEADINGS = {}
for message, languages in json.loads(
        (Path(__file__).resolve().parents[1] / "data" / "description_headings.json").read_text(encoding="utf-8")).items():
    for language, forms in languages.items():
        for form in forms:
            DESCRIPTION_HEADINGS.setdefault(form.casefold(), []).append((language, message))


def description_heading(text, target, source=""):
    if "\n" in text or "\r" in text or len(text) > 120:
        return None
    body = text.rstrip()
    punctuation = body[-1:] if body[-1:] in (":", "：") else ""
    key = " ".join(normalize("NFC", (body[:-1] if punctuation else body)).casefold().split())
    ending = ("：" if target in ("ja", "zh-Hans", "zh-Hant") else "\u00a0:" if target == "fr" else ":") if punctuation else ""
    if source == "platsbanken" and (term := SWEDISH_APPLICATION_HEADINGS.get(key)):
        return APPLICATION_TERMS[term][target] + ending
    candidates = DESCRIPTION_HEADINGS.get(key, ())
    if source == "platsbanken" and key in SWEDISH_HEADINGS:
        candidates = (("sv", SWEDISH_HEADINGS[key]),)
    if len({message for _, message in candidates}) != 1:
        return None
    if any(language == target for language, _ in candidates):
        return text
    message = candidates[0][1]
    return ui_text(target, message) + ending


def published_description(text, target, source, employer=""):
    if (summary := internship_summary(text, target, source)) is not None:
        return summary
    if value := description_heading(text, target, source):
        return value
    if value := employer_passage(text, target, source, employer):
        return value
    if value := employment_line(text, target):
        return value
    if value := english_short_statement(text, target):
        return value
    if value := reviewed_specialist_sentence(text, target):
        return value
    if source == 'platsbanken' and (value := industrial_statement(text, target)) is not None:
        return value
    if (claim := qualification(text)) and (value := claim.render(text, target)) is not None:
        return value
    if value := licence_bullet(text, target):
        return value
    if source == "rcnbq" and text.removesuffix(".").casefold() in {"het nederlanderschap", "nederlandse nationaliteit"}:
        return ui_text(target, "Dutch nationality is required.")
    if source == "platsbanken":
        if EARLY_FILL.fullmatch(text):
            return APPLICATION_TERMS["rolling_recruitment"][target]
        if routes := EMAIL_OR_SITE.fullmatch(text):
            return APPLICATION_TERMS["application_routes"][target].format(**routes.groupdict())
        if (place := ENGLISH_WORK_LOCATION.fullmatch(text)) and (country := find_country(place["country"])):
            if target == "en":
                return text
            name = formatting_locale(target).territories.get(country.code, place["country"])
            return ui_text(target, "Work location: {place}", place=place["locality"] + ", " + name)
        if UNION_CONTACT.fullmatch(text) or HASHTAGS_ONLY.fullmatch(text):
            return text
        if text in VISA_SENTENCES:
            return text if target == "en" else VISA_SENTENCES[text][target]
        if text.casefold().startswith("språk:") and (rendered := swedish_language_notice(text, target)):
            return rendered
        if rendered := swedish_date_notice(text, target):
            return rendered
    for pattern, template in REFERENCES:
        if match := pattern.fullmatch(text):
            return ui_text(target, template, **match.groupdict())
    if source != "usajobs":
        return None
    *lines, last = text.split("\n")
    closing = CLOSING_PATTERN.fullmatch(last)
    if not closing:
        return None
    result = []
    for line in lines:
        label, _, raw = line.partition(": ")
        allowed = OFFICIAL_VALUES.get(label)
        if not allowed:
            return None
        values = ITEM_SEPARATOR.split(raw)
        if not all(value in allowed for value in values):
            return None
        translated = [ui_text(target, value) for value in values]
        result.append(ui_text(target, label + ": {value}", value=" · ".join(translated)))
    result.append(ui_text(target, CLOSING, date=closing["date"]))
    return text if target == "en" else "\n".join(result)
