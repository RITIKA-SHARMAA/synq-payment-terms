
def test_company_data_isolation(client, create_key):
    alder_feed = create_key("alder", "feed")
    alder_ops = create_key("alder", "ops")
    birch_feed = create_key("birch", "feed")
    birch_ops = create_key("birch", "ops")

    birch_event = {
        "event_id": "birch-event-1",
        "document_id": "birch-doc-1",
        "revision": 1,
        "operation": "upsert",
        "supplier": "Kite Bearings",
        "visibility": "operations",
        "excerpt": "Payment terms: net 60 days."
    }

    response = client.post(
        "/events",
        headers={"X-API-Key": birch_feed},
        json=birch_event
    )
    assert response.json()["status"] == "applied"

    birch_answer = client.post(
        "/answers",
        headers={"X-API-Key": birch_ops},
        json={
            "supplier": "Kite Bearings",
            "question": "What are the payment terms?"
        }
    )
    assert birch_answer.json()["net_days"] == 60

    alder_answer = client.post(
        "/answers",
        headers={"X-API-Key": alder_ops},
        json={
            "supplier": "Kite Bearings",
            "question": "What are the payment terms?"
        }
    )

    assert alder_answer.json() == {
        "status": "insufficient_evidence",
        "net_days": None,
        "citations": []
    }


def test_feed_cannot_read_answers(client, create_key):
    feed = create_key("alder", "feed")

    response = client.post(
        "/answers",
        headers={"X-API-Key": feed},
        json={
            "supplier": "Kite Bearings",
            "question": "What are the payment terms?"
        }
    )

    assert response.status_code == 403
