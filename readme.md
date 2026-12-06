# For first time creation and login:
./generate-certs.sh

./generate-master-key.sh

docker compose build

./create_database.sh

./create_account.sh testadmin admin

docker compose up -d
