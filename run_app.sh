#!/bin/bash

set -e

cd "$(dirname "$0")"

ansible-playbook ansible/playbook.yml
