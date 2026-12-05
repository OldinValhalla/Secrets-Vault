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
    """Save users to a JSON file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", 'w') as f:
         json.dump(users, f, indent=4)
    os.chmod(path + ".tmp", 0o600)  # Set file permissions to be readable/writable only by the owner    
    os.replace(path + ".tmp", path)

# TODO: dummy hash, size and type checks, returns the record or None, reads password_hash, role, allowed list, etc. from the record.  This is a placeholder for now.

def verify_login(users, username, password):
    """Verify user login credentials."""
    user_record = users.get(username)
    if not user_record:
        return False  # User does not exist

    password_hash = user_record.get("password_hash")
    if not password_hash:
        return False  # No password hash found

    return check_password_hash(password_hash, password)
