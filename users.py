import json
import os
import re
import secrets
import time
import threading
from werkzeug.security import generate_password_hash, check_password_hash


USERNAME_RE = re.compile(r'^[a-zA-Z0-9_]{3,32}$')  # Alphanumeric, underscore, 3-32 chars

MIN_PASSWORD_LENGTH = 15

MAX_PASSWORD_LENGTH = 128

ROLES = ['admin', 'reader']  # Define roles for users

USERS_PATH = os.environ.get("USERS_PATH", "/app/data/users.json")  # File to store user data

def load_users(path):
    """Load users from a JSON file."""
    with open(path, 'r') as f:
        data = json.load(f) #error handling left empty, as we want a big error if no user found
    return data


def save_users(path, users):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", 'w') as f:
         json.dump(users, f, indent=4)
    os.chmod(path + ".tmp", 0o600)  # Set file permissions to be readable/writable only by the owner    
    os.replace(path + ".tmp", path)


_DUMMY_HASH = generate_password_hash(secrets.token_urlsafe(32)) #Dummy hash to use for timing attack prevention

 #function to verify login credentials
def verify_login(users, username, password):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
        return None

    if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
        return None
    record = users.get(username)

    hash_to_check = (record.get("password_hash") if record else None) or _DUMMY_HASH

    password_ok = check_password_hash(hash_to_check, password)

    return record if record and password_ok else None