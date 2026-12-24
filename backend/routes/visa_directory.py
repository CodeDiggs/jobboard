"""Local, read-only visa pages and a public standards-based subscription."""
import json
import time
from hashlib import sha256
import unicodedata
from datetime import datetime, timezone
from xml.etree import ElementTree as ET

from flask import Blueprint, Response, abort, current_app, redirect, request, url_for

from utils.countries import COUNTRIES, find_country
from utils.reader_pages import reader_content_policy
from utils.site_language import CATALOGS, COOKIE, LANGUAGES, formatting_locale, reading_language, ui_text
from utils.visa_monitor import DATA, GUIDES, origin_holds, origin_of, read_public_state
from utils.visa_release import release_edition

visa = Blueprint("visa", __name__)
UI = json.loads((CATALOGS / "visa_ui.json").read_text(encoding="utf-8"))
ORIGIN = "https://ijoboard.com"
ATOM = "http://www.w3.org/2005/Atom"
ET.register_namespace("", ATOM)
VISA_EDITION = release_edition()
# Reviewed whole-section translations beyond the English and Vietnamese guide
# text. A section is shown translated only when an entry is marked reviewed and
# was made from exactly the English now shown; otherwise it stays in English.
TRANSLATIONS = json.loads((DATA / "visa_translations.json").read_text(encoding="utf-8"))["languages"]


def english_digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def reviewed_translation(language, claim_id, english):
    entry = TRANSLATIONS.get(language, {}).get(claim_id)
    if entry and entry.get("reviewed") and entry.get("en_sha256") == english_digest(english):
        return entry
    return None


def country_name(code, language):
    country = COUNTRIES[code]
    return formatting_locale(language).territories.get(code, country.name)


def search_key(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
                   if c.isalnum())


def selected_country(value):
    country = find_country(value)
    if not country:
        abort(404)
    return country.code


def records(state, country=None):
    return sorted((dict(item, id=key) for key, item in state["updates"].items()
                   if not country or item["country"] == country),
                  key=lambda item: (item["published"], item["id"]), reverse=True)


def guide_status(code, state, holds=None):
    guide = GUIDES.get(code)
    if not guide:
        return {"status": "pending", "last_success": None, "sources": []}
    if holds is None:
        holds = origin_holds(state, time.time())
    sources = [dict(source, **{k: v for k, v in state["sources"].get(source["id"], {}).items()
                             if k in ("last_success", "last_attempt", "status", "error")})
               for source in guide["sources"]]
    for source in sources:
        if source.get("monitoring") == "manual":
            source["status"] = "manual"
        elif hold := holds.get(origin_of(source["url"])):
            # Preserve the manifest and actual attempt dates. Even a previously
            # successful sibling requires manual verification during a pause.
            resume = ("Access needs review before checks can resume." if hold["until"] is None
                      else "The monitor will wait for the retry interval to end.")
            source.update(status="manual", origin_hold=hold,
                          monitoring_reason=f"Automatic checks paused after {hold['reason']} on this site. {resume}")
    successes = [s.get("last_success") for s in sources]
    statuses = {s.get("status", "never") for s in sources}
    status = next((s for s in ("failed", "review", "manual", "never") if s in statuses), "checking")
    return {"status": status, "last_success": min(successes) if all(successes) else None, "sources": sources}


def page(mode, *, code=None, q="", country=None):
    reader = reading_language()
    language = reader.effective
    labels = UI[language]
    try:
        state = read_public_state(current_app)
    except (OSError, ValueError):
        current_app.logger.exception("Visa monitoring state unavailable")
        abort(503)
    holds = origin_holds(state, time.time())
    destinations = []
    for item in COUNTRIES.values():
        name = country_name(item.code, language)
        if q and not any(search_key(q) in search_key(n) for n in (name, item.code, *item.aliases)):
            continue
        destinations.append({"code": item.code, "name": name, "verified": item.code in GUIDES,
                             **guide_status(item.code, state, holds)})
    destinations.sort(key=lambda item: item["name"].casefold())
    guide = GUIDES.get(code)
    claims = []
    if guide:
        # This is a job site: the work section comes first, then the rest in
        # their editorial order.
        for claim in sorted(guide["claims"], key=lambda c: c["topic"] != "work"):
            versions = state["overrides"].get(claim["id"], [])
            today = datetime.now(timezone.utc).date().isoformat()
            applicable = [v for v in versions if not v["effective"] or v["effective"] <= today]
            upcoming = [v for v in versions if v["effective"] and v["effective"] > today]
            current = applicable[-1] if applicable else {"text": claim["text"], "reviewed": guide["verified"]}
            values = current["text"]
            translation = None if language in values else reviewed_translation(language, claim["id"], values["en"])
            claims.append(dict(claim, display=translation["text"] if translation else values.get(language, values["en"]),
                               content_language=language if translation or language in values else "en",
                               translated=bool(translation), english=values["en"],
                               verified=current["reviewed"],
                               upcoming=[dict(v, display=v["text"].get(language, v["text"]["en"]),
                                              content_language=language if language in v["text"] else "en")
                                         for v in upcoming]))
    updates = records(state, country)
    template = current_app.jinja_env.get_template("visa_directory.html")
    response = Response(template.render(mode=mode, labels=labels, language=language,
                         languages=LANGUAGES, choice=reader.choice, automatic=reader.automatic,
                         t=lambda key, **values: ui_text(language, key, **values),
                         destinations=destinations, code=code, q=q, country=country, guide=guide,
                         claims=claims, status=guide_status(code, state, holds) if code else None,
                         updates=updates, country_name=lambda c: country_name(c, language),
                         verified_count=len(GUIDES), total=len(COUNTRIES),
                         monitored_count=sum(guide_status(c, state, holds)["status"] == "checking" for c in GUIDES),
                         request=request), mimetype="text/html")
    response.headers["Content-Language"] = language
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = reader_content_policy(verify_account=True)
    response.vary.update(("Cookie", "Accept-Language", "CF-IPCountry"))
    return response


@visa.get("/boards/visas")
def directory():
    return page("directory", q=request.args.get("q", "")[:100])


@visa.get("/boards/visas/updates")
def updates():
    value = request.args.get("country")
    return page("updates", country=selected_country(value) if value else None)


@visa.get("/boards/visas/<code>")
def guide(code):
    return page("guide", code=selected_country(code))


@visa.post("/boards/visas/language")
def choose_language():
    language = request.form.get("lang")
    if language != "auto" and language not in LANGUAGES:
        abort(400)
    mode = request.form.get("mode")
    if mode == "guide":
        target = url_for("visa.guide", code=selected_country(request.form.get("code")))
    elif mode == "updates":
        country = request.form.get("country")
        target = url_for("visa.updates", country=selected_country(country) if country else None)
    else:
        target = url_for("visa.directory", q=request.form.get("q", "")[:100])
    response = redirect(target, 303)
    if language == "auto":
        response.delete_cookie(COOKIE, samesite="Lax", secure=request.is_secure)
    else:
        response.set_cookie(COOKIE, language, max_age=31536000, samesite="Lax", secure=request.is_secure)
    return response


@visa.get("/api/visa-directory")
def coverage():
    state = read_public_state(current_app)
    holds = origin_holds(state, time.time())
    return {"total": len(COUNTRIES), "verified": len(GUIDES),
            "destinations": [{"code": code, "name": c.name, "verified": code in GUIDES,
                              **guide_status(code, state, holds)} for code, c in sorted(COUNTRIES.items())],
            "published": len(state["updates"])}


@visa.get("/visa-updates.atom")
def atom():
    # A subscription reader cannot consent in a browser. Public, read-only feed
    # contains no job listings, personal data or raw publisher content.
    value = request.args.get("country")
    country = selected_country(value) if value else None
    items = records(read_public_state(current_app), country)
    self_url = ORIGIN + url_for("visa.atom", country=country)
    def add(node, name, text=None, **attrs):
        element = ET.SubElement(node, f"{{{ATOM}}}{name}", attrs)
        element.text = text
        return element
    root = ET.Element(f"{{{ATOM}}}feed", {"{http://www.w3.org/XML/1998/namespace}lang": "en"})
    add(root, "id", self_url)
    add(root, "title", "iJobBoard Visa Updates" + (" · " + country_name(country, "en") if country else ""))
    add(root, "subtitle", UI["en"]["disclaimer"])
    add(root, "updated", items[0]["published"] if items else "2026-12-09T00:00:00Z")
    author = add(root, "author")
    add(author, "name", "CodeDiggs LLC")
    add(root, "link", href=self_url, rel="self", type="application/atom+xml")
    add(root, "link", href=ORIGIN + url_for("visa.updates", country=country), rel="alternate")
    add(root, "link", href=ORIGIN + "/terms", rel="license")
    for item in items:
        entry = add(root, "entry")
        add(entry, "id", "urn:ijoboard:visa:" + item["id"])
        add(entry, "title", country_name(item["country"], "en") + " — " + item["summary"])
        add(entry, "updated", item["published"])
        add(entry, "published", item["published"])
        add(entry, "link", href=item["url"], rel="alternate")
        add(entry, "category", term=item["country"])
        add(entry, "summary", "\n".join((
            item["summary"], "Affected: " + item["affected"],
            "Announced: " + (item["announced"] or "Not established"),
            "Effective: " + (item["effective"] or "Not established"),
            "Official source: " + item["url"] + " (" + item["heading"] + ")",
            UI["en"]["disclaimer"], "Terms: " + ORIGIN + "/terms")))
    response = Response(ET.tostring(root, encoding="utf-8", xml_declaration=True),
                        mimetype="application/atom+xml")
    response.headers["X-Visa-Edition"] = VISA_EDITION
    if "__visa_probe" in request.args:
        # A deployment probe must observe the origin, not an old cached feed.
        response.cache_control.no_store = True
    else:
        response.cache_control.public = True
        response.cache_control.max_age = 300
    return response
