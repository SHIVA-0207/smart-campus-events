"""
End-to-end automated test suite for Smart Campus - College Event Management System.

Tests all major functionalities through Flask's test client:
1. Student registration, validation, duplicate prevention, login, and profile update
2. Public event listing, keyword search, category filter, and event detail view
3. Event registration, unique registration ID generation, duplicate prevention,
   capacity limit enforcement, registration cancellation & re-registration
4. QR code PNG generation and PDF confirmation download
5. Admin login, dashboard metrics, event CRUD, participant CSV export,
   student management (activate/deactivate), and QR code check-in API
"""

from datetime import date, timedelta
import re
import sqlite3
import sys
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import db as db_module  # noqa: E402
from app import create_app  # noqa: E402


# ---------------------------------------------------------------------------
# Lightweight SQLite Adapter (used only in tests when MySQL server is absent)
# ---------------------------------------------------------------------------

class _CompatCursor:
    """Translates MySQL parameterized %s queries to SQLite ? queries and returns dicts."""

    def __init__(self, sqlite_conn):
        self._conn = sqlite_conn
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


class _CompatConnection:
    def __init__(self, sqlite_conn):
        self._conn = sqlite_conn

    def cursor(self):
        return _CompatCursor(self._conn)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        # Keep in-memory DB alive across test requests; closed in fixture teardown
        pass


def _create_test_sqlite_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(
        """
        CREATE TABLE admins (
            admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Event Coordinator',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE students (
            student_id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_number TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            department TEXT NOT NULL,
            year_of_study INTEGER NOT NULL,
            phone TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            event_date TEXT NOT NULL,
            event_time TEXT NOT NULL,
            venue TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            created_by INTEGER NULL REFERENCES admins(admin_id) ON DELETE SET NULL,
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE registrations (
            registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
            registration_code TEXT NOT NULL UNIQUE,
            student_id INTEGER NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
            event_id INTEGER NOT NULL REFERENCES events(event_id) ON DELETE CASCADE,
            registration_status TEXT NOT NULL DEFAULT 'Confirmed',
            checked_in INTEGER NOT NULL DEFAULT 0,
            checked_in_at TEXT NULL,
            registered_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (student_id, event_id)
        );
        """
    )

    admin_hash = generate_password_hash("Admin@123", method="pbkdf2:sha256")
    student_hash = generate_password_hash("Student@123", method="pbkdf2:sha256")

    conn.execute(
        "INSERT INTO admins (username, full_name, email, password_hash, role) VALUES (?, ?, ?, ?, ?)",
        ("admin", "Dr. Kavitha Ramesh", "admin@smartcampus.edu", admin_hash, "Chief Coordinator"),
    )
    conn.execute(
        """
        INSERT INTO students (roll_number, full_name, email, department, year_of_study, phone, password_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "23CS101",
            "Ananya Sharma",
            "ananya@smartcampus.edu",
            "Computer Science & Engineering",
            3,
            "9876543210",
            student_hash,
        ),
    )

    upcoming_1 = (date.today() + timedelta(days=5)).isoformat()
    upcoming_2 = (date.today() + timedelta(days=10)).isoformat()
    past_date = (date.today() - timedelta(days=3)).isoformat()

    conn.execute(
        """
        INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "Campus Hackathon 2026",
            "A 24-hour coding sprint focused on smart campus solutions and teamwork.",
            "Technical",
            upcoming_1,
            "09:30:00",
            "Main Auditorium",
            1,  # Small capacity to test capacity full enforcement easily
            1,
            "Active",
        ),
    )
    conn.execute(
        """
        INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "Annual Cultural Fest",
            "Music, dance, and drama auditions open for all college departments.",
            "Cultural",
            upcoming_2,
            "16:00:00",
            "Open Air Theatre",
            50,
            1,
            "Active",
        ),
    )
    conn.execute(
        """
        INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "Past Orientation Seminar",
            "Completed orientation seminar from earlier in the semester.",
            "Seminar",
            past_date,
            "10:00:00",
            "Seminar Hall",
            100,
            1,
            "Active",
        ),
    )
    conn.commit()
    return conn


@pytest.fixture
def client(monkeypatch):
    """Provide a Flask test client wired to an isolated fresh database per test."""
    sqlite_conn = _create_test_sqlite_db()
    monkeypatch.setattr(db_module, "get_db_connection", lambda: _CompatConnection(sqlite_conn))

    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client, sqlite_conn

    sqlite_conn.close()


# ---------------------------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------------------------

def login_student(test_client, identifier="23CS101", password="Student@123"):
    return test_client.post(
        "/login",
        data={"identifier": identifier, "password": password},
        follow_redirects=True,
    )


def login_admin(test_client, identifier="admin", password="Admin@123"):
    return test_client.post(
        "/admin/login",
        data={"identifier": identifier, "password": password},
        follow_redirects=True,
    )


# ---------------------------------------------------------------------------
# Test Cases
# ---------------------------------------------------------------------------

def test_home_search_and_category_filter(client):
    test_client, _ = client

    res = test_client.get("/")
    assert res.status_code == 200
    assert b"Campus Hackathon 2026" in res.data
    assert b"Annual Cultural Fest" in res.data
    assert b"Past Orientation Seminar" not in res.data  # Default is upcoming

    # Search by keyword
    res_search = test_client.get("/?q=Hackathon")
    assert b"Campus Hackathon 2026" in res_search.data
    assert b"Annual Cultural Fest" not in res_search.data

    # Filter by category
    res_cat = test_client.get("/?category=Cultural")
    assert b"Annual Cultural Fest" in res_cat.data
    assert b"Campus Hackathon 2026" not in res_cat.data

    # Past events timeframe
    res_past = test_client.get("/?timeframe=past")
    assert b"Past Orientation Seminar" in res_past.data


def test_student_registration_login_and_profile_update(client):
    test_client, _ = client

    # Registration page offers 1st Year through 4th Year (no 5th year)
    reg_page = test_client.get("/register").data
    assert b"1st Year" in reg_page
    assert b"4th Year" in reg_page
    assert b"Year 5" not in reg_page
    assert b"5th Year" not in reg_page

    # Year 5 is rejected for 4-year engineering college
    res_year5 = test_client.post(
        "/register",
        data={
            "full_name": "Fifth Year Test",
            "roll_number": "21CS999",
            "email": "fifth@smartcampus.edu",
            "phone": "9876543299",
            "department": "Computer Science & Engineering",
            "year_of_study": "5",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert b"Year of study must be between 1 and 4" in res_year5.data

    # Create new student (valid 1-4 year)
    res = test_client.post(
        "/register",
        data={
            "full_name": "Rahul Verma",
            "roll_number": "23IT114",
            "email": "rahul@smartcampus.edu",
            "phone": "9876543211",
            "department": "Information Technology",
            "year_of_study": "3",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Account created successfully" in res.data

    # Duplicate email/roll number blocked
    res_dup = test_client.post(
        "/register",
        data={
            "full_name": "Rahul Copy",
            "roll_number": "23IT114",
            "email": "rahul@smartcampus.edu",
            "phone": "9876543211",
            "department": "Information Technology",
            "year_of_study": "3",
            "password": "Password123",
            "confirm_password": "Password123",
        },
        follow_redirects=True,
    )
    assert b"already exists" in res_dup.data

    # Login with new account
    res_login = login_student(test_client, "23IT114", "Password123")
    assert b"Welcome, Rahul Verma" in res_login.data

    # Update profile
    res_profile = test_client.post(
        "/profile",
        data={
            "full_name": "Rahul K. Verma",
            "phone": "9988776655",
            "department": "Computer Science & Engineering",
            "year_of_study": "4",
        },
        follow_redirects=True,
    )
    assert res_profile.status_code == 200
    assert b"Your profile has been updated successfully" in res_profile.data
    assert b"Rahul K. Verma" in res_profile.data


def test_event_registration_duplicate_capacity_qr_and_pdf(client):
    test_client, sqlite_conn = client

    # Register a second student so we can test capacity=1 enforcement
    test_client.post(
        "/register",
        data={
            "full_name": "Priya Nair",
            "roll_number": "24EC042",
            "email": "priya@smartcampus.edu",
            "phone": "9876543212",
            "department": "Electronics & Communication",
            "year_of_study": "2",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )

    # First student logs in and registers for Event 1 (capacity=1)
    login_student(test_client, "23CS101", "Student@123")
    res_reg = test_client.post("/events/1/register", follow_redirects=True)
    assert res_reg.status_code == 200
    assert b"Registration confirmed!" in res_reg.data

    row = sqlite_conn.execute("SELECT registration_code FROM registrations WHERE student_id = 1 AND event_id = 1").fetchone()
    reg_code = row["registration_code"]
    assert reg_code.startswith("SC-E001-")

    # Duplicate registration attempt by same student is prevented
    res_dup = test_client.post("/events/1/register", follow_redirects=True)
    assert b"already registered" in res_dup.data

    # QR code PNG endpoint returns real PNG bytes
    res_qr = test_client.get(f"/registration/{reg_code}/qr.png")
    assert res_qr.status_code == 200
    assert res_qr.mimetype == "image/png"
    assert res_qr.data[:8] == b"\x89PNG\r\n\x1a\n"

    # PDF confirmation download returns valid PDF bytes
    res_pdf = test_client.get(f"/registration/{reg_code}/download")
    assert res_pdf.status_code == 200
    assert res_pdf.mimetype == "application/pdf"
    assert res_pdf.data[:4] == b"%PDF"

    # Logout first student, login second student -> Event 1 should be FULL
    test_client.get("/logout")
    login_student(test_client, "24EC042", "Password123")
    res_full = test_client.post("/events/1/register", follow_redirects=True)
    assert b"reached full capacity" in res_full.data


def test_registration_cancellation_and_reregistration(client):
    test_client, _ = client
    login_student(test_client, "23CS101", "Student@123")

    res = test_client.post("/events/2/register", follow_redirects=True)
    assert b"Registration confirmed!" in res.data

    # Extract reg_code from dashboard
    dash = test_client.get("/dashboard")
    match = re.search(rb"SC-E002-[A-Z0-9]{6}", dash.data)
    assert match is not None
    reg_code = match.group(0).decode()

    # Cancel registration
    res_cancel = test_client.post(f"/registration/{reg_code}/cancel", follow_redirects=True)
    assert b"has been cancelled" in res_cancel.data

    # Re-registering generates a fresh registration ID cleanly
    res_rereg = test_client.post("/events/2/register", follow_redirects=True)
    assert b"Registration confirmed!" in res_rereg.data


def test_admin_event_crud_student_management_csv_and_qr_checkin(client):
    test_client, sqlite_conn = client

    # Student registers for Event 2 first
    login_student(test_client, "23CS101", "Student@123")
    test_client.post("/events/2/register", follow_redirects=True)
    reg_row = sqlite_conn.execute(
        "SELECT registration_code FROM registrations WHERE student_id = 1 AND event_id = 2"
    ).fetchone()
    reg_code = reg_row["registration_code"]
    test_client.get("/logout")

    # Admin logs in
    res_admin = login_admin(test_client)
    assert res_admin.status_code == 200
    assert b"Admin Dashboard" in res_admin.data

    # Create a new event
    future_date = (date.today() + timedelta(days=20)).isoformat()
    res_create = test_client.post(
        "/admin/events/create",
        data={
            "title": "AI & Robotics Workshop",
            "category": "Workshop",
            "capacity": "80",
            "event_date": future_date,
            "event_time": "10:00",
            "venue": "Lab 301",
            "status": "Active",
            "description": "Hands-on session covering sensors, robotics, and Python inference.",
        },
        follow_redirects=True,
    )
    assert b"created successfully" in res_create.data
    assert b"AI &amp; Robotics Workshop" in res_create.data or b"AI & Robotics Workshop" in res_create.data

    # Edit event 2
    res_edit = test_client.post(
        "/admin/events/2/edit",
        data={
            "title": "Annual Cultural Fest (Updated)",
            "category": "Cultural",
            "capacity": "60",
            "event_date": future_date,
            "event_time": "17:00",
            "venue": "Main Auditorium",
            "status": "Active",
            "description": "Updated venue and extended capacity for all performers.",
        },
        follow_redirects=True,
    )
    assert b"updated successfully" in res_edit.data

    # Export participants CSV for event 2
    res_csv = test_client.get("/admin/events/2/export")
    assert res_csv.status_code == 200
    assert res_csv.mimetype == "text/csv"
    assert reg_code.encode() in res_csv.data
    assert b"Ananya Sharma" in res_csv.data

    # QR Check-In API: First scan succeeds
    res_checkin = test_client.post(
        "/admin/api/checkin",
        json={"registration_code": reg_code, "event_id": "2"},
    )
    assert res_checkin.status_code == 200
    payload = res_checkin.get_json()
    assert payload["ok"] is True
    assert payload["status"] == "checked_in"
    assert payload["participant"]["roll_number"] == "23CS101"

    # Second scan detects duplicate check-in
    res_dup_checkin = test_client.post(
        "/admin/api/checkin",
        json={"registration_code": reg_code},
    )
    assert res_dup_checkin.status_code == 200
    dup_payload = res_dup_checkin.get_json()
    assert dup_payload["status"] == "already_checked_in"

    # Unknown registration ID returns 404
    res_invalid = test_client.post(
        "/admin/api/checkin",
        json={"registration_code": "SC-E999-INVALID"},
    )
    assert res_invalid.status_code == 404

    # Deactivate and reactivate student
    res_toggle = test_client.post("/admin/students/1/toggle", follow_redirects=True)
    assert b"deactivated" in res_toggle.data

    # Verify admin pages render cleanly
    assert test_client.get("/admin/events").status_code == 200
    assert test_client.get("/admin/students").status_code == 200
    assert test_client.get("/admin/events/2/registrations").status_code == 200
    assert test_client.get("/admin/checkin").status_code == 200

    # Deactivated student cannot log in
    test_client.get("/admin/logout")
    res_blocked = login_student(test_client, "23CS101", "Student@123")
    assert b"deactivated" in res_blocked.data

    # Delete event 3 as admin
    login_admin(test_client)
    res_del = test_client.post("/admin/events/3/delete", follow_redirects=True)
    assert b"has been deleted" in res_del.data


def test_event_detail_and_error_page(client):
    test_client, _ = client
    res_detail = test_client.get("/events/1")
    assert res_detail.status_code == 200
    assert b"Campus Hackathon 2026" in res_detail.data

    res_404 = test_client.get("/nonexistent-route")
    assert res_404.status_code == 404
    assert b"Error 404" in res_404.data

    res_405 = test_client.get("/events/1/register")
    assert res_405.status_code == 405
    assert b"Error 405" in res_405.data

    res_fav = test_client.get("/favicon.ico")
    assert res_fav.status_code == 200
    assert res_fav.mimetype == "image/svg+xml"


def test_password_preview_toggles_and_login_edge_cases(client):
    test_client, sqlite_conn = client

    # Verify password preview toggle buttons exist on all login/register/profile portals
    assert b'data-toggle-password="login_password"' in test_client.get("/login").data
    assert b'data-toggle-password="reg_password"' in test_client.get("/register").data
    assert b'data-toggle-password="reg_confirm_password"' in test_client.get("/register").data
    assert b'data-toggle-password="admin_password"' in test_client.get("/admin/login").data

    # Invalid student login does not log in or crash
    res_bad_stu = login_student(test_client, "23CS101", "WrongPassword")
    assert b"Invalid email/roll number or password" in res_bad_stu.data

    # Invalid admin login does not log in or crash
    res_bad_adm = login_admin(test_client, "admin", "WrongPassword")
    assert b"Invalid admin credentials" in res_bad_adm.data

    # Valid student login -> profile page has all 3 password preview toggles
    login_student(test_client, "ananya@smartcampus.edu", "Student@123")
    profile_html = test_client.get("/profile").data
    assert b'data-toggle-password="current_password"' in profile_html
    assert b'data-toggle-password="new_password"' in profile_html
    assert b'data-toggle-password="confirm_password"' in profile_html

    # If student is deactivated mid-session, dashboard safely clears session & redirects
    sqlite_conn.execute("UPDATE students SET is_active = 0 WHERE student_id = 1")
    sqlite_conn.commit()
    res_stale = test_client.get("/dashboard", follow_redirects=True)
    assert res_stale.status_code == 200
    assert b"Student Login" in res_stale.data
