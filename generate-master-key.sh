#!/bin/bash

#To Run it: ./generate-master-key.sh

set -e

cd "$(dirname "$0")/.."

umask 077

# Check Docker is accessible
docker info > /dev/null

# Resolve the configured Docker Compose volume name
volume_name=$(docker compose config --format json | jq -er '.volumes.vault_data.name')

# Prevent key regeneration when persistent data may exist
if [[ ! -f runtime_secrets/master.key ]]; then
    if docker volume inspect "$volume_name" > /dev/null 2>&1; then
        echo "ERROR: Persistent volume exists but master key is missing." >&2
        echo "Restore the original master key before continuing." >&2
        exit 1
    fi
fi

mkdir -p runtime_secrets
chmod 700 runtime_secrets

# Generate a master key only if one does not already exist
if [ ! -f runtime_secrets/master.key ]; then

    (
        set -C
        python3 -c 'import os, base64; print(base64.urlsafe_b64encode(os.urandom(32)).decode())' \
            > runtime_secrets/master.key
    )

    echo "Master encryption key generated."

else

    echo "Existing master encryption key retained."

fi

chmod 600 runtime_secrets/master.key