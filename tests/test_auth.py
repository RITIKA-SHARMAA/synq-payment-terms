
EVENT = {
    "event_id": "auth-event-1",
    "document_id": "auth-doc-1",
    "revision": 1,
    "operation": "upsert",
    "supplier": "Kite Bearings",
    "visibility": "operations",
    "excerpt": "Payment terms: net 30 days."
}

QUESTION = {
    "supplier": "Kite Bearings",
    "question": "What are the payment terms?"
}


def test_missing_api_key_returns_401(client, db_connection):
    events_response = client.post("/events", json=EVENT)
    answers_response = client.post("/answers", json=QUESTION)

    assert events_response.status_code == 401
    assert answers_response.status_code == 401


def test_unknown_api_key_returns_401(client, db_connection):
    headers = {"X-API-Key": "not-a-real-key"}

    events_response = client.post("/events", headers=headers, json=EVENT)
    answers_response = client.post("/answers", headers=headers, json=QUESTION)

    assert events_response.status_code == 401
    assert answers_response.status_code == 401


def test_missing_api_key_does_not_change_state(client, db_connection):
    client.post("/events", json=EVENT)

    events = db_connection.execute("SELECT count(*) FROM events").fetchone()[0]
    documents = db_connection.execute("SELECT count(*) FROM documents").fetchone()[0]

    assert (events, documents) == (0, 0)
