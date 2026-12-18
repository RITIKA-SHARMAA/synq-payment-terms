
# Synq Backend – Architecture and Data Flow

## 1. What are we building?

A Python backend service that receives supplier document updates, stores them in PostgreSQL and answers questions about payment terms.

The system must handle:
- Multiple companies.
- Different user roles.
- Duplicate requests and retries.
- Out-of-order document revisions.
- Document withdrawals.
- Conflicting information.
- Concurrent requests.
- Restricted document visibility.

## 2. Technology and its responsibilities

| Component | Responsibility |
|---|---|
| FastAPI | Receives HTTP requests and exposes endpoints |
| Uvicorn | Runs the FastAPI application |
| Pydantic | Validates incoming JSON |
| Python | Implements application logic |
| Psycopg | Connects Python to PostgreSQL |
| PostgreSQL | Permanently stores application data |
| Docker | Runs PostgreSQL in an isolated container |
| Pytest | Tests application behavior |
| HTTPX | Sends HTTP requests during tests |

## 3. Database architecture

We currently have three tables.

### A. events

Stores every successfully recorded incoming event.

Important columns:
- company
- event_id
- document_id
- revision
- payload
- outcome
- received_at

The payload contains the original event JSON.

Possible outcomes:
- applied
- stale
- duplicate_revision

A retry does not create another event record.

### B. documents

Stores the latest state of each document.

Important columns:
- company
- document_id
- revision
- withdrawn
- supplier
- visibility
- excerpt

The primary key is (company, document_id).

This ensures that Alder's document D1 and Birch's document D1 remain separate.

### C. api_keys

Stores authentication information.

Important columns:
- id
- key_hash
- company
- role
- is_active
- created_at

We never need to store the original API secret.

Only its SHA-256 hash is stored.

## 4. Authentication architecture

### Why do we need authentication?

The backend must identify:
1. Which company is making the request?
2. Which role does that credential have?
3. Is the credential active?

### API key creation

File: scripts/create_api_key.py

Flow:

1. Administrator runs the script with a company and role.
2. Python's secrets library generates a random API key.
3. hashlib calculates its SHA-256 hash.
4. Psycopg inserts the hash, company and role into api_keys.
5. The original key is displayed once to the administrator.

Example:

python scripts/create_api_key.py --company alder --role finance

### API key verification

File: app/auth.py

Function: get_current_user()

Flow:

1. Client sends X-API-Key in the HTTP request header.
2. FastAPI extracts the header.
3. Python calculates the SHA-256 hash of the supplied key.
4. Psycopg queries the api_keys table.
5. PostgreSQL checks whether the hash exists and is_active is TRUE.
6. If valid, the function returns company and role.
7. If invalid, the backend returns HTTP 401.

Important:
Authentication identifies the caller.
Authorization determines what the caller is allowed to do.

We will enforce authorization separately for feed and reader endpoints.

## 5. How does a request reach the database?

Example request:

POST /events

The client sends JSON and an API key.

The flow will be:

Client
  |
  v
HTTP request
  |
  v
FastAPI endpoint
  |
  v
Authentication: get_current_user()
  |
  v
Authorization: check feed role
  |
  v
Pydantic validation: EventIn
  |
  v
Business logic: ingest()
  |
  v
Psycopg database connection
  |
  v
PostgreSQL transaction
  |
  v
Update events and documents
  |
  v
Commit transaction
  |
  v
Return HTTP response

## 6. What happens when data is inserted?

Suppose a client sends:

{
  "event_id": "evt-001",
  "document_id": "doc-001",
  "revision": 1,
  "operation": "upsert",
  "supplier": "Kite Bearings",
  "visibility": "operations",
  "excerpt": "Payment terms: net 30 days."
}

The backend:

1. Authenticates the API key.
2. Gets the company from the credential.
3. Validates the request.
4. Starts a PostgreSQL transaction.
5. Checks whether this event was already received.
6. Checks whether the same document revision already exists.
7. Compares the revision with the current document revision.
8. Updates documents if appropriate.
9. Inserts the event record.
10. Commits the transaction.

The company is never accepted from the request body.

## 7. How do retries work?

Imagine event evt-001 arrives twice.

First request:
- No previous event exists.
- Document is updated.
- Event is inserted.
- Response: applied.

Second request:
- Backend finds evt-001 in events.
- It compares the stored payload with the new payload.
- If identical, response: retry.
- Nothing is inserted or updated again.

If the same event_id arrives with changed content, the backend returns HTTP 409.

## 8. How are document revisions handled?

Suppose document D1 receives:

| Incoming revision | Result |
|---|---|
| Revision 1 | applied |
| Revision 3 | applied |
| Revision 2 | stale |
| Revision 4 | applied |

The latest document state remains revision 4.

A stale event is still recorded in events, but it does not overwrite documents.

## 9. Why do we need database transactions?

A transaction groups multiple database operations into one logical operation.

For example:
- Update documents.
- Insert into events.

Both must succeed together.

If one fails, PostgreSQL rolls back the transaction.

This prevents partially saved data.

We will also use transaction-scoped advisory locks to protect concurrent requests.

## 10. Current function map

| File | Function / component | Responsibility |
|---|---|---|
| app/main.py | FastAPI app | Application entry point |
| app/main.py | health() | Health check |
| app/main.py | whoami() | Authentication test endpoint |
| app/auth.py | get_current_user() | Verify API key |
| app/db.py | get_connection() | Open PostgreSQL connection |
| app/config.py | DATABASE_URL | Load database configuration |
| app/schemas.py | EventIn | Validate event JSON |
| scripts/gen_keys.py | Key generation | Generate random development keys |
| scripts/create_api_key.py | Key provisioning | Generate and store hashed API key |
| app/ingest.py | ingest() | To be implemented: event processing |

## 11. Current progress

Completed:
- Docker and PostgreSQL setup.
- Database schema for events and documents.
- Python virtual environment.
- Python database connection.
- API key generation.
- Database-backed API key authentication.
- Health endpoint.
- Authentication endpoint and tests.
- api_keys database table.

In progress:
- Event request validation.

Remaining:
- Event transaction logic.
- Duplicate and conflict handling.
- Withdrawal and revision handling.
- Concurrency correctness.
- POST /answers.
- Automated tests.
- Fixture replay.
- Dockerized backend.
- Neon deployment.
- Documentation and submission evidence.
