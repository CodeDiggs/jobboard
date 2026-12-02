"""Salary disclosures in the TaiwanJobs pay-method column."""
import re
from decimal import Decimal
from unicodedata import normalize

from utils.site_language import ui_text


REGULAR_PAY = re.compile(
    r"依學經歷[、,]證照核薪\s*\(\s*每月經常性薪資達\s*"
    r"(?P<number>(?:[1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*)(?:\.\d{1,2})?)\s*"
    r"(?P<unit>萬)?元(?:或)?以上\s*\)"
)


def regular_monthly_minimum(text):
    match = REGULAR_PAY.fullmatch(normalize("NFKC", text).strip()) if text else None
    if not match:
        return None
    amount = Decimal(match["number"].replace(",", ""))
    return amount * 10_000 if match["unit"] else amount


def pay_disclosure(text, target):
    amount = regular_monthly_minimum(text)
    if amount is None:
        return None
    if target == "zh-Hant":
        return text
    figure = f"{amount:,f}"
    if "." in figure:
        figure = figure.rstrip("0").rstrip(".")
    value = (figure.translate(str.maketrans(",.", ".,")) + " TWD") if target == "vi" else "TWD " + figure
    return ui_text(target, "Pay is based on education, experience and certifications. Regular monthly pay is at least {amount}.", amount=value)
