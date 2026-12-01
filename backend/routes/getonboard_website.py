from flask import Blueprint, abort, current_app, request

from extensions import db
from models import GetOnBoardOffer
from utils.countries import COUNTRIES
from utils.getonboard import MARKETS, offers_for
from utils.site_language import site_language, ui_text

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
    language = site_language()
    template = current_app.jinja_env.get_template("getonboard.html")
    return template.render(market=market, country=COUNTRIES[market].name, city=city,
                           rows=rows, total=total, page=page, pages=pages, language=language,
                           t=lambda key, **values: ui_text(language, key, **values)), {
        "Cache-Control": "no-store", "Vary": "Cookie, Accept-Language", "Content-Security-Policy": "frame-ancestors 'none'",
    }
