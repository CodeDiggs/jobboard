"""Website-only Vietnam collection from Headcount Labs, shown with the required ODbL credit."""
from babel import Locale
from flask import Blueprint, abort, current_app, request

from extensions import db
from models import HeadcountOffer
from utils import headcount
from utils.site_language import LANGUAGE_VARY, reading_language, ui_text

headcount_website = Blueprint("headcount_website", __name__)
LICENSE = "https://headcountlabs.com/license/"

PAGE = """<!doctype html>
<html lang="{{ language }}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <link rel="stylesheet" href="/theme/palette.css">
  <link rel="stylesheet" href="/theme/publisher.css">
  <title>{{ t("Jobs in {place}", place=country) }} · Headcount Labs</title>
</head>
<body data-theme="{{ theme }}">
<main>
  <h1>{{ t("Jobs in {place}", place=country) }}</h1>
  <p class="credit">{{ credit }} <a href="{{ license }}" target="_blank" rel="noopener">ODbL 1.0</a></p>
  {% for job in jobs %}
  <article>
    <p class="company">{{ job.city }}</p>
    <h2><a href="{{ job.posting_url }}" target="_blank" rel="noopener">{{ job.title }}</a></h2>
    {% if job.credit_text %}<p class="credit">{% if job.credit_link %}<a href="{{ job.credit_link }}" target="_blank" rel="noopener">{{ job.credit_text }}</a>{% else %}{{ job.credit_text }}{% endif %}</p>{% endif %}
    <a href="{{ job.apply_url }}" target="_blank" rel="noopener">{{ t("Apply on original site") }}</a>
  </article>
  {% else %}<p>{{ t("No current listings") }}</p>{% endfor %}
</main>
</body>
</html>
"""


@headcount_website.get("/boards/headcount/VN")
def vacancies():
    if not headcount.enabled():
        abort(404)
    language = reading_language(request.args.get("lang")).effective
    rows = headcount.distinct_offers(db.session.scalars(headcount.visible().order_by(
        HeadcountOffer.posted.desc().nulls_last(), HeadcountOffer.title, HeadcountOffer.job_id)).all())[:200]
    return current_app.jinja_env.from_string(PAGE).render(
        jobs=rows, language=language, credit=headcount.CREDIT, license=LICENSE,
        country=Locale.parse(language, sep="-").territories["VN"],
        theme="dark" if request.args.get("theme") == "dark" else "light",
        t=lambda key, **values: ui_text(language, key, **values),
    ), {
        "Cache-Control": "no-store", "Vary": LANGUAGE_VARY,
        "Content-Security-Policy": "frame-ancestors 'self'", "X-Robots-Tag": "noindex, noarchive",
    }
