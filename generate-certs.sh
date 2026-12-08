#!/bin/bash

set -e

cd "$(dirname "$0")/.."

umask 077

mkdir -p certs/nginx certs/flask

# Reject incomplete certificate pairs
for service in nginx flask; do
    cert="certs/$service/$service.crt"
    key="certs/$service/$service.key"

    if [[ -f "$cert" && ! -f "$key" ]] ||
       [[ ! -f "$cert" && -f "$key" ]]; then
        echo "ERROR: Incomplete TLS certificate pair for $service" >&2
        exit 1
    fi
done

# Generate Nginx certificate
if [[ ! -f certs/nginx/nginx.crt || ! -f certs/nginx/nginx.key ]]; then

    openssl req -x509 -nodes -days 365 \
      -newkey rsa:3072 \
      -sha256 \
      -keyout certs/nginx/nginx.key \
      -out certs/nginx/nginx.crt \
      -subj "/CN=localhost" \
      -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
      -addext "basicConstraints=critical,CA:FALSE" \
      -addext "extendedKeyUsage=serverAuth"

fi

# Generate Flask certificate
if [[ ! -f certs/flask/flask.crt || ! -f certs/flask/flask.key ]]; then

    openssl req -x509 -nodes -days 365 \
      -newkey rsa:3072 \
      -sha256 \
      -keyout certs/flask/flask.key \
      -out certs/flask/flask.crt \
      -subj "/CN=flask" \
      -addext "subjectAltName=DNS:flask" \
      -addext "basicConstraints=critical,CA:FALSE" \
      -addext "extendedKeyUsage=serverAuth"

fi

chmod 600 certs/nginx/nginx.key
chmod 600 certs/flask/flask.key

chmod 644 certs/nginx/nginx.crt
chmod 644 certs/flask/flask.crt

echo "TLS certificates ready."