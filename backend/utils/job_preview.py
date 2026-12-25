"""What a signed-out visitor sees of a job: a short excerpt with contact details removed.

John (Dec 25, 2026): listing cards show the title, the location and the start of the description, which fades
out; opening a job asks the visitor to log in or create an account, and the full job is shown once signed in.
Where job seeker signup is closed (EU, EEA, UK, Vietnam), the visitor gets a note and a link to the job on the
publisher's site instead of a sign-in prompt.

A fade on the page hides nothing from the page source or the API, so signed-out responses carry only the
excerpt. The publisher's credit, source link and terms link stay public, as most source licences require.
"""
import re

from flask import current_app, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt import PyJWTError

from utils.application_policy import gate_source

EXCERPT_CHARS = 280

# Sources whose full text stays public without an account. Cariere.gov.md offers its vacancies as an embeddable
# widget under "all rights reserved", with no written reuse terms, so its listings are shown as supplied.
# Work in Belize, Get on Board and SOLID.Jobs are website collections outside Job rows and are never gated.
OPEN_DETAILS = frozenset({"carieremd"})

_EMAIL = re.compile(r"[\w.+-]+(?:@|\s*\[at\]\s*|\s+at\s+)[\w-]+(?:(?:\.|\s*\[dot\]\s*|\s+dot\s+)[\w-]+)+", re.I)
_URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|net|gov|edu|int|eu|io|info|biz|co|uk|de|fr|nl|es|it|"
                  r"se|no|fi|dk|ie|be|ch|at|cz|pl|lv|lt|ee|md|vn|jp|cn|tw|hk|sg|my|in|au|nz|ca|us|za|ke|gy|bb|cu|jo|is|"
                  r"im|je|mk|cv|gn|lk|tz|sn|cm|bq|cw|sx|bn|to)(?:/\S*)?\b", re.I)
# A run of digits with the separators people put inside phone numbers, amounts, dates and references.
_NUMBER = re.compile(r"\+?\(?\d[\d\s\u00a0\u202f().\-–/']*\d|\+?\d")
_SPACE = re.compile(r"\s+")
# Words that put a phone number next to them, in the languages of our largest markets.
_PHONE_LABEL = re.compile(r"(?:\b(?:tel|tél|tlf|telefon|telefón|telefono|teléfono|telephone|phone|ph|fax|mob|mobil|mobile|"
                          r"cell|whatsapp|viber|zalo|hotline|call|ring|kontakt|kontaktní|contact|đt|sđt|điện thoại)\b|電話|电话|携帯)"
                          r"[\s.:/\-–]*(?:č\.|nr\.?|no\.?|number|číslo|số)?[\s.:/\-–]*$", re.I)
# Pay: a currency or a pay period next to the number.
_MONEY_AFTER = re.compile(r"^\s*(?:,-|\.-)?\s*(?:kč|czk|korun|eur|euro|€|usd|\$|£|gbp|vnd|đ|₫|đồng|triệu|tr\b|tỷ|kr|sek|nok|dkk|"
                          r"zł|pln|huf|ft|¥|円|万|元|rmb|cny|sgd|myr|rm|aud|nzd|cad|chf|inr|₹|jpy|twd|hkd|ntd|nt\$|"
                          r"per\b|/\s*(?:h|hod|hr|hour|month|měs|year|rok|an|mes)|a (?:month|year|week|day|hour)|"
                          r"hrubého|hrubá|brutto|gross|net\b|k\b|mil\b|million|thousand|tis\b|tisíc|%)", re.I)
_MONEY_BEFORE = re.compile(r"(?:€|\$|£|¥|₫|₹|kč|czk|eur|usd|gbp|vnd|sek|nok|dkk|pln|chf|sgd|myr|rm|aud|nzd|cad|jpy|"
                           r"mzda|plat|odměna|salary|pay|wage|lương|thu nhập|gehalt|lohn|lön|salaire|salario|stipendio|"
                           r"pensja|wynagrodzenie|月給|年収|時給|日給|薪|from|od|do|up to|až|to)\s*:?\s*$", re.I)
# Reference and file numbers keep their digits.
_REFERENCE = re.compile(r"(?:\b(?:ref|reference|refnr|vacancy|job|req|code|id|č\.\s*j|čj|č|číslo|spis|zn|az|nr|no|n°|nº|"
                        r"mã|mã số|posting|competition|notice)\b|№|#)[\s.:/\-–]*[a-z]*[\s.:/\-–]*$", re.I)
_DATE = re.compile(r"\d{1,4}\s*[./\-]\s*\d{1,2}\s*[./\-]\s*\d{2,4}|\d{1,2}\.\s?\d{1,2}\.\s?\d{4}")
_YEAR = re.compile(r"(?:19|20)\d\d")
# 37 000, 150.000.000, 1,200,000, 1'500: a group of one to three digits, then groups of three.
_GROUPED = re.compile(r"\d{1,3}(?:([\s\u00a0\u202f.,'])\d{3})(?:\1\d{3})*(?:[.,]\d{1,2})?")
_RANGE = re.compile(r"\s*[\-–]\s*|\s+-\s+")


def excerpt(text, limit=EXCERPT_CHARS):
    """The opening of a description, without email addresses, web addresses or phone numbers, cut at a word."""
    if not text:
        return ""
    clean = _EMAIL.sub(" ", text)
    clean = _URL.sub(" ", clean)
    clean = _NUMBER.sub(lambda m: _numbers(m, clean), clean)
    # "Tel. 950 123 456 or +420 ..." leaves no dangling "Tel." or "SĐT:" behind.
    clean = _LABEL_BEFORE_GAP.sub(GAP, clean)
    # A sentence that began with the removed number starts again with a capital: "Ring 08-… för frågor." -> "För frågor."
    clean = _SENTENCE_GAP.sub(lambda m: m.group(1) + m.group(2).upper(), clean).replace(GAP, " ")
    clean = _SPACE.sub(" ", clean).strip()
    clean = re.sub(r"\s+([.,;:!?])", r"\1", clean)
    clean = re.sub(r"([.,;:])(?:\s*[.,;:])+", r"\1", clean)
    clean = clean.lstrip(" .,;:").rstrip(" ,;:")
    if len(clean) <= limit:
        return clean
    cut = clean[:limit + 1]
    space = cut.rfind(" ")
    cut = cut[:space] if space > limit * 0.6 else cut[:limit]
    return cut.rstrip(" ,.;:-–—") + "…"


GAP = "\x00"
_LABEL_BEFORE_GAP = re.compile(r"(?:\b(?:tel|tél|tlf|telefon|telefón|telefono|teléfono|telephone|phone|ph|fax|mob|mobil|mobile|cell|"
                               r"whatsapp|viber|zalo|hotline|call|ring|volejte|đt|sđt|điện thoại)\b|電話|电话|携帯|TEL)"
                               r"[\s.:/\-–]*(?:" + GAP + r"[\s,]*(?:or|nebo|hoặc|oder|ou|o|eller|lub|または)?[\s:]*)+", re.I)


_SENTENCE_GAP = re.compile(r"((?:^|[.!?])\s*)(?:" + GAP + r"[\s,;:]*)+(\w)")


def _numbers(match, text):
    """Decide each number in a run on its own: "TEL 03-1234-5678. 2027" keeps the year."""
    value, start = match.group(0), match.start()
    if _DATE.fullmatch(value.strip()) or not re.search(r"\d\.\s+\d", value):
        return value if _keep_number(value, text[max(0, start - 30):start], text[match.end():match.end() + 20]) else GAP
    out, offset = [], start
    for piece in re.split(r"(?<=\d)(\.\s+)(?=\d)", value):
        end = offset + len(piece)
        if re.match(r"\.\s+$", piece) or not piece:
            out.append(piece)
        else:
            keep = _keep_number(piece, text[max(0, offset - 30):offset], text[end:end + 20])
            out.append(piece if keep else GAP)
        offset = end
    return "".join(out)


def _keep_number(value, before, after):
    """Keep pay, dates, years and reference numbers; drop anything that could be a phone number.

    John's rule is that contact details don't show, so a number that is truly ambiguous goes."""
    value = value.strip()
    digits = len(re.sub(r"\D", "", value))
    if digits <= 4:
        return True                                   # years, hours, counts
    if _PHONE_LABEL.search(before):
        return False
    if value.startswith("+") or (value.startswith("(") and digits >= 6):
        return False
    if _DATE.fullmatch(value) or _REFERENCE.search(before):
        return True
    parts = [part for part in _RANGE.split(value) if part]
    if parts and all(_YEAR.fullmatch(part) for part in parts):
        return True                                   # 2027, 2026-2027
    if _MONEY_AFTER.match(after) or _MONEY_BEFORE.search(before):
        return True                                   # 37 000 - 45 000 Kč, Lương 150.000.000, $45,000
    if len(parts) > 1 and all(_GROUPED.fullmatch(part) or len(part) <= 3 for part in parts):
        return all(not re.search(r"\s", part) for part in parts)   # 40,000-50,000 stays; 603 123 - 456 goes
    if _GROUPED.fullmatch(value) and re.search(r"[.,']", value) and digits <= 8:
        return True                                   # 1,200,000 or 45.000; 603.123.456 could be a phone
    return digits <= 6


def excerpt_language(text, source=""):
    """The excerpt's language, so browsers and screen readers read it correctly, or None when unsure."""
    if not text:
        return None
    from utils.translation_text import PUBLISHER_TITLE_LANGUAGES
    hint = PUBLISHER_TITLE_LANGUAGES.get(source or "")
    try:
        from fast_langdetect import detect
        guesses = detect(" ".join(text.split()), model="lite", k=1)
    except Exception:  # noqa: BLE001 - a missing detector only loses the language mark
        guesses = []
    if guesses and guesses[0]["score"] >= 0.6:
        return guesses[0]["lang"].replace("_", "-")
    return hint


def reviewed_excerpt(row, text, target):
    """The excerpt from reviewed wording of the whole description in the reading language, if we have it.

    Only fixed, reviewed renderings count; model translation stays off."""
    if not text or not target:
        return None
    from utils.translation_text import fixed_translation, listing_field
    try:
        value = fixed_translation(listing_field(dict(row, description=text), "description"), target)
    except Exception:  # noqa: BLE001 - no reviewed wording means the original excerpt is shown
        return None
    return excerpt(value) if value and value != text else None


def gate_translation(result, text, target):
    """After translate_listings on a gated detail that carried the full text: keep only excerpts.

    A complete translation (all reviewed or fixed wording) is cut to an excerpt; a partial one is dropped,
    because its mixed pieces and character ranges point into the full text."""
    result["description"] = excerpt(text)
    result["excerpt_language"] = excerpt_language(result["description"], result.get("source"))
    translation = result.get("translation")
    if not translation:
        return result
    fields = translation.get("fields", {})
    for key in ("original_description_ranges", "qualification_subject_languages"):
        translation.pop(key, None)
    if "description" in fields:
        if "description" in translation.get("missing", []):
            fields.pop("description")
        else:
            fields["description"] = excerpt(fields["description"])
    return result


def details_gated(job):
    """Whether this job's full text needs an account: employers' own listings and account-gated sources."""
    if current_app.config.get("PUBLIC_PREVIEW"):
        return False
    if job.placement:
        return True
    source = job.origin and job.origin.source
    return bool(source) and source not in OPEN_DETAILS and gate_source(source)


def signed_in():
    """Any valid account, job seeker or employer, may read full listings."""
    if not request or not request.headers.get("Authorization"):
        return False
    try:
        verify_jwt_in_request(optional=True)
        return get_jwt_identity() is not None
    except (JWTExtendedException, PyJWTError):
        return False
