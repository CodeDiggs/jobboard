"""Render pay and board-authored reference text without interpreting publisher values."""
import json
import re
from datetime import date
from pathlib import Path
from unicodedata import normalize

from babel.dates import format_date

from utils.site_language import formatting_locale, ui_text

AMOUNT = r"[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?"
PAY = re.compile(rf"(?P<amount>[A-Z]{{3}} {AMOUNT}(?: – {AMOUNT})?)(?: (?P<period>.+))?")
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
SWEDISH_HEADINGS = {"Kvalifikationer": "Qualifications", "Meriterande": "Preferred qualifications"}
SWEDISH_MONTHS = {month: n for n, month in enumerate(
    "januari februari mars april maj juni juli augusti september oktober november december".split(), 1)}
SWEDISH_DATE = r"[0-9]{1,2} (?:" + "|".join(SWEDISH_MONTHS) + r") [0-9]{4}"
SWEDISH_DATE_NOTICES = (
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
PASSAGE_VALUES = (
    (re.compile(rf"Annual wellness allowance of (?P<amount>{AMOUNT} SEK)\."),
     "Annual wellness allowance of {amount}."),
    (re.compile(r"Har du frågor om livet som veteran, vänligen kontakta (?P<email>[\w.%+\-]+@[\w.\-]+\.\w+)\."),
     "Har du frågor om livet som veteran, vänligen kontakta {email}."),
)
VISA_SENTENCE_PATTERN = re.compile(
    r"(?:^|(?<=[\r\n])|(?<=[.!?] ))(" + "|".join(
        re.escape(text) + (r"(?=\s|$)" if text.endswith(".") else r"(?=[ \t]*(?:[\r\n]|$))")
        for text in VISA_SENTENCES) + r")"
)


def reviewed_description_parts(text, source):
    if source == "platsbanken" and "visa sponsorship" in text and text not in VISA_SENTENCES:
        parts = VISA_SENTENCE_PATTERN.split(text)
        if len(parts) > 1:
            return parts
    return None


def published_pay(text, target, source):
    if source == "platsbanken":
        if text in SWEDISH_PAY:
            return ui_text(target, SWEDISH_PAY[text])
        if match := SWEDISH_GROSS.fullmatch(text):
            return ui_text(target, "Gross pay from {amount}, depending on professional experience and qualifications.",
                           amount=match["amount"])
    match = PAY.fullmatch(text)
    if not match:
        return None
    period = match["period"]
    if period is None:
        return text  # A monetary figure alone does not establish a pay period.
    template = PERIODS.get(period.casefold())
    if not template:
        return None
    if target == "en" and period.isascii():
        return text
    return ui_text(target, template, amount=match["amount"])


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
        return text if target == catalog["language"] else messages[target].format(original=text, **values)
    return None


def swedish_date_notice(text, target):
    for pattern, message in SWEDISH_DATE_NOTICES:
        match = pattern.fullmatch(text)
        if not match:
            continue
        dates = {}
        try:
            for name, value in match.groupdict().items():
                day, month, year = value.split()
                dates[name] = date(int(year), SWEDISH_MONTHS[month], int(day))
        except ValueError:
            return None
        if "end" in dates and dates["end"] < dates["start"]:
            return None
        return ui_text(target, message, **{k: format_date(v, format="long", locale=formatting_locale(target))
                                          for k, v in dates.items()})
    return None


def published_description(text, target, source, employer=""):
    if value := employer_passage(text, target, source, employer):
        return value
    if source == "platsbanken":
        if text in VISA_SENTENCES:
            return text if target == "en" else VISA_SENTENCES[text][target]
        if heading := SWEDISH_HEADINGS.get(text.removesuffix(":")):
            return ui_text(target, heading) + (":" if text.endswith(":") else "")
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
