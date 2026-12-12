# Setup

## Requirements
- Docker with Docker Compose
- OpenSSL

## First-time setup
Run this from the project folder. This will automatically work through ansible utilising some of the pre-made scripts; generating relevant containers, certs, keys and building the docker image:
```bash
sudo apt install ansible jq openssl python3
```
```
./run_app.sh
```

You will then need to create an admin account:
```bash

./create_account.sh <USERNAME> admin

```
You will be prompted to make a password; it will need to be at least 15 chars long. 
The admin account will allow you to create and alter secrets. 

For a read only account you can use the same script:
```bash

./create_account.sh <USERNAME> reader

```


Then open https://localhost. Your browser will warn about the certificate.
This is expected, because the certificates are self-signed, so click 'advanced' and 'accept risk, continue'.

## Troubleshooting

Automation process and replicate cert or key colisions handled by ansible IaC.
