from time import time

from flask import Blueprint, abort, current_app, redirect, request, url_for

from extensions import db
from models import SolidOffer
from utils.listing_translation import translate_listings
from utils.site_language import COOKIE, LANGUAGES, site_language, ui_text
from utils.solid_jobs import country_count, visible_offers

solid_website = Blueprint("solid_website", __name__)


@solid_website.get("/boards/poland/solid-jobs")
def listings():
    """Serve the publisher's website-display grant as browsable HTML."""
    try:
        requested = int(request.args.get("page", "1"))
    except ValueError:
        abort(400)
    if requested < 1:
        abort(400)
    region = request.args.get("region", "").strip()
    total = country_count(region)
    pending = 0
    if not region:
        now = int(time())
        pending = db.session.scalar(db.select(db.func.count(SolidOffer.key)).where(
            SolidOffer.checked == 0, SolidOffer.starts <= now, SolidOffer.ends > now
        ))
    pages = max(1, (total + 23) // 24)
    page = min(requested, pages)
    offers = db.session.scalars(visible_offers(region).order_by(SolidOffer.starts.desc(), SolidOffer.key)
                                .limit(24).offset((page - 1) * 24)).all()
    language = site_language()
    cards = [{"title": offer.title, "link": offer.link, "company": offer.company,
              "location": ", ".join(place.city for place in offer.places)} for offer in offers]
    translate_listings(cards, language)
    template = current_app.jinja_env.get_template("solid_jobs.html")
    return template.render(offers=cards, total=total, pending=pending, pages=pages, page=page, region=region,
                           language=language, languages=LANGUAGES, t=lambda key, **v: ui_text(language, key, **v)), {
        "Cache-Control": "no-store", "Vary": "Cookie, Accept-Language", "X-Content-Type-Options": "nosniff",
    }


@solid_website.post("/boards/poland/solid-jobs/language")
def choose_language():
    lang = request.form.get("lang", "")
    if lang not in LANGUAGES:
        abort(400)
    response = redirect(url_for("solid_website.listings", page=request.form.get("page", 1, type=int),
                                region=request.form.get("region", "")), 303)
    response.set_cookie(COOKIE, lang, max_age=31536000, samesite="Lax", secure=request.is_secure)
    return response
