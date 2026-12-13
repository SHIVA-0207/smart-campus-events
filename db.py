"""
MySQL database connection and query helper module.

Uses PyMySQL with DictCursor so queries return clean Python dictionaries.
Provides a context manager for safe connection handling and transactions.
"""

from contextlib import contextmanager
import pymysql
from pymysql.cursors import DictCursor
from config import Config


def get_db_connection():
    """Create and return a new MySQL connection using configured credentials."""
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )


@contextmanager
def db_cursor(commit=False):
    """
    Context manager that opens a connection and DictCursor, optionally commits,
    rolls back on error, and always closes resources cleanly.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        yield cursor
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def fetch_one(query, params=None):
    """Execute a SELECT query and return a single row dict or None."""
    with db_cursor(commit=False) as cursor:
        cursor.execute(query, params or ())
        return cursor.fetchone()


def fetch_all(query, params=None):
    """Execute a SELECT query and return a list of row dicts."""
    with db_cursor(commit=False) as cursor:
        cursor.execute(query, params or ())
        return cursor.fetchall()


def execute_query(query, params=None):
    """Execute an INSERT, UPDATE, or DELETE statement and return lastrowid."""
    with db_cursor(commit=True) as cursor:
        cursor.execute(query, params or ())
        return cursor.lastrowid
