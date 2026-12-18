import argparse
import secrets
import hashlib

from app.db import get_connection


parser = argparse.ArgumentParser()
parser.add_argument("--company", required=True)
parser.add_argument("--role", required=True, choices=["feed", "ops", "finance"])
args = parser.parse_args()

api_key = secrets.token_urlsafe(32)
key_hash = hashlib.sha256(api_key.encode()).hexdigest()

with get_connection() as conn:
    conn.execute(
        """
        INSERT INTO api_keys (key_hash, company, role)
        VALUES (%s, %s, %s)
        """,
        (key_hash, args.company, args.role)
    )

print("API key created successfully.")
print("Company:", args.company)
print("Role:", args.role)
print("API key (save it now):", api_key)
