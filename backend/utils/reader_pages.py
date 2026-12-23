"""Appearance and browser policy for the board’s standalone reader pages."""
from flask import request, url_for


def reader_content_policy(*, verify_account=False):
    policy = ("default-src 'none'; style-src 'self'; script-src 'self'; "
              "img-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'self'")
    if verify_account:
        # A host and path source inherits the page's scheme, including behind the HTTPS proxy.
        policy += f"; connect-src {request.host}{url_for('auth.profile')}"
    return policy


def embedded_color_scheme():
    """A script-free first-party frame receives the effective scheme from its parent."""
    if request.headers.get("Sec-Fetch-Dest") == "iframe":
        scheme = request.args.get("theme")
        if scheme in ("dark", "light"):
            return scheme
    return None
