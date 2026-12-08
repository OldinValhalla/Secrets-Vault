# For first time creation and login:
./auto_scripts/generate-certs.sh

./auto_scripts/generate-master-key.sh

docker compose build

./auto_scripts/create_database.sh

./auto_scripts/create_account.sh testadmin admin

docker compose up -d
