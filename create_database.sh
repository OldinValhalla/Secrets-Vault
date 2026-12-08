#!/bin/bash

set -e

cd "$(dirname "$0")/.."

docker compose run --rm --no-deps -T flask python - <<'PY'
import os
import sqlite3
from pathlib import Path

os.umask(0o077)

database_path = Path("/app/data/secrets.db")
schema_path = Path("/app/schema.sql")

if database_path.exists():
    from database import verify_database
    verify_database()
    print("Existing database verified and retained.")
    raise SystemExit(0)

connection = sqlite3.connect(database_path)

try:
    with connection:
        connection.executescript(schema_path.read_text())
finally:
    connection.close()

os.chmod(database_path, 0o600)

print("Database provisioned successfully.")
PY