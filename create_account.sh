#!/bin/bash
# ./create-account.sh testadmin admin
#./create-account.sh testreader reader

set -e

cd "$(dirname "$0")/.."

docker compose run --rm --no-deps flask python create_user.py "$@"