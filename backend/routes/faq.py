"""Public, read-only applicant guidance; never grants access to the job board."""
import json
from pathlib import Path

from flask import Blueprint, abort, current_app, make_response, redirect, request, url_for

from utils.faq_search import MAX_QUERY, search as search_items
from utils.site_language import COOKIE, LANGUAGES, LANGUAGE_VARY, reading_language, ui_text

faq = Blueprint("faq", __name__)
DATA = json.loads((Path(__file__).resolve().parents[1] / "data" / "faq.json").read_text(encoding="utf-8"))


@faq.get("/faq")
def directory():
    requested = request.args.get("lang")
    if requested is not None and requested not in LANGUAGES:
        abort(400)
    return render(requested)


@faq.post("/faq/search")
def search():
    """Search by POST so the words people type stay out of URLs and request logs. Nothing is stored."""
    requested = request.form.get("lang") or None
    if requested is not None and requested not in LANGUAGES:
        abort(400)
    query = " ".join((request.form.get("q") or "").split())[:MAX_QUERY]
    if not query:
        return redirect(url_for("faq.directory", lang=requested) if requested else url_for("faq.directory"), 303)
    return render(requested, query)


def render(requested, query=None):
    reader = reading_language()
    language = requested or reader.effective
    content_language = language if language in DATA["ui"] else "en"
    ui = DATA["ui"][content_language]
    fallback = DATA["fallbacks"].get(language)
    title = fallback[0] if fallback else ui["title"]
    results = search_items(DATA["sections"], query, content_language) if query else []
    # Match the visa directory: render explicit public data without invoking
    # Flask-Login context processors. Accounts use the separate JWT API.
    template = current_app.jinja_env.get_template("faq.html")
    response = make_response(template.render(
        language=language, content_language=content_language,
        title=title, ui=ui, fallback=fallback[1] if fallback else None,
        sections=DATA["sections"], languages=LANGUAGES,
        choice=requested or reader.choice, automatic=reader.automatic,
        query=query, results=results, max_query=MAX_QUERY, lang_param=requested,
        t=lambda key, **values: ui_text(language, key, **values),
        request=request,
    ))
    response.headers["Content-Language"] = language
    response.headers["Vary"] = LANGUAGE_VARY
    response.cache_control.private = True
    response.cache_control.no_store = True
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'self'; form-action 'self'; "
        "base-uri 'none'; frame-ancestors 'self'"
    )
    return response


@faq.post("/faq/language")
def choose_language():
    language = request.form.get("lang")
    if language != "auto" and language not in LANGUAGES:
        abort(400)
    response = redirect(url_for("faq.directory"), 303)
    response.cache_control.no_store = True
    if language == "auto":
        response.delete_cookie(COOKIE, samesite="Lax", secure=request.is_secure)
    else:
        response.set_cookie(COOKIE, language, max_age=31536000, samesite="Lax", secure=request.is_secure)
    return response
