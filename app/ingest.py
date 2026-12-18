"""POST /events: records each feed event and updates the current document state in one transaction."""

from app.db import get_connection
from psycopg.types.json import Jsonb


class IngestConflict(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def ingest_event(company, event):
    payload = event.model_dump(exclude_unset=True)

    with get_connection() as conn:

        # 1. Lock this event ID first.
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (f"event:{company}:{event.event_id}",)
        )

        # 2. Lock this document second.
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (f"document:{company}:{event.document_id}",)
        )

        # 3. Check whether this event ID was already received.
        existing = conn.execute(
            """
            SELECT payload FROM events
            WHERE company = %s AND event_id = %s
            """,
            (company, event.event_id)
        ).fetchone()

        if existing:
            if existing[0] == payload:
                return "retry"
            raise IngestConflict("event_id_conflict")

        # 4. Check whether this document revision already exists.
        existing_revision = conn.execute(
            """
            SELECT payload FROM events
            WHERE company = %s
              AND document_id = %s
              AND revision = %s
            LIMIT 1
            """,
            (company, event.document_id, event.revision)
        ).fetchone()

        if existing_revision:
            old = existing_revision[0]
            fields = ("operation", "supplier", "visibility", "excerpt")

            if any(old.get(field) != payload.get(field) for field in fields):
                raise IngestConflict("revision_conflict")

            outcome = "duplicate_revision"

        else:
            # 5. Compare with the latest stored document revision.
            current = conn.execute(
                """
                SELECT revision FROM documents
                WHERE company = %s AND document_id = %s
                """,
                (company, event.document_id)
            ).fetchone()

            if current and event.revision < current[0]:
                outcome = "stale"

            else:
                outcome = "applied"

                # 6. Apply the new document state.
                if event.operation == "upsert":
                    conn.execute(
                        """
                        INSERT INTO documents
                        (company, document_id, revision, withdrawn,
                         supplier, visibility, excerpt)
                        VALUES (%s, %s, %s, FALSE, %s, %s, %s)
                        ON CONFLICT (company, document_id)
                        DO UPDATE SET
                            revision = EXCLUDED.revision,
                            withdrawn = FALSE,
                            supplier = EXCLUDED.supplier,
                            visibility = EXCLUDED.visibility,
                            excerpt = EXCLUDED.excerpt
                        """,
                        (
                            company, event.document_id, event.revision,
                            event.supplier, event.visibility, event.excerpt
                        )
                    )

                else:
                    conn.execute(
                        """
                        INSERT INTO documents
                        (company, document_id, revision, withdrawn,
                         supplier, visibility, excerpt)
                        VALUES (%s, %s, %s, TRUE, NULL, NULL, NULL)
                        ON CONFLICT (company, document_id)
                        DO UPDATE SET
                            revision = EXCLUDED.revision,
                            withdrawn = TRUE,
                            supplier = NULL,
                            visibility = NULL,
                            excerpt = NULL
                        """,
                        (company, event.document_id, event.revision)
                    )

        # 7. Record the event and its outcome.
        conn.execute(
            """
            INSERT INTO events
            (company, event_id, document_id, revision, payload, outcome)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                company,
                event.event_id,
                event.document_id,
                event.revision,
                Jsonb(payload),
                outcome
            )
        )

        return outcome
