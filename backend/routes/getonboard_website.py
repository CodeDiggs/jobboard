from babel import Locale
from flask import Blueprint, abort, current_app, request

from extensions import db
from models import GetOnBoardOffer
from utils.getonboard import MARKETS, offers_for
from utils.site_language import LANGUAGES, LANGUAGE_VARY, listing_count, reading_language, save_reading_language, ui_text

getonboard_website = Blueprint("getonboard_website", __name__)
PAGE_SIZE = 12


@getonboard_website.get("/boards/technology/<market>")
def vacancies(market):
    if market not in MARKETS:
        abort(404)
    try:
        page = int(request.args.get("page", "1"))
    except ValueError:
        abort(400)
    if page < 1:
        abort(400)
    city = request.args.get("region", "").strip()
    query = offers_for(market, city)
    total = db.session.scalar(query.with_only_columns(db.func.count(GetOnBoardOffer.key)))
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(page, pages)
    rows = db.session.scalars(query.order_by(GetOnBoardOffer.published.desc(), GetOnBoardOffer.key)
                              .limit(PAGE_SIZE).offset((page - 1) * PAGE_SIZE))
    reader = reading_language(request.args.get("lang"))
    language = reader.effective
    country = Locale.parse(language, sep="-").territories[market]
    template = current_app.jinja_env.get_template("getonboard.html")
    return template.render(market=market, country=country, city=city, languages=LANGUAGES,
                           rows=rows, total=total, page=page, pages=pages, reader=reader, language=language,
                           listing_count=lambda n: listing_count(language, n),
                           t=lambda key, **values: ui_text(language, key, **values)), {
        "Cache-Control": "no-store", "Vary": LANGUAGE_VARY, "Content-Security-Policy": "frame-ancestors 'none'",
    }


@getonboard_website.post("/boards/technology/<market>/language")
def choose_language(market):
    if market not in MARKETS:
        abort(404)
    return save_reading_language(".vacancies", market=market)
