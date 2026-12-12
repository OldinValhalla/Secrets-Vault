#!/bin/bash

set -e

cd "$(dirname "$0")"

ansible-playbook ansible/playbook.yml

# First run only: the playbook stops when no accounts exist, so create the first admin and finish startup.
if ! docker compose run --rm --no-deps -T flask test -f /app/data/users.json >/dev/null 2>&1; then
    echo
    read -rp "No accounts yet. Choose a username for the first admin: " admin_user
    ./create_account.sh "$admin_user" admin
    ansible-playbook ansible/playbook.yml
fi
