from flask import Blueprint
from routes.job_routes import listing_response

indeed_bp = Blueprint("indeed", __name__)


@indeed_bp.get("/jobs")
def get_indeed_jobs():
    return listing_response("indeed")
