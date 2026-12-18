# Synq Procurement Service

A backend service that receives supplier document updates and answers one question, **"What are the payment terms?"**, from the latest documents, with the exact line as proof. If the documents disagree or there is no evidence, it says so instead of guessing.

Built with Python, FastAPI and PostgreSQL. Deployed on Render with a Neon database.

## Links

| | |
|---|---|
| Video walkthrough | [Watch on Google Drive](https://drive.google.com/file/d/1cM5eN1xEgRt87HLZJc668vcGGgmUjNbs/view?usp=sharing) |
| Live API (Swagger) | https://synq-payment-terms-zedf.onrender.com/docs |
| Health check | https://synq-payment-terms-zedf.onrender.com/health |
| OpenAPI schema | https://synq-payment-terms-zedf.onrender.com/openapi.json |

The service runs on Render's free plan, which sleeps when idle, so the first request can take a little while. Demo API keys are shared privately.

## What it does

**`POST /events`**: the feed sends document updates, one event per request. Only feed keys can call it.

| Situation | What happens | Response |
|---|---|---|
| Newer revision | Replaces the current document | `applied` |
| Older revision arrives late | Recorded, but changes nothing | `stale` |
| Same event sent again | Not applied twice | `retry` |
| New event ID, same revision and content | Recognised as a duplicate | `duplicate_revision` |
| Same event ID or revision with different content | Rejected | `409` |
| Withdraw | Document is hidden. An older event can't bring it back; a newer one can | `applied` |
| Invalid event, missing key, wrong role | Rejected, nothing saved | `422`, `401`, `403` |

**`POST /answers`**: a reader asks `{"supplier": "Kite Bearings", "question": "What are the payment terms?"}`. The service reads the latest version of each document that reader may see and looks for the exact line `Payment terms: net N days.`

| Status | Meaning |
|---|---|
| `answered` | All visible documents agree. Returns `net_days` and citations (document ID, revision, exact line). |
| `conflicting_evidence` | Visible documents disagree. Returns all citations and doesn't pick one. |
| `insufficient_evidence` | Nothing visible supports an answer. |

## Keeping companies and roles apart

- Each API key belongs to one company (Alder or Birch) and one role (feed, operations or finance). The key is hashed and looked up in the `api_keys` table; the plain key is never stored.
- The company comes only from the key, never from the request body. Every query filters by it, so Alder's `D1` and Birch's `D1` never mix.
- Operations readers see only `operations` documents. Finance readers see both. Feed keys can't read answers.
- Answers use only the latest revision of each document, so a reader can't fall back to an older version they were allowed to see.
- An unknown supplier and a hidden one get the same response, so nothing leaks.

## Keeping the data correct

- Each `/events` request is **one transaction**: the event record and the document update are saved together or not at all, so a failed request can be safely retried.
- Two **transaction-level advisory locks** (event ID first, then document, always in that order) stop simultaneous requests from clashing. A unique constraint on (company, event ID) is the final safety net.
- A withdrawn document keeps its row, marked `withdrawn = true`, so a late older event can't restore it.

## Project structure

```text
app/
  main.py             endpoints: /health, /whoami, /events, /answers
  auth.py             API key -> company + role
  schemas.py          request validation
  ingest.py           /events logic, in one transaction
  answers.py          /answers logic
  db.py, config.py    database connection and settings
migrations/
  001_init.sql        tables: events, documents, api_keys
scripts/
  migrate.py          applies each migration once
  create_api_key.py   creates a key and stores only its hash
  replay.py           sends fixtures/events.jsonl to /events
tests/                24 tests against a real PostgreSQL database
Dockerfile, docker-compose.yml, requirements.txt (pinned versions)
```

## Run locally

Needs Python 3.13 and Docker.

```bash
git clone https://github.com/RITIKA-SHARMAA/synq-payment-terms.git && cd synq-payment-terms
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
docker compose up -d db

# migrate the app database and the test database
set -a; source .env; set +a
python scripts/migrate.py
docker exec -it synq-postgres psql -U synq -d postgres -c "CREATE DATABASE synq_test;"
MIGRATION_DATABASE_URL=postgresql://synq:synq_local_password@localhost:5432/synq_test python scripts/migrate.py

# create an API key (printed once), then start the API at http://localhost:8000/docs
PYTHONPATH=. python scripts/create_api_key.py --company alder --role feed
uvicorn app.main:app --reload
```

To replay Synq's fixture, put `events.jsonl` in `fixtures/` and `ALDER_FEED_KEY` / `BIRCH_FEED_KEY` in `.env`:

```bash
python scripts/replay.py                                                          # local
python scripts/replay.py --base-url https://synq-payment-terms-zedf.onrender.com  # deployed
```

## Tests

```bash
pytest -v                             # all 24 tests
pytest -s tests/test_concurrency.py   # also prints the concurrency result
```

They cover new, stale, retried, duplicate and conflicting events; withdrawal and restore; invalid input; missing or wrong API keys; Alder/Birch isolation; operations vs finance visibility; answered, conflicting and insufficient evidence; and requests arriving at the same time.

The concurrency test sends the same event 20 times at once:

```text
HTTP codes: {200: 20}
Statuses:   {'retry': 19, 'applied': 1}
Event rows: 1
Document:   (1, False, 'Payment terms: net 30 days.')
```

One request applied it, the other 19 were treated as retries, and only one row was saved.

![24 tests passing](docs/screenshots/02-tests-passing.png)

## Deployment

- **Render** builds the Docker image from this repository and runs it.
- **Neon** hosts PostgreSQL. The app uses Neon's **pooled** connection (`DATABASE_URL`); migrations use the **direct** connection (`MIGRATION_DATABASE_URL`). Pooling is safe here because each request is a single transaction and the locks are transaction-scoped, so nothing depends on session state.
- **Secrets** (database URLs, API keys) live in Render's environment variables and in a local `.env` that git ignores. They are never committed.
- **Bad release?** Roll back to the previous deploy in Render. The database isn't touched, migrations only add tables, and the `events` table is only ever added to, so newly received records are not lost.

Checked on the deployed service:

- Render deploy succeeded.
- `/health` returned 200 with `{"status":"ok"}`.
- `/docs` shows all four endpoints.
- `/whoami` returned 200 and identified an Alder feed key. The key is looked up in Neon, so this proves the app reads the database.
- Neon has the migrated tables: `events`, `documents`, `api_keys` and `schema_migrations`.

**Swagger UI on Render**

![Swagger UI on Render](docs/screenshots/01-swagger-deployed.png)

**Render deploy and request logs**

![Render deploy and logs](docs/screenshots/03-render-deploy.png)

**Tables in Neon**

![Tables in Neon](docs/screenshots/04-neon-tables.png)

Not done yet: the original `events.jsonl` fixture hasn't been replayed against the deployed database, because the file isn't in the project yet.

## Design decisions and limitations

- Strict line matching instead of an LLM, so every answer is predictable and tied to exact evidence.
- Swagger is the interface; the exercise didn't need a frontend.
- Only the one payment-terms question is supported.
- API keys are created with a script; there is no admin page. A key can be switched off with `is_active`.
- No rate limiting or structured request logging yet.

[OPERATIONS.md](OPERATIONS.md) covers readiness checks, debugging after a deploy and how to verify an answer.

## AI assistance

AI coding assistants were used for planning, explanations and implementation support during the exercise. I reviewed the implementation, ran the automated tests, checked the concurrency results against PostgreSQL, and verified the deployed health and authentication endpoints.

I am prepared to explain the implementation decisions and make changes to the code during a live review.
