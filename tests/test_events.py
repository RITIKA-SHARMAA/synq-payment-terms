
def submit(client, key, event):
    return client.post(
        "/events",
        headers={"X-API-Key": key},
        json=event
    )


def make_event(event_id, revision, excerpt="Payment terms: net 30 days."):
    return {
        "event_id": event_id,
        "document_id": "contract-test",
        "revision": revision,
        "operation": "upsert",
        "supplier": "Kite Bearings",
        "visibility": "operations",
        "excerpt": excerpt
    }


def test_event_applied(client, create_key):
    key = create_key("alder", "feed")

    response = submit(client, key, make_event("event-1", 1))

    assert response.status_code == 200
    assert response.json()["status"] == "applied"


def test_same_event_retry(client, create_key):
    key = create_key("alder", "feed")
    event = make_event("event-2", 1)

    first = submit(client, key, event)
    second = submit(client, key, event)

    assert first.json()["status"] == "applied"
    assert second.json()["status"] == "retry"


def test_stale_revision(client, create_key):
    key = create_key("alder", "feed")

    submit(client, key, make_event("event-3", 3))
    response = submit(client, key, make_event("event-4", 2))

    assert response.json()["status"] == "stale"


def test_revision_conflict(client, create_key):
    key = create_key("alder", "feed")

    submit(client, key, make_event("event-5", 1))

    changed = make_event(
        "event-6", 1, "Payment terms: net 60 days."
    )
    response = submit(client, key, changed)

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "revision_conflict"


def test_reader_cannot_ingest(client, create_key):
    key = create_key("alder", "ops")

    response = submit(client, key, make_event("event-7", 1))

    assert response.status_code == 403
    
    
    
    
# -------------
# missing event edge-case tests

def test_same_event_id_with_changed_payload(client, create_key):
    key = create_key("alder", "feed")

    submit(client, key, make_event("event-8", 1))

    changed = make_event(
        "event-8", 1, "Payment terms: net 60 days."
    )
    response = submit(client, key, changed)

    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "event_id_conflict"


def test_duplicate_revision_with_same_business_fields(client, create_key):
    key = create_key("alder", "feed")

    first = make_event("event-9", 1)
    second = make_event("event-10", 1)

    response1 = submit(client, key, first)
    response2 = submit(client, key, second)

    assert response1.json()["status"] == "applied"
    assert response2.json()["status"] == "duplicate_revision"


def test_withdrawal_followed_by_stale_update(client, create_key):
    key = create_key("alder", "feed")

    submit(client, key, make_event("event-11", 5))

    withdrawal = {
        "event_id": "event-12",
        "document_id": "contract-test",
        "revision": 6,
        "operation": "withdraw"
    }
    response1 = submit(client, key, withdrawal)

    stale_update = make_event("event-13", 4)
    response2 = submit(client, key, stale_update)

    assert response1.json()["status"] == "applied"
    assert response2.json()["status"] == "stale"


def test_higher_revision_restores_withdrawn_document(client, create_key):
    key = create_key("alder", "feed")

    withdrawal = {
        "event_id": "event-14",
        "document_id": "contract-test",
        "revision": 1,
        "operation": "withdraw"
    }
    submit(client, key, withdrawal)

    restored = make_event(
        "event-15", 2, "Payment terms: net 75 days."
    )
    response = submit(client, key, restored)

    assert response.json()["status"] == "applied"

    with __import__("psycopg").connect(
        "postgresql://synq:synq_local_password@localhost:5432/synq_test"
    ) as conn:
        row = conn.execute(
            """
            SELECT revision, withdrawn, excerpt
            FROM documents
            WHERE company = 'alder'
              AND document_id = 'contract-test'
            """
        ).fetchone()

    assert row == (2, False, "Payment terms: net 75 days.")

