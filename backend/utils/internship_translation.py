"""Explicit internship compensation and selected-field summaries.

These patterns translate the kind of payment and its recipient, rather than
treating 'paid' as a fee the applicant must pay. No employer text is copied
beyond the board's existing authorized fields.
"""
import json
import re
from pathlib import Path

TERMS = json.loads((Path(__file__).resolve().parents[1] / "data" /
                    "reviewed_internship_terms.json").read_text(encoding="utf-8"))
TITLE = re.compile(
    r"Stage bij de Nederlandse Ambassade (?:te|in) (?P<place>[^\W\d_][\w'’ -]{0,79})",
    re.I)
ALLOWANCE = re.compile(
    r"(?P<currency>EUR|USD|GBP|SEK|NOK|DKK|CZK|CAD|AUD|NZD|CHF|PLN|MYR|JPY|CNY|TWD|HKD|VND) "
    r"(?P<amount>[0-9]+(?:\.[0-9]+)?) per month \(internship allowance\)")
PAID = "Paid embassy internship."
ELIGIBILITY = ("Applicants must have Dutch nationality and remain enrolled at a recognized "
               "educational institution throughout the internship.")
REFERENCE = "See the employer’s notice for the specific course and language requirements."


def embassy_internship_title(text, target, source):
    if source != "werkenstages" or target not in TERMS:
        return None
    match = TITLE.fullmatch(text)
    if not match:
        return None
    # The feed has already verified the workplace; preserve its exact spelling.
    return TERMS[target]["title"].format(place=match["place"])


def internship_allowance(text, target):
    if target not in TERMS or not (match := ALLOWANCE.fullmatch(text)):
        return None
    if not float(match["amount"]) > 0:
        return None
    return text if target == "en" else TERMS[target]["allowance"].format(**match.groupdict())


def internship_summary(text, target, source):
    if target not in TERMS:
        return None
    words = TERMS[target]
    # The generic, unqualified compensation clause is safe across employers.
    if text == PAID:
        return words["paid"]
    # Only this board-authored, exact summary carries Dutch nationality and
    # enrollment facts. Do not infer them from an internship title or amount.
    if source == "werkenstages" and text == " ".join((PAID, ELIGIBILITY, REFERENCE)):
        return text if target == "en" else " ".join(words[key] for key in ("paid", "eligibility", "reference"))
    return None
