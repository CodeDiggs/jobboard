"""Use the real anonymous acceptance flow in application feature fixtures."""


def agreed_client(app):
    client = app.test_client()
    terms = client.get("/terms?format=json&lang=en").get_json()
    result = client.post("/agreement", json={"decision": "accept", "agree": True, "lang": "en",
                                             "edition": terms["edition"], "challenge": terms["challenge"]})
    assert result.status_code == 200, result.get_data(as_text=True)
    return client
