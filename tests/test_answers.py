
def ingest(client, key, event):
    return client.post(
        "/events",
        headers={"X-API-Key": key},
        json=event
    )


def ask(client, key, supplier):
    return client.post(
        "/answers",
        headers={"X-API-Key": key},
        json={
            "supplier": supplier,
            "question": "What are the payment terms?"
        }
    )


def make_document(event_id, document_id, supplier, visibility, excerpt):
    return {
        "event_id": event_id,
        "document_id": document_id,
        "revision": 1,
        "operation": "upsert",
        "supplier": supplier,
        "visibility": visibility,
        "excerpt": excerpt
    }


def test_answer_extracts_payment_terms(client, create_key):
    feed = create_key("alder", "feed")
    ops = create_key("alder", "ops")

    event = make_document(
        "answer-1", "doc-1", "Kite Bearings",
        "operations", "Payment terms: net 30 days."
    )
    ingest(client, feed, event)

    response = ask(client, ops, "Kite Bearings")

    assert response.status_code == 200
    assert response.json()["status"] == "answered"
    assert response.json()["net_days"] == 30
    assert response.json()["citations"][0]["document_id"] == "doc-1"


def test_no_payment_evidence(client, create_key):
    feed = create_key("alder", "feed")
    ops = create_key("alder", "ops")

    event = make_document(
        "answer-2", "doc-2", "Kite Bearings",
        "operations", "Supplier agreement is active."
    )
    ingest(client, feed, event)

    response = ask(client, ops, "Kite Bearings")

    assert response.json() == {
        "status": "insufficient_evidence",
        "net_days": None,
        "citations": []
    }


def test_conflicting_payment_terms(client, create_key):
    feed = create_key("alder", "feed")
    finance = create_key("alder", "finance")

    first = make_document(
        "answer-3", "doc-3", "Kite Bearings",
        "operations", "Payment terms: net 30 days."
    )
    second = make_document(
        "answer-4", "doc-4", "Kite Bearings",
        "finance", "Payment terms: net 45 days."
    )

    ingest(client, feed, first)
    ingest(client, feed, second)

    response = ask(client, finance, "Kite Bearings")

    assert response.json()["status"] == "conflicting_evidence"
    assert response.json()["net_days"] is None
    assert len(response.json()["citations"]) == 2


def test_operations_cannot_see_finance_documents(client, create_key):
    feed = create_key("alder", "feed")
    ops = create_key("alder", "ops")

    event = make_document(
        "answer-5", "doc-5", "Kite Bearings",
        "finance", "Payment terms: net 45 days."
    )
    ingest(client, feed, event)

    response = ask(client, ops, "Kite Bearings")

    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["citations"] == []


# ----------


def test_unknown_supplier_returns_insufficient_evidence(client, create_key):
    ops = create_key("alder", "ops")

    response = ask(client, ops, "Unknown Supplier")

    assert response.status_code == 200
    assert response.json() == {
        "status": "insufficient_evidence",
        "net_days": None,
        "citations": []
    }


def test_inaccessible_supplier_matches_unknown_supplier(client, create_key):
    feed = create_key("alder", "feed")
    ops = create_key("alder", "ops")

    event = make_document(
        "answer-6", "doc-6", "Restricted Supplier",
        "finance", "Payment terms: net 45 days."
    )
    ingest(client, feed, event)

    restricted = ask(client, ops, "Restricted Supplier")
    unknown = ask(client, ops, "Unknown Supplier")

    assert restricted.json() == unknown.json()


def test_invalid_payment_term_format_is_ignored(client, create_key):
    feed = create_key("alder", "feed")
    ops = create_key("alder", "ops")

    event = make_document(
        "answer-7", "doc-7", "Kite Bearings",
        "operations",
        "Payment terms: Net 30 days."
    )
    ingest(client, feed, event)

    response = ask(client, ops, "Kite Bearings")

    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["citations"] == []


def test_unsupported_question_is_rejected(client, create_key):
    ops = create_key("alder", "ops")

    response = client.post(
        "/answers",
        headers={"X-API-Key": ops},
        json={
            "supplier": "Kite Bearings",
            "question": "What is the supplier address?"
        }
    )

    assert response.status_code == 422
 