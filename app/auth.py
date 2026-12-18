"""API-key authentication and identity mapping will be implemented here."""
# import os
# from fastapi import Header, HTTPException
# from dotenv import load_dotenv

# load_dotenv()

# API_KEYS = {
#     os.getenv("ALDER_FEED_KEY"): {"company": "alder", "role": "feed"},
#     os.getenv("ALDER_OPS_KEY"): {"company": "alder", "role": "ops"},
#     os.getenv("ALDER_FINANCE_KEY"): {"company": "alder", "role": "finance"},
#     os.getenv("BIRCH_FEED_KEY"): {"company": "birch", "role": "feed"},
#     os.getenv("BIRCH_OPS_KEY"): {"company": "birch", "role": "ops"},
#     os.getenv("BIRCH_FINANCE_KEY"): {"company": "birch", "role": "finance"},
# }

# API_KEYS = {key: user for key, user in API_KEYS.items() if key}


# def get_current_user(x_api_key: str = Header(...)):
#     user = API_KEYS.get(x_api_key)

#     if not user:
#         raise HTTPException(status_code=401, detail="Invalid API key")

#     return user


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