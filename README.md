# Synq Procurement Service

Backend-only Python service for ingesting supplier document events and answering payment-term questions with exact citations.

## Current status

Project scaffold created. The `/health` endpoint is available. Database schema, authentication, ingestion, answers, tests, and deployment wiring are the next implementation steps.

## Local setup

1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set local values.
4. Start PostgreSQL: `docker compose up -d db`
5. Run migrations: `python scripts/migrate.py` (to be implemented).
6. Start the API: `uvicorn app.main:app --reload`
7. Open `http://localhost:8000/docs`.

## Tests

Run `pytest` after the test suite is implemented.

## Fixture replay

Place Synq's `events.jsonl` in `fixtures/`. Replay command will be documented when `scripts/replay.py` is implemented.
