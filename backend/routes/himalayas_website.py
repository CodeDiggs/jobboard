from babel import Locale
from flask import Blueprint, abort, current_app, request

from extensions import db
from models import HimalayasOffer
from utils import himalayas
from utils.site_language import LANGUAGES, LANGUAGE_VARY, listing_count, reading_language, save_reading_language, ui_text

himalayas_website = Blueprint("himalayas_website", __name__)


@himalayas_website.get("/boards/remote/<market>")
def vacancies(market):
    if market not in himalayas.MARKETS or not himalayas.enabled():
        abort(404)
    reader = reading_language(request.args.get("lang"))
    language = reader.effective
    country = Locale.parse(language, sep="-").territories[market]
    rows = db.session.scalars(himalayas.visible_offers(market).order_by(
        HimalayasOffer.expires, HimalayasOffer.title, HimalayasOffer.guid)).all()
    template = current_app.jinja_env.get_template("himalayas.html")
    return template.render(rows=rows, market=market, country=country, reader=reader,
                           languages=LANGUAGES, language=language, embedded=request.args.get("embed") == "1",
                           count_label=listing_count(language, len(rows)),
                           t=lambda key, **values: ui_text(language, key, **values)), {
        "Cache-Control": "no-store", "Vary": LANGUAGE_VARY, "Content-Security-Policy": "frame-ancestors 'self'",
        "X-Robots-Tag": "noindex, noarchive",
    }


@himalayas_website.post("/boards/remote/<market>/language")
def choose_language(market):
    if market not in himalayas.MARKETS or not himalayas.enabled():
        abort(404)
    return save_reading_language(".vacancies", market=market)
