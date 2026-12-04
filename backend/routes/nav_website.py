from babel import Locale
from flask import Blueprint, abort, current_app, request

from extensions import db
from models import NavOffer
from utils import nav_feed
from utils.site_language import LANGUAGES, LANGUAGE_VARY, reading_language, save_reading_language, ui_text

nav_website = Blueprint("nav_website", __name__)


@nav_website.get("/boards/nav/SJ")
def vacancies():
    if not nav_feed.enabled():
        abort(404)
    reader = reading_language(request.args.get("lang"))
    lang = reader.effective
    rows = db.session.scalars(nav_feed.visible().order_by(NavOffer.city, NavOffer.title, NavOffer.uuid)).all()
    template = current_app.jinja_env.get_template("nav.html")
    return template.render(rows=rows, language=lang, reader=reader, languages=LANGUAGES,
                           country=Locale.parse(lang, sep="-").territories["SJ"],
                           t=lambda key, **values: ui_text(lang, key, **values)), {
        "Cache-Control": "no-store", "Vary": LANGUAGE_VARY, "Content-Security-Policy": "frame-ancestors 'self'",
        "X-Robots-Tag": "noindex, noarchive",
    }


@nav_website.post("/boards/nav/SJ/language")
def choose_language():
    if not nav_feed.enabled():
        abort(404)
    return save_reading_language(".vacancies")
