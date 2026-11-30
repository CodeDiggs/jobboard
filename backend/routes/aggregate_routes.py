from flask import Blueprint
from routes.job_routes import listing_response

aggregate_bp = Blueprint("aggregate", __name__)


@aggregate_bp.get("/all")
def aggregate_all():
    return listing_response()
