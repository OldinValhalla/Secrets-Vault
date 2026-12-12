# Setup

## Requirements
- Docker with Docker Compose
- OpenSSL

## First-time setup
1: Run this from the project folder. This will automatically work through ansible utilising some of the pre-made scripts; generating relevant containers, certs, keys and building the docker image:
```bash
./run_app.sh
```
This may take a minute or two, depending on already installed packages on your machine.


2: Then you will be prompted for a name for your admin account, and a password (it will need to be at least 15 chars long). 
The admin account will allow you to create and alter secrets. 

For a read only account you can use the same script:
```bash

./create_account.sh <USERNAME> reader

```


3: Then open https://localhost. Your browser will warn about the certificate.
This is expected, because the certificates are self-signed, so click 'advanced' and 'accept risk, continue'.

## Troubleshooting

Automation process and replicate cert or key colisions handled by ansible IaC.

Tested on Ubuntu 24.04 (Ansible 2.16+).
