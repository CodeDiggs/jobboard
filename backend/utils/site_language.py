import json
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from babel import Locale
from babel.languages import get_official_languages
from babel.numbers import format_decimal

CATALOGS = Path(__file__).resolve().parents[2] / "jobboard-frontend" / "src" / "i18n"
LANGUAGES = json.loads((CATALOGS / "languages.json").read_text(encoding="utf-8"))
COOKIE = "ijoboard.language"
LANGUAGE_VARY = "Cookie, Accept-Language, CF-IPCountry"


def match_language(tag):
    parts = tag.lower().replace("_", "-").split("-")
    if parts[0] == "zh":
        if "hans" in parts:
            return "zh-Hans"
        if "hant" in parts or {"tw", "hk", "mo"}.intersection(parts):
            return "zh-Hant"
        return "zh-Hans"
    return parts[0] if parts[0] in LANGUAGES else None


class ReadingLanguage(NamedTuple):
    choice: str | None
    automatic: str

    @property
    def effective(self):
        return self.choice or self.automatic


def automatic_language(country, accepted):
    # The hosting edge supplies the visitor's country. Unknown codes have no CLDR entry.
    local = [lang for tag in get_official_languages(country, regional=True, de_facto=True)
             if (lang := match_language(tag))]
    local_chinese = next((lang for lang in local if lang.startswith("zh-")), None)
    preferred = []
    excluded = set()
    for tag, quality in accepted:
        language = match_language(tag)
        if not language:
            continue
        if tag.lower() == "zh" and local_chinese:
            language = local_chinese
        if quality:
            preferred.append(language)
        else:
            excluded.add(language)
    for language in preferred:
        if language in local or (local_chinese and language.startswith("zh-")):
            return language
    for language in local:
        if language not in excluded:
            return language
    return preferred[0] if preferred else "en"


def reading_language(link_language=None):
    from flask import request
    choice = next((lang for lang in (request.cookies.get(COOKIE), link_language) if lang in LANGUAGES), None)
    return ReadingLanguage(choice, automatic_language(request.headers.get("CF-IPCountry", ""), request.accept_languages))


def save_reading_language(listings_endpoint, **route_values):
    from flask import abort, redirect, request, url_for
    language = request.form.get("lang")
    if language != "auto" and language not in LANGUAGES:
        abort(400)
    page = max(1, request.form.get("page", 1, type=int))
    region = request.form.get("region", "").strip() or None
    manual = language if language in LANGUAGES else None
    response = redirect(url_for(listings_endpoint, **route_values, page=page, region=region, lang=manual), 303)
    if manual:
        response.set_cookie(COOKIE, manual, max_age=31536000, samesite="Lax", secure=request.is_secure)
    else:
        response.delete_cookie(COOKIE, samesite="Lax", secure=request.is_secure)
    return response


@lru_cache(maxsize=len(LANGUAGES))
def messages(language):
    if language == "en":
        return {}
    return json.loads((CATALOGS / "messages" / (language + ".json")).read_text(encoding="utf-8"))


@lru_cache(maxsize=len(LANGUAGES))
def formatting_locale(language):
    return Locale.parse(language, sep="-")


def listing_count(language, count):
    form = formatting_locale(language).plural_form(count)
    key = {"one": "{count} listing", "few": "{count} listings (few)"}.get(form, "{count} listings")
    return ui_text(language, key, count=count)


def ui_text(language, message, **values):
    template = messages(language).get(message, message)
    for key in ("count", "page", "pages", "visible", "total"):
        if isinstance(values.get(key), int):
            values[key] = format_decimal(values[key], locale=formatting_locale(language))
    return template.format(**values)
