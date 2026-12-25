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
_PHONE = re.compile(r"(?:(?:tel|phone|fax|mobile|whatsapp|call)\.?\s*:?\s*)?\+?\(?\d[\d\s().\-/]{6,}\d", re.I)
_SPACE = re.compile(r"\s+")


def excerpt(text, limit=EXCERPT_CHARS):
    """The opening of a description, without email addresses, web addresses or phone numbers, cut at a word."""
    if not text:
        return ""
    clean = _EMAIL.sub(" ", text)
    clean = _URL.sub(" ", clean)
    clean = _PHONE.sub(lambda m: m.group(0) if _looks_like_year_or_amount(m.group(0)) else " ", clean)
    clean = _SPACE.sub(" ", clean).strip()
    clean = re.sub(r"\s+([.,;:!?])", r"\1", clean)
    clean = re.sub(r"([.,;:])(?:\s*[.,;:])+", r"\1", clean)
    if len(clean) <= limit:
        return clean
    cut = clean[:limit + 1]
    space = cut.rfind(" ")
    cut = cut[:space] if space > limit * 0.6 else cut[:limit]
    return cut.rstrip(" ,.;:-–—") + "…"


def _looks_like_year_or_amount(value):
    """Keep dates, ranges and amounts (2027-2028, 40,000 - 50,000). A phone number has a marker such as +, a
    bracket or "tel", or 9 to 15 digits without thousands commas."""
    if re.search(r"[+()]|tel|phone|fax|mobile|whatsapp|call", value, re.I):
        return False
    digits = len(re.sub(r"\D", "", value))
    return not (9 <= digits <= 15 and "," not in value)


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
