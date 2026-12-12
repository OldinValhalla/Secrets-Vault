#!/bin/bash

#To Run it: ./run_app.sh

set -e

cd "$(dirname "$0")"

# Check the required tools are installed
for tool in ansible-playbook jq; do
    if ! command -v "$tool" > /dev/null; then
        echo "ERROR: $tool is not installed. Try: sudo apt install ansible jq" >&2
        exit 1
    fi
done

# Check Docker is accessible
docker info > /dev/null

# Generate certs, master key and build the image (safe to rerun)
./generate-certs.sh
./generate-master-key.sh
docker compose build

# First run only: create an admin account before the app starts
if ! docker compose run --rm --no-deps -T flask test -f /app/data/users.json > /dev/null 2>&1; then
    read -rp "No accounts yet. Admin username: " admin_user
    ./create_account.sh "$admin_user" admin
fi

ansible-playbook ansible/playbook.yml
