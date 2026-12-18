"""
SQLite database initialization helper for free hosting tiers without MySQL
(such as PythonAnywhere Beginner accounts).

Usage:
    python database/init_sqlite.py --seed
"""

import argparse
from datetime import date, timedelta
from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import Config  # noqa: E402


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS admins (
    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'Event Coordinator',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll_number TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    department TEXT NOT NULL,
    year_of_study INTEGER NOT NULL CHECK (year_of_study BETWEEN 1 AND 4),
    phone TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    event_date TEXT NOT NULL,
    event_time TEXT NOT NULL,
    venue TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    created_by INTEGER NULL REFERENCES admins(admin_id) ON DELETE SET NULL ON UPDATE CASCADE,
    status TEXT NOT NULL DEFAULT 'Active',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS registrations (
    registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_code TEXT NOT NULL UNIQUE,
    student_id INTEGER NOT NULL REFERENCES students(student_id) ON DELETE CASCADE ON UPDATE CASCADE,
    event_id INTEGER NOT NULL REFERENCES events(event_id) ON DELETE CASCADE ON UPDATE CASCADE,
    registration_status TEXT NOT NULL DEFAULT 'Confirmed',
    checked_in INTEGER NOT NULL DEFAULT 0,
    checked_in_at TEXT NULL,
    registered_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, event_id)
);

CREATE INDEX IF NOT EXISTS idx_events_date ON events(event_date);
CREATE INDEX IF NOT EXISTS idx_events_category ON events(category);
CREATE INDEX IF NOT EXISTS idx_registrations_event ON registrations(event_id, registration_status);
CREATE INDEX IF NOT EXISTS idx_registrations_student ON registrations(student_id, registration_status);
"""

ADMIN_HASH = "pbkdf2:sha256:1000000$GgKnp0A7X2NbAu58$1ba4c60a1ce12371918be9ac1d20cb64b85d3224e8dd25dc0dcbfd1795bb23e9"
STUDENT_HASH = "pbkdf2:sha256:1000000$4EzrGFFrI5UKtEl8$3b2ed89321037fde2006b16c60f2fd927d5bcdcf3b6da7896b06f91222bd3074"


def seed_database(conn):
    cursor = conn.cursor()

    cursor.executemany(
        "INSERT OR IGNORE INTO admins (username, full_name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
        [
            ("admin", "Dr. Kavitha Ramesh", "admin@smartcampus.edu", ADMIN_HASH, "Chief Event Coordinator"),
            ("coordinator", "Prof. Arjun Menon", "arjun.menon@smartcampus.edu", ADMIN_HASH, "Cultural & Tech Coordinator"),
        ],
    )

    cursor.executemany(
        """
        INSERT OR IGNORE INTO students (roll_number, full_name, email, department, year_of_study, phone, password_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            ("23CS101", "Ananya Sharma", "ananya.23cs101@smartcampus.edu", "Computer Science & Engineering", 3, "9876543210", STUDENT_HASH),
            ("23IT114", "Rahul Verma", "rahul.23it114@smartcampus.edu", "Information Technology", 3, "9876543211", STUDENT_HASH),
            ("24EC042", "Priya Nair", "priya.24ec042@smartcampus.edu", "Electronics & Communication", 2, "9876543212", STUDENT_HASH),
            ("22ME018", "Vikram Patel", "vikram.22me018@smartcampus.edu", "Mechanical Engineering", 4, "9876543213", STUDENT_HASH),
        ],
    )

    events_data = [
        (
            "Campus Hackathon 2026: Build for Sustainability",
            "A 24-hour inter-department coding and prototyping sprint focused on green campus solutions, smart energy, and waste reduction. Teams of 2-4 students welcome; laptops required.",
            "Technical",
            (date.today() + timedelta(days=4)).isoformat(),
            "09:30:00",
            "Main Auditorium, Block A",
            120,
            "admin",
        ),
        (
            "Hands-On Flask & MySQL Web Development Workshop",
            "Practical boot camp covering REST routing, database schema design, session security, and deploying Python web applications. Ideal for 2nd and 3rd year students.",
            "Workshop",
            (date.today() + timedelta(days=7)).isoformat(),
            "14:00:00",
            "CS Seminar Lab 2, Block C",
            45,
            "admin",
        ),
        (
            "Annual Cultural Fest: Kalotsav Auditions",
            "Open campus auditions for solo singing, classical and contemporary dance, street play, and instrumental performances ahead of the annual college cultural evening.",
            "Cultural",
            (date.today() + timedelta(days=10)).isoformat(),
            "16:00:00",
            "Open Air Theatre",
            200,
            "coordinator",
        ),
        (
            "Inter-Department Badminton Championship",
            "Knockout singles and doubles tournament across all engineering and management departments. Non-marking court shoes mandatory.",
            "Sports",
            (date.today() + timedelta(days=12)).isoformat(),
            "08:00:00",
            "Indoor Sports Complex",
            64,
            "coordinator",
        ),
        (
            "Industry Talk: Careers in Cloud & Data Engineering",
            "Guest seminar by senior alumni engineers discussing real-world system architecture, internship preparation, and technical interview tips.",
            "Seminar",
            (date.today() + timedelta(days=15)).isoformat(),
            "11:00:00",
            "Dr. APJ Kalam Seminar Hall",
            150,
            "admin",
        ),
        (
            "Robotics & IoT Club Orientation Meet",
            "Introductory session for freshers and enthusiasts to explore autonomous bots, Arduino/ESP32 kits, and upcoming national robotics competitions.",
            "Club Activity",
            (date.today() + timedelta(days=18)).isoformat(),
            "15:30:00",
            "Innovation Garage, Ground Floor",
            50,
            "coordinator",
        ),
    ]

    for title, desc, cat, ev_date, ev_time, venue, cap, admin_user in events_data:
        exists = cursor.execute("SELECT 1 FROM events WHERE title = ?", (title,)).fetchone()
        if not exists:
            admin_row = cursor.execute("SELECT admin_id FROM admins WHERE username = ? LIMIT 1", (admin_user,)).fetchone()
            created_by = admin_row[0] if admin_row else None
            cursor.execute(
                """
                INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Active')
                """,
                (title, desc, cat, ev_date, ev_time, venue, cap, created_by),
            )

    sample_regs = [
        ("SC-E001-A1B2C3", "23CS101", "Campus Hackathon 2026: Build for Sustainability"),
        ("SC-E002-D4E5F6", "23CS101", "Hands-On Flask & MySQL Web Development Workshop"),
        ("SC-E001-G7H8J9", "23IT114", "Campus Hackathon 2026: Build for Sustainability"),
        ("SC-E003-K1L2M3", "24EC042", "Annual Cultural Fest: Kalotsav Auditions"),
    ]

    for reg_code, roll_no, ev_title in sample_regs:
        stu = cursor.execute("SELECT student_id FROM students WHERE roll_number = ?", (roll_no,)).fetchone()
        ev = cursor.execute("SELECT event_id FROM events WHERE title = ?", (ev_title,)).fetchone()
        if stu and ev:
            cursor.execute(
                """
                INSERT OR IGNORE INTO registrations (registration_code, student_id, event_id, registration_status, checked_in)
                VALUES (?, ?, ?, 'Confirmed', 0)
                """,
                (reg_code, stu[0], ev[0]),
            )


def main():
    parser = argparse.ArgumentParser(description="Initialize Smart Campus SQLite database.")
    parser.add_argument("--seed", action="store_true", help="Also insert sample seed data.")
    args = parser.parse_args()

    db_path = Path(Config.SQLITE_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Initializing SQLite database at {db_path}...")

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        if args.seed:
            print("Inserting sample seed data...")
            seed_database(conn)
        conn.commit()
        print("SQLite database setup completed successfully.")
    except Exception as exc:
        conn.rollback()
        print(f"SQLite setup failed: {exc}")
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
