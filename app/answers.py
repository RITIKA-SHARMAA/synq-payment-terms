"""POST /answers: finds payment-term evidence in the documents the reader is allowed to see."""

import re
from app.db import get_connection


PAYMENT_PATTERN = re.compile(r"Payment terms: net ([0-9]+) days\.")


def answer_payment_terms(company, role, supplier):

    allowed = (
        ["operations", "finance"]
        if role == "finance"
        else ["operations"]
    )

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT document_id, revision, excerpt
            FROM documents
            WHERE company = %s
              AND withdrawn = FALSE
              AND lower(trim(supplier)) = lower(trim(%s))
              AND visibility = ANY(%s)
            ORDER BY document_id
            """,
            (company, supplier, allowed)
        ).fetchall()

    citations = []

    for document_id, revision, excerpt in rows:
        for line in excerpt.splitlines():
            match = PAYMENT_PATTERN.fullmatch(line)

            if match:
                days = int(match.group(1))

                if days > 0:
                    citations.append({
                        "document_id": document_id,
                        "revision": revision,
                        "line": line
                    })

    values = {
        int(PAYMENT_PATTERN.fullmatch(c["line"]).group(1))
        for c in citations
    }

    if not citations:
        return {
            "status": "insufficient_evidence",
            "net_days": None,
            "citations": []
        }

    if len(values) > 1:
        return {
            "status": "conflicting_evidence",
            "net_days": None,
            "citations": citations
        }

    return {
        "status": "answered",
        "net_days": values.pop(),
        "citations": citations
    }
