"""Use the real anonymous acceptance flow in application feature fixtures."""


def signup(client, **form):
    """Signup form fields: accept the current Terms of Use and confirm the minimum age."""
    edition = client.get("/terms?format=json&lang=en").get_json()["edition"]
    return {"terms_edition": edition, "agree_terms": True, "minimum_age": True, "residence_country": "US",
            "lang": "en", **form}


def agreed_client(app):
    client = app.test_client()
    terms = client.get("/terms?format=json&lang=en").get_json()
    result = client.post("/agreement", json={"decision": "accept", "agree": True, "lang": "en",
                                             "edition": terms["edition"], "challenge": terms["challenge"]})
    assert result.status_code == 200, result.get_data(as_text=True)
    return client


def ready_applicant():
    """Request job details as a signed-in job seeker with a résumé, who sees full listings and gated links."""
    from contextlib import contextmanager
    from unittest.mock import patch

    @contextmanager
    def signed_in_seeker():
        with patch("routes.job_routes.applicant_state", return_value=dict(
                applicant_ready=True, residence_closed=False, residence_required=False)), \
                patch("models.signed_in", return_value=True):
            yield
    return signed_in_seeker()
