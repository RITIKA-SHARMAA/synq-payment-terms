"""Generate six demo API keys for local development."""
import secrets

for company in ["alder", "birch"]:
    for role in ["feed", "ops", "finance"]:
        key = secrets.token_urlsafe(32)
        print(f"{company}_{role}={key}")
