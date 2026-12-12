# Setup

## Requirements
- Docker with Docker Compose
- OpenSSL

## First-time setup
Run these from the project folder, **in this order**, before `docker compose up`:

```bash
./generate-certs.sh
./generate-master-key.sh
docker compose build
./create_database.sh
./create_account.sh testadmin admin
docker compose up -d
```
It will prompt you to create a password for your new 'testadmin' account (15 chars).

Then open https://localhost. Your browser will warn about the certificate.
This is expected, because the certificates are self-signed, so click 'advanced' and 'accept risk, continue'.

## Troubleshooting

**"Persistent volume exists but master key is missing"**: 
You probably ran `docker compose up` before the setup scripts. Remove the
empty volume and run the setup again from `./generate-master-key.sh`:

```bash
docker volume rm <folder-name>_vault_data
```

IMPORTANT: Only do this on a fresh install. Deleting the volume permanently deletes the vault's data.

**"Is a directory" or certificate errors on startup**
Docker created empty folders in place of missing files. Delete them and rerun the scripts:

```bash
docker compose down
sudo rm -rf certs runtime_secrets
```
