import json
from functools import lru_cache
from pathlib import Path

from flask import request

CATALOGS = Path(__file__).resolve().parents[2] / "jobboard-frontend" / "src" / "i18n"
LANGUAGES = json.loads((CATALOGS / "languages.json").read_text(encoding="utf-8"))
COOKIE = "ijoboard.language"


def match_language(tag):
    parts = tag.lower().replace("_", "-").split("-")
    if parts[0] == "zh":
        if "hans" in parts:
            return "zh-Hans"
        if "hant" in parts or {"tw", "hk", "mo"}.intersection(parts):
            return "zh-Hant"
        return "zh-Hans"
    return parts[0] if parts[0] in LANGUAGES else None


def site_language():
    for explicit in (request.args.get("lang"), request.cookies.get(COOKIE)):
        if explicit in LANGUAGES:
            return explicit
    for tag, quality in request.accept_languages:
        language = match_language(tag)
        if quality and language:
            return language
    return "en"


@lru_cache(maxsize=len(LANGUAGES))
def messages(language):
    if language == "en":
        return {}
    return json.loads((CATALOGS / "messages" / (language + ".json")).read_text(encoding="utf-8"))


def ui_text(language, message, **values):
    return messages(language).get(message, message).format(**values)
