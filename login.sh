#!/bin/bash

set -e

cd "$(dirname "$0")/.."

read -rp "Username: " USERNAME
read -rsp "Password: " PASSWORD
echo

umask 077

printf '%s' "$PASSWORD" | curl \
    --cacert certs/nginx/nginx.crt \
    -i -X POST \
    -H "Accept: application/json" \
    -c cookies.txt \
    --data-urlencode "username=$USERNAME" \
    --data-urlencode "password@-" \
    https://127.0.0.1:443/login

unset PASSWORD