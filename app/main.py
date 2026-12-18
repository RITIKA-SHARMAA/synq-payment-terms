
from fastapi import FastAPI, Depends, HTTPException
import psycopg

from app.auth import get_current_user
from app.schemas import EventIn
from app.ingest import ingest_event, IngestConflict

from app.schemas import AnswerIn
from app.answers import answer_payment_terms

app = FastAPI(
    title="Synq Procurement Service",
    description="A backend service for supplier payment-term evidence.",
    version="0.1.0",
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/whoami")
def whoami(user: dict = Depends(get_current_user)):
    return user


@app.post("/events")
def receive_event(
    event: EventIn,
    user: dict = Depends(get_current_user)
):
    if user["role"] != "feed":
        raise HTTPException(
            status_code=403,
            detail="Only feed users can submit events"
        )

    try:
        status = ingest_event(user["company"], event)

        return {
            "status": status,
            "event_id": event.event_id,
            "document_id": event.document_id,
            "revision": event.revision
        }

    except IngestConflict as error:
        raise HTTPException(
            status_code=409,
            detail={"error": error.code}
        )

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="Database operation failed"
        )


@app.post("/answers")
def get_answer(
    request: AnswerIn,
    user: dict = Depends(get_current_user)
):
    if user["role"] == "feed":
        raise HTTPException(
            status_code=403,
            detail="Reader credentials required"
        )

    return answer_payment_terms(
        user["company"],
        user["role"],
        request.supplier
    )
