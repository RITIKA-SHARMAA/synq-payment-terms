
import hashlib
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import app

TEST_DATABASE_URL = (
    "postgresql://synq:synq_local_password@localhost:5432/synq_test"
)


@pytest.fixture
def db_connection():
    with psycopg.connect(TEST_DATABASE_URL) as conn:
        conn.execute(
            "TRUNCATE events, documents, api_keys RESTART IDENTITY CASCADE"
        )
    with psycopg.connect(TEST_DATABASE_URL) as conn:
        yield conn


@pytest.fixture
def client(monkeypatch):
    import app.auth as auth
    import app.ingest as ingest
    import app.answers as answers

    def test_connection():
        return psycopg.connect(TEST_DATABASE_URL)

    monkeypatch.setattr(auth, "get_connection", test_connection)
    monkeypatch.setattr(ingest, "get_connection", test_connection)
    monkeypatch.setattr(answers, "get_connection", test_connection)

    return TestClient(app)


@pytest.fixture
def create_key(db_connection):
    def create(company, role):
        raw_key = f"test-{company}-{role}"
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()

        db_connection.execute(
            """
            INSERT INTO api_keys (key_hash, company, role)
            VALUES (%s, %s, %s)
            """,
            (key_hash, company, role)
        )
        db_connection.commit()
        return raw_key

    return create
