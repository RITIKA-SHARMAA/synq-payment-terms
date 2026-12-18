"""API-key authentication: maps the X-API-Key header to a company and a role."""

import hashlib

from fastapi import Header, HTTPException
from app.db import get_connection


def get_current_user(x_api_key: str | None = Header(default=None)):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing API key")

    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()

    with get_connection() as conn:
        user = conn.execute(
            """
            SELECT company, role
            FROM api_keys
            WHERE key_hash = %s AND is_active = TRUE
            """,
            (key_hash,)
        ).fetchone()

    if not user:
        raise HTTPException(status_code=401, detail="Invalid API key")

    return {
        "company": user[0],
        "role": user[1]
    }