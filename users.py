import json
import os
import re
import secrets
import time
import threading
from werkzeug.security import generate_password_hash, check_password_hash


USERNAME_RE = re.compile(r'^[a-zA-Z0-9_]{3,32}$')  # Alphanumeric, underscore, dot, hyphen, 3-32 chars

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





