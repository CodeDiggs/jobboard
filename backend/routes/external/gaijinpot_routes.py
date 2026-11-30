from flask import Blueprint
from routes.job_routes import listing_response

gaijinpot_bp = Blueprint("gaijinpot", __name__)


@gaijinpot_bp.get("/jobs")
def gaijinpot_jobs():
    return listing_response("gaijinpot")
