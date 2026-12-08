#!/bin/bash

#To Run it: ./generate-master-key.sh

set -e

cd "$(dirname "$0")/.."

umask 077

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