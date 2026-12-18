
from concurrent.futures import ThreadPoolExecutor


def test_concurrent_revisions_preserve_latest(
    client, create_key
):
    key = create_key("alder", "feed")

    def submit_revision(revision):
        event = {
            "event_id": f"concurrent-{revision}",
            "document_id": "concurrent-doc",
            "revision": revision,
            "operation": "upsert",
            "supplier": "Kite Bearings",
            "visibility": "operations",
            "excerpt": f"Payment terms: net {revision * 10} days."
        }

        return client.post(
            "/events",
            headers={"X-API-Key": key},
            json=event
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(submit_revision, 1)
        second = executor.submit(submit_revision, 2)

        responses = [first.result(), second.result()]

    assert all(response.status_code == 200 for response in responses)

    with __import__("psycopg").connect(
        "postgresql://synq:synq_local_password@localhost:5432/synq_test"
    ) as conn:
        row = conn.execute(
            """
            SELECT revision, excerpt
            FROM documents
            WHERE company = 'alder'
              AND document_id = 'concurrent-doc'
            """
        ).fetchone()

    assert row[0] == 2
    assert row[1] == "Payment terms: net 20 days."


def test_same_event_submitted_concurrently_is_applied_once(
    client, create_key
):
    """20 identical requests released at the same moment.

    Exactly one may apply the event; the other 19 must be retries, and only
    one row may exist in the events table.
    """
    import threading
    from collections import Counter

    import psycopg

    from tests.conftest import TEST_DATABASE_URL

    key = create_key("alder", "feed")
    event = {
        "event_id": "concurrent-same-event",
        "document_id": "concurrent-same-doc",
        "revision": 1,
        "operation": "upsert",
        "supplier": "Kite Bearings",
        "visibility": "operations",
        "excerpt": "Payment terms: net 30 days."
    }

    workers = 20
    barrier = threading.Barrier(workers)

    def submit_same_event(_):
        barrier.wait(timeout=30)  # release every request at the same moment
        return client.post(
            "/events",
            headers={"X-API-Key": key},
            json=event
        )

    with ThreadPoolExecutor(max_workers=workers) as executor:
        responses = list(executor.map(submit_same_event, range(workers)))

    http_codes = Counter(response.status_code for response in responses)
    statuses = Counter(response.json().get("status") for response in responses)

    with psycopg.connect(TEST_DATABASE_URL) as conn:
        event_rows = conn.execute(
            """
            SELECT count(*) FROM events
            WHERE company = 'alder' AND event_id = %s
            """,
            (event["event_id"],)
        ).fetchone()[0]

        document = conn.execute(
            """
            SELECT revision, withdrawn, excerpt
            FROM documents
            WHERE company = 'alder' AND document_id = %s
            """,
            (event["document_id"],)
        ).fetchone()

    # Visible with `pytest -s`: the evidence the brief asks for.
    print(
        f"\nHTTP codes: {dict(http_codes)}"
        f"\nStatuses:   {dict(statuses)}"
        f"\nEvent rows: {event_rows}"
        f"\nDocument:   {document}"
    )

    assert http_codes == {200: workers}
    assert statuses == {"applied": 1, "retry": workers - 1}
    assert event_rows == 1
    assert document == (1, False, "Payment terms: net 30 days.")
