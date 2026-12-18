"""Database connection helpers will be added in the database setup step."""
import psycopg
from app.config import DATABASE_URL


def get_connection():
    return psycopg.connect(DATABASE_URL)