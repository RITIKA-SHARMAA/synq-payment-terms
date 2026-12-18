
# Synq AI – Project Build Notes

## 1. Project Overview

We are building a Python backend service that:
- Receives document events from companies.
- Maintains the latest version of each document.
- Handles duplicate events, stale revisions and withdrawals.
- Answers questions using available document evidence.
- Enforces company and role-based access.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| FastAPI | API framework |
| Uvicorn | Runs the API server |
| PostgreSQL | Stores application data |
| Psycopg | Python-PostgreSQL connection |
| Docker | Runs PostgreSQL in a container |
| Pytest | Automated testing |
| HTTPX | API testing |
| python-dotenv | Loads environment variables |

## 3. Work Completed

### Step 1: Docker setup
Installed Docker and verified it using hello-world.

### Step 2: PostgreSQL setup
Started PostgreSQL 16 using Docker Compose.

### Step 3: Database schema
Created two tables:

- events: stores incoming event records.
- documents: stores the latest document state.

### Step 4: Python environment
Created `.venv` to isolate project dependencies.

### Step 5: Database configuration
Created:
- app/config.py
- app/db.py
- .env

Successfully tested Python-to-PostgreSQL connectivity.

### Step 6: Authentication groundwork
Created:
- app/auth.py
- scripts/gen_keys.py

Generated temporary API keys for Alder and Birch.

## 4. Important Concepts Learned

- Docker container: An isolated environment for running software.
- PostgreSQL: Relational database.
- Table: Structured collection of database records.
- Port: Communication endpoint used by applications.
- Virtual environment: Isolated Python package environment.
- API: Interface through which applications communicate.
- API key: Secret credential used to authenticate requests.
- Authentication: Verifying who is making a request.
- Authorization: Checking what that caller is allowed to do.

## 5. Problems and Solutions

### PostgreSQL port conflict
Problem: Local PostgreSQL 17 and Docker PostgreSQL both used port 5432.

Solution: Stopped the local PostgreSQL service using Homebrew.

### Database connection error
Problem: Python connected to the wrong PostgreSQL instance.

Solution: Freed port 5432 and verified the Docker connection.

## 6. Remaining Work

- Secure API key configuration.
- Complete authentication and authorization.
- Implement POST /events.
- Implement POST /answers.
- Handle revisions, duplicates, withdrawals and conflicts.
- Add automated and concurrency tests.
- Add fixture replay.
- Dockerize the backend.
- Deploy using Neon.
- Complete README and OPERATIONS documentation.
- Capture submission evidence.



Postman → FastAPI → Authentication → Validation → ingest_event() → PostgreSQL → Response
