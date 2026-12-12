#!/bin/bash

set -e

cd "$(dirname "$0")"

# Docker can't be installed safely from here, so just check it.
if ! command -v docker >/dev/null; then
    echo "Docker is required but not installed: https://docs.docker.com/engine/install/"
    exit 1
fi

# Install any missing host tools (Debian/Ubuntu).
missing=()
command -v ansible-playbook >/dev/null || missing+=(ansible)
command -v jq >/dev/null || missing+=(jq)
command -v openssl >/dev/null || missing+=(openssl)
command -v python3 >/dev/null || missing+=(python3)

if [ ${#missing[@]} -gt 0 ]; then
    echo "Installing missing tools: ${missing[*]}"
    sudo apt-get update
    sudo apt-get install -y "${missing[@]}"
fi

ansible-playbook ansible/playbook.yml

# First run only: the playbook stops when no accounts exist, so create the first admin and finish startup.
if ! docker compose run --rm --no-deps -T flask test -f /app/data/users.json >/dev/null 2>&1; then
    echo
    read -rp "No accounts yet. Choose a username for the first admin: " admin_user
    ./create_account.sh "$admin_user" admin
    ansible-playbook ansible/playbook.yml
fi
