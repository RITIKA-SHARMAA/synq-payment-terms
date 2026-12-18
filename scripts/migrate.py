"""Apply numbered SQL migrations using the direct PostgreSQL connection."""

from pathlib import Path
import os
import sys

import psycopg

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "migrations"


def main() -> int:
    database_url = os.getenv("MIGRATION_DATABASE_URL")
    if not database_url:
        print("MIGRATION_DATABASE_URL is not set", file=sys.stderr)
        return 1

    with psycopg.connect(database_url, prepare_threshold=None) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version TEXT PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )

        for migration in sorted(MIGRATIONS_DIR.glob("[0-9]*.sql")):
            already_applied = conn.execute(
                "SELECT 1 FROM schema_migrations WHERE version = %s",
                (migration.name,),
            ).fetchone()
            if already_applied:
                print(f"skipped {migration.name} (already applied)")
                continue

            sql = migration.read_text(encoding="utf-8")
            with conn.transaction():
                conn.execute(sql)
                conn.execute(
                    "INSERT INTO schema_migrations (version) VALUES (%s)",
                    (migration.name,),
                )
            print(f"applied {migration.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
