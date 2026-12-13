"""
Database initialization helper script.
Creates the smart_campus_db database and tables from schema.sql,
and optionally loads sample data from seed.sql.

Usage:
    python database/init_db.py
    python database/init_db.py --seed
"""

import argparse
from pathlib import Path
import sys

import pymysql

# Allow importing config from project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import Config  # noqa: E402


def split_sql_statements(raw_sql):
    """Split SQL text on semicolons outside of single/double-quoted strings."""
    cleaned_lines = [
        line for line in raw_sql.splitlines() if not line.strip().startswith("--")
    ]
    sql = "\n".join(cleaned_lines)

    statements = []
    current = []
    in_single_quote = False
    in_double_quote = False
    escape_next = False

    for ch in sql:
        if escape_next:
            current.append(ch)
            escape_next = False
            continue
        if ch == "\\" and (in_single_quote or in_double_quote):
            current.append(ch)
            escape_next = True
            continue
        if ch == "'" and not in_double_quote:
            in_single_quote = not in_single_quote
            current.append(ch)
        elif ch == '"' and not in_single_quote:
            in_double_quote = not in_double_quote
            current.append(ch)
        elif ch == ";" and not in_single_quote and not in_double_quote:
            stmt = "".join(current).strip()
            if stmt:
                statements.append(stmt)
            current = []
        else:
            current.append(ch)

    trailing = "".join(current).strip()
    if trailing:
        statements.append(trailing)
    return statements


def run_sql_file(cursor, sql_path):
    """Execute SQL statements from a file safely."""
    raw_sql = Path(sql_path).read_text(encoding="utf-8")
    for statement in split_sql_statements(raw_sql):
        cursor.execute(statement)


def main():
    parser = argparse.ArgumentParser(description="Initialize Smart Campus MySQL database.")
    parser.add_argument("--seed", action="store_true", help="Also insert sample seed data.")
    args = parser.parse_args()

    schema_path = PROJECT_ROOT / "database" / "schema.sql"
    seed_path = PROJECT_ROOT / "database" / "seed.sql"

    print(f"Connecting to MySQL at {Config.DB_HOST}:{Config.DB_PORT} as '{Config.DB_USER}'...")
    conn = pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        charset="utf8mb4",
        autocommit=False,
    )
    try:
        with conn.cursor() as cursor:
            print(f"Applying schema from {schema_path.name}...")
            run_sql_file(cursor, schema_path)
            if args.seed:
                print(f"Inserting sample data from {seed_path.name}...")
                run_sql_file(cursor, seed_path)
        conn.commit()
        print("Database setup completed successfully.")
    except Exception as exc:
        conn.rollback()
        print(f"Database setup failed: {exc}")
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
