from flask import Blueprint
from routes.job_routes import listing_response

japanjobs_bp = Blueprint("japanjobs", __name__)


@japanjobs_bp.get("/jobs")
def get_japanjobs_jobs():
    return listing_response("jobsinjapan")
