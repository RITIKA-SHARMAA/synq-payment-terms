# Operations Notes

## 1. Checking whether the service is running

The deployed service is hosted on Render and uses Neon PostgreSQL.

Useful checks:

- `/health`: confirms that the FastAPI application is responding.
- `/docs`: shows the available API endpoints and lets an authorized user try them.
- `/whoami`: confirms which company and role are associated with an API key.

The live health endpoint currently returns HTTP 200.

Note: `/health` checks the application process. It does not independently prove that every database operation is working.

## 2. What to check when something fails

If an API request starts failing:

1. Check the `/health` endpoint.
2. Check the Render deployment status.
3. Inspect the Render application logs.
4. Check whether the `DATABASE_URL` environment variable is configured correctly.
5. Check the Neon database and its connection status.
6. Check whether the relevant database migration has been applied.

For HTTP errors:

- `401`: missing, invalid or inactive API key.
- `403`: the key is valid, but its role cannot access the endpoint.
- `409`: the incoming event conflicts with previously recorded information.
- `422`: the request does not satisfy validation rules.
- `503`: a database operation failed.

## 3. Helping a user verify an answer

Every successful answer includes citations.

Each citation contains:

- Document ID.
- Revision number.
- Exact supporting line.

To verify an answer, locate the cited document and revision and compare the returned line with the source document.

The service has three answer statuses:

- `answered`: visible evidence agrees.
- `conflicting_evidence`: visible documents disagree.
- `insufficient_evidence`: no matching evidence is available.

The service deliberately does not select an answer when evidence conflicts.

## 4. Database and transaction handling

Event ingestion uses a PostgreSQL transaction.

The event record and the current document update are committed together. If an operation fails before commit, the transaction rolls back.

Two transaction-scoped advisory locks are used:

1. Event ID lock.
2. Document ID lock.

The locks are acquired in the same order for every request. This protects retry detection and document revision handling when requests arrive concurrently.

The application uses Neon’s pooled connection. Migrations use the direct connection.

## 5. Rolling back a deployment

If a new application release causes problems:

1. Check the Render deployment logs.
2. Identify the last working deployment.
3. Redeploy the previous working application version.
4. Verify `/health` and the important API endpoints.

The application and database are separate services. Rolling back the application does not automatically delete database records.

Database migrations should be planned so that an older application version can continue working with the database schema during a rollback.

## 6. Testing and evidence

The local automated test suite contains 24 passing tests.

The tests cover:
- Retries and duplicate events.
- Stale revisions and conflicts.
- Withdrawals and restoration.
- Authentication and authorization.
- Company isolation.
- Operations and Finance visibility.
- Payment-term extraction.
- Concurrent requests using PostgreSQL.

The same-event concurrency test produced one `applied` result, 19 `retry` results, and exactly one event row when 20 requests were sent simultaneously.

The deployed service has also passed health and authentication smoke checks.

The original exercise fixture replay and a full live answer-flow verification remain outstanding.

## 7. Implementation decisions

**Why use deterministic extraction instead of an LLM?**

The exercise asks for a specific payment-term line. A strict pattern is enough and avoids generating unsupported answers. It also makes the returned citation easy to verify.

**Why use transaction-scoped advisory locks?**

They keep concurrent requests from processing the same event or document at the same time. The locks are automatically released when the transaction finishes.

**Why use a pooled Neon connection?**

The application opens short-lived database connections for API requests. Its locking logic uses transaction-scoped state rather than session-level state, so it works with transaction pooling.

## 8. Known limitations and next improvements

- Only one question format is supported.
- The original supplied fixture has not yet been replayed.
- There is no separate frontend.
- API keys are managed through a script rather than an administrative interface.
- Rate limiting and more detailed operational monitoring are not implemented.
- The free Render instance can sleep after inactivity.

The next priority would be completing the original fixture replay, verifying the complete deployed event-to-answer flow, and adding more operational monitoring.

## 9. AI assistance

AI tools helped with planning, code explanations and implementation support. The test suite, concurrency behavior, deployment health endpoint and authentication endpoint were checked during development.
