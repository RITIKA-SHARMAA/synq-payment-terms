"""Opens PostgreSQL connections. Each request uses its own connection and transaction."""
import psycopg
from app.config import DATABASE_URL


def get_connection():
    return psycopg.connect(DATABASE_URL)