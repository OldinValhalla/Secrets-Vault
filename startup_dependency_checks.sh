#!/bin/bash

set -e

cd "$(dirname "$0")/.."

# "Master key existence Check:"
docker compose run --rm --no-deps flask python -c 'import secret_store; print("PASS: Master key loaded")'

# "Database Check:"
docker compose run --rm --no-deps flask python -c 'from database import verify_database; verify_database(); print("PASS: Database verified")'

# "User Accounts Check."
docker compose run --rm --no-deps flask python -c 'from users import load_users, USERS_PATH; load_users(USERS_PATH); print("PASS: Accounts loaded")'


