# Synq Procurement Service

A backend service that receives supplier document updates and answers questions about payment terms using the latest available document evidence.

The service is built with Python, FastAPI and PostgreSQL. It handles duplicate events, out-of-order revisions, withdrawals and conflicting information.

It also keeps company data separate and makes sure users only see documents allowed for their role.

## Live links

| Resource | Link |
|---|---|
| API documentation | [Swagger UI](https://synq-payment-terms-zedf.onrender.com/docs) |
| Health check | [Live health endpoint](https://synq-payment-terms-zedf.onrender.com/health) |
| OpenAPI specification | [API schema](https://synq-payment-terms-zedf.onrender.com/openapi.json) |
| Source code | [GitHub repository](https://github.com/RITIKA-SHARMAA/synq-payment-terms) |

The service is deployed on Render and uses Neon PostgreSQL. The free Render instance may sleep after inactivity, so the first request can take some time to respond.

## What does the service do?

The project has two main parts.

### 1. Receiving supplier documents — POST /events

Supplier document updates arrive as events.

Each event contains:
- Event ID
- Document ID
- Revision number
- Operation (`upsert` or `withdraw`)
- Supplier name
- Visibility
- Document excerpt

The service handles different situations:

- **New revision:** A higher revision replaces the current document.
- **Stale event:** An older revision is recorded but does not replace newer information.
- **Retry:** Receiving the same event again does not apply it twice.
- **Duplicate revision:** The same document revision with identical business information is recognized.
- **Conflict:** Reusing an event ID with different information, or submitting different information for the same document revision, returns HTTP 409.
- **Withdrawal:** A withdrawn document remains marked as withdrawn. An older delayed event cannot restore it.

The company is identified through the API key, not through the request body.

### 2. Answering payment-term questions — POST /answers

A reader can ask:

`What are the payment terms?`

The service checks the latest available documents for the requested supplier and searches for an exact line such as:

`Payment terms: net 30 days.`

It returns one of three results:

| Status | Meaning |
|---|---|
| `answered` | The visible documents agree on the payment terms. |
| `conflicting_evidence` | The visible documents contain different payment terms. |
| `insufficient_evidence` | No matching evidence is available. |

When an answer is available, the response includes the document ID, revision number and exact supporting line.

The service does not guess when documents disagree or when there is insufficient evidence.

## Authentication and data isolation

Every API key is associated with a company and a role in the `api_keys` table.

The service hashes the incoming key and looks up its identity in PostgreSQL.

There are two companies in the exercise:

- Alder
- Birch

And three roles:

| Role | Permissions |
|---|---|
| Feed | Can submit document events |
| Operations | Can ask questions about operations-visible documents |
| Finance | Can ask questions about operations and finance documents |

Company isolation is applied in database queries using the company associated with the authenticated key.

For example, an Alder reader cannot access Birch documents, even if both companies use the same supplier name or document ID.

Operations users cannot access finance-only documents. The service also avoids returning an older revision when the latest revision is not visible to that reader.

## Architecture

The request flow is:

1. A client sends an HTTP request with an API key.
2. FastAPI receives the request.
3. Authentication identifies the company and role.
4. Pydantic validates the request body.
5. The relevant business logic runs.
6. PostgreSQL processes the database operations.
7. The API returns the result.

For event ingestion, the event record and document update happen in one database transaction.

PostgreSQL advisory locks are acquired in a consistent order to protect event IDs and documents when multiple requests arrive simultaneously.

## Project structure

```text
synq-payment-terms/
│
├── app/
│   ├── main.py
│   ├── auth.py
│   ├── schemas.py
│   ├── ingest.py
│   ├── answers.py
│   ├── config.py
│   └── db.py
│
├── migrations/
│   └── 001_init.sql
│
├── scripts/
│   ├── migrate.py
│   ├── create_api_key.py
│   ├── gen_keys.py
│   └── replay.py
│
├── tests/
│   ├── conftest.py
│   ├── test_events.py
│   ├── test_answers.py
│   ├── test_auth.py
│   ├── test_isolation.py
│   └── test_concurrency.py
│
├── fixtures/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── README.md
├── ARCHITECTURE.md
└── OPERATIONS.md
```

### Important files

- `main.py`: Defines the API endpoints.
- `auth.py`: Checks API keys and identifies the caller.
- `schemas.py`: Validates incoming requests.
- `ingest.py`: Handles events, revisions, retries, conflicts and withdrawals.
- `answers.py`: Finds payment-term evidence and prepares answers.
- `db.py`: Provides PostgreSQL connections.
- `001_init.sql`: Creates the database tables.
- `migrate.py`: Applies database migrations.
- `create_api_key.py`: Creates API credentials and stores their hashes.
- `replay.py`: Sends events from a JSONL fixture to the API.
- `tests/`: Contains automated tests for the main behaviors.

## Technology used

| Technology | Why it is used |
|---|---|
| Python | Main programming language |
| FastAPI | API framework |
| Pydantic | Request validation |
| PostgreSQL | Persistent data storage |
| Psycopg | Python-to-PostgreSQL connection |
| Docker | Containerization |
| Pytest | Automated testing |
| HTTPX | API testing |
| Neon | Hosted PostgreSQL database |
| Render | Application deployment |

## Running locally

Requirements: Python 3.13 and Docker Desktop.

Clone the repository:

```bash
git clone https://github.com/RITIKA-SHARMAA/synq-payment-terms.git
cd synq-payment-terms
```

Create and activate a virtual environment:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the environment file:

```bash
cp .env.example .env
```

Start PostgreSQL:

```bash
docker compose up -d db
```

Apply the database migration:

```bash
set -a
source .env
set +a
python scripts/migrate.py
```

Start the API:

```bash
uvicorn app.main:app --reload
```

Open:

`http://localhost:8000/docs`

## Running tests

The test suite uses a separate PostgreSQL database named `synq_test`.

Create it if it does not exist:

```bash
docker exec -it synq-postgres psql -U synq -d postgres -c "CREATE DATABASE synq_test;"
```

Apply the migration to the test database:

```bash
MIGRATION_DATABASE_URL=postgresql://synq:synq_local_password@localhost:5432/synq_test python scripts/migrate.py
```

Run the tests:

```bash
pytest -v
```

### Test coverage

The 24 automated tests cover:

- Event creation and updates.
- Repeated event submissions.
- Stale revisions.
- Duplicate and conflicting revisions.
- Document withdrawals and restoration.
- Invalid requests.
- Authentication failures.
- Company-level data isolation.
- Operations and Finance visibility.
- Payment-term extraction.
- Conflicting and insufficient evidence.
- Concurrent requests.

**Latest local test result: 24 passed.**

The same-event concurrency test sends 20 requests simultaneously. The observed result was:

```text
HTTP codes: {200: 20}
Statuses:   {'retry': 19, 'applied': 1}
Event rows: 1
Document:   (1, False, 'Payment terms: net 30 days.')
```

This verifies that one request applies the event and the remaining requests are treated as retries.

## Database and deployment

The application is deployed on Render and uses Neon PostgreSQL.

Two Neon connection URLs are used:

- `DATABASE_URL`: Pooled connection for the running application.
- `MIGRATION_DATABASE_URL`: Direct connection for running SQL migrations.

The application uses transaction-scoped PostgreSQL advisory locks. It does not depend on session-level locks, which is important when using Neon connection pooling.

Database credentials and API keys are supplied through environment variables. They are not committed to GitHub.

The Docker image can be built locally using:

```bash
docker build -t synq-app .
```

Render builds and deploys the application from the connected GitHub repository.

## Current deployment verification

The following checks have been performed against the deployed application:

- Render deployment completed successfully.
- `/health` returned HTTP 200 with `{"status":"ok"}`.
- `/docs` displayed all four API endpoints.
- `/whoami` returned HTTP 200 and correctly identified an Alder feed credential.

The original exercise fixture has not yet been replayed against the deployed database because the original `events.jsonl` file is not currently present in the project.

## Design decisions and limitations

- Payment-term extraction uses a strict line pattern instead of an LLM. This keeps answers predictable and tied to exact evidence.
- Database transactions and advisory locks protect event processing when requests overlap.
- Swagger UI is used to explore and test the backend; a separate frontend was not required by the exercise.
- Only the specified payment-terms question is supported.
- API keys are created through an administrative script; there is no key-management interface.
- Rate limiting is not implemented.
- The original fixture replay and full deployed end-to-end verification remain outstanding.

## AI assistance

AI coding assistants were used for planning, explanations and implementation support during the exercise. I reviewed the implementation, ran the automated tests, checked the concurrency results against PostgreSQL, and verified the deployed health and authentication endpoints.

I am prepared to explain the implementation decisions and make changes to the code during a live review.
