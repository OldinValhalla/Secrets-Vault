
from pathlib import Path

from cryptography.fernet import Fernet

from database import (
    db_create,
    db_get,
    db_update,
    db_delete
)


KEY_PATH = Path("/run/secrets/master_key")


def load_master_key():
    """Load and validate the encryption key."""

    key = KEY_PATH.read_bytes().strip()

    return Fernet(key)


cipher = load_master_key()


def store_create(name, value):
    """Encrypt and create a new secret."""

    encrypted_value = cipher.encrypt(
        value.encode("utf-8")
    )

    db_create(name, encrypted_value)


def store_get(name):
    """Retrieve and decrypt an existing secret."""

    encrypted_value = db_get(name)

    if encrypted_value is None:
        return None

    decrypted_value = cipher.decrypt(
        encrypted_value
    )

    return decrypted_value.decode("utf-8")


def store_update(name, value):
    """Encrypt and update an existing secret."""

    encrypted_value = cipher.encrypt(
        value.encode("utf-8")
    )

    return db_update(name, encrypted_value)


def store_delete(name):
    """Delete an existing secret."""

    return db_delete(name)
