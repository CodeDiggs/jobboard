"""The public privacy notice. Reading it records nothing."""
from flask import Blueprint, current_app, make_response

privacy = Blueprint("privacy", __name__)

# The date the text below was last changed. Update it with any change to app/templates/privacy.html.
UPDATED = "December 23, 2026"


@privacy.get("/privacy")
def notice():
    response = make_response(current_app.jinja_env.get_template("privacy.html").render(updated=UPDATED))
    response.headers["Content-Language"] = "en"
    response.cache_control.public = True
    response.cache_control.max_age = 300
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
    )
    return response
