"""
Database connection and query helper module.

Supports MySQL via PyMySQL (default) and file-backed SQLite (when DB_ENGINE=sqlite
for free cloud hosting tiers without MySQL). Uses dictionary rows and safe
transaction context management.
"""

from contextlib import contextmanager
import re
import sqlite3

import pymysql
from pymysql.cursors import DictCursor

from config import Config

DB_INTEGRITY_ERRORS = (pymysql.err.IntegrityError, sqlite3.IntegrityError)


class _SQLiteCompatCursor:
    """Translates MySQL %s placeholders and CURDATE()/FOR UPDATE for SQLite."""

    def __init__(self, sqlite_conn):
        self._cursor = sqlite_conn.cursor()
        self.lastrowid = None

    def _translate_sql(self, query):
        sql = query.replace("%s", "?")
        sql = re.sub(r"\bCURDATE\(\)", "DATE('now')", sql, flags=re.IGNORECASE)
        sql = re.sub(r"\bFOR\s+UPDATE\b", "", sql, flags=re.IGNORECASE)
        return sql

    def execute(self, query, params=()):
        translated = self._translate_sql(query)
        self._cursor.execute(translated, tuple(params) if params else ())
        self.lastrowid = self._cursor.lastrowid

    def fetchone(self):
        row = self._cursor.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(row) for row in self._cursor.fetchall()]

    def close(self):
        self._cursor.close()


class _SQLiteCompatConnection:
    """Minimal PyMySQL-compatible wrapper around sqlite3.Connection."""

    def __init__(self, db_path):
        self._conn = sqlite3.connect(db_path, timeout=15.0)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")

    def cursor(self):
        return _SQLiteCompatCursor(self._conn)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def get_db_connection():
    """Create and return a new database connection (MySQL by default, or SQLite)."""
    if Config.DB_ENGINE == "sqlite":
        return _SQLiteCompatConnection(Config.SQLITE_PATH)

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
    Context manager that opens a connection and cursor, optionally commits,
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
