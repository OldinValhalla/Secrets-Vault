import sqlite3

from pathlib import Path
from contextlib import contextmanager


DATABASE_PATH = Path("/app/data/secrets.db")


@contextmanager
def database_connection():
    """Open and safely close an existing database."""

    connection = sqlite3.connect(
        f"{DATABASE_PATH.as_uri()}?mode=rw",
        uri=True,
        timeout=5
    )

    try:
        with connection:
            yield connection

    finally:
        connection.close()


def verify_database():
    """Verify that the required database table exists."""

    with database_connection() as connection:

        connection.execute("""
            SELECT name, encrypted_value
            FROM secrets
            LIMIT 0
        """)


def db_create(name, encrypted_value):
    """Insert a new encrypted secret."""

    with database_connection() as connection:

        connection.execute(
            """
            INSERT INTO secrets (
                name,
                encrypted_value
            )
            VALUES (?, ?)
            """,
            (name, encrypted_value)
        )


def db_get(name):
    """Retrieve an encrypted secret."""

    with database_connection() as connection:

        result = connection.execute(
            """
            SELECT encrypted_value
            FROM secrets
            WHERE name = ?
            """,
            (name,)
        ).fetchone()

    if result is None:
        return None

    return result[0]


def db_update(name, encrypted_value):
    """Update an existing encrypted secret."""

    with database_connection() as connection:

        result = connection.execute(
            """
            UPDATE secrets
            SET encrypted_value = ?
            WHERE name = ?
            """,
            (encrypted_value, name)
        )

        return result.rowcount > 0


def db_delete(name):
    """Delete an existing encrypted secret."""
    """SQL deletion does not guarantee forensic erasure from storage or backups."""
    with database_connection() as connection:

        result = connection.execute(
            """
            DELETE FROM secrets
            WHERE name = ?
            """,
            (name,)
        )

        return result.rowcount > 0


