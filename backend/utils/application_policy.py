"""Launch setting for markets where applicants use the publisher's site."""
from flask import current_app

from utils.countries import country_code


def publisher_only(country):
    return current_app.config["JAPAN_PUBLISHER_APPLICATIONS_ONLY"] and country_code(country) == "JP"


def checkout_hold(order):
    if order.plan != "sponsor" and publisher_only(order.country):
        return "Direct Japan listings can be saved as drafts while the Japan launch review is open."
    return None
