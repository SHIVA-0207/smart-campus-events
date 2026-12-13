"""
Student authentication, registration, dashboard, and profile management routes.
"""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from pymysql.err import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from db import execute_query, fetch_all, fetch_one
from utils import (
    normalize_phone,
    student_login_required,
    validate_email,
    validate_phone,
    validate_roll_number,
)

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle new student account creation with input validation."""
    if session.get("student_id"):
        return redirect(url_for("auth.dashboard"))

    form_data = {}
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        roll_number = request.form.get("roll_number", "").strip().upper()
        email = request.form.get("email", "").strip().lower()
        department = request.form.get("department", "").strip()
        year_raw = request.form.get("year_of_study", "").strip()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {
            "full_name": full_name,
            "roll_number": roll_number,
            "email": email,
            "department": department,
            "year_of_study": year_raw,
            "phone": phone,
        }

        errors = []
        if len(full_name) < 2 or len(full_name) > 100:
            errors.append("Full name must be between 2 and 100 characters.")
        if not validate_roll_number(roll_number):
            errors.append("Roll number must be 3-30 characters (letters, numbers, - or _).")
        if not validate_email(email):
            errors.append("Please enter a valid college email address.")
        if department not in Config.DEPARTMENTS:
            errors.append("Please select a valid department from the list.")
        try:
            year_of_study = int(year_raw)
            if year_of_study < 1 or year_of_study > 4:
                errors.append("Year of study must be between 1 and 4.")
        except ValueError:
            year_of_study = 0
            errors.append("Please select a valid year of study.")
        if not validate_phone(phone):
            errors.append("Phone number must contain 10 to 15 digits.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters long.")
        if password != confirm_password:
            errors.append("Password and confirm password do not match.")

        if not errors:
            existing = fetch_one(
                "SELECT student_id, email, roll_number FROM students WHERE email = %s OR roll_number = %s",
                (email, roll_number),
            )
            if existing:
                if existing["email"] == email:
                    errors.append("An account with this email address already exists.")
                if existing["roll_number"] == roll_number:
                    errors.append("An account with this roll number already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "register.html",
                departments=Config.DEPARTMENTS,
                form_data=form_data,
            )

        password_hash = generate_password_hash(password)
        try:
            execute_query(
                """
                INSERT INTO students (roll_number, full_name, email, department, year_of_study, phone, password_hash)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    roll_number,
                    full_name,
                    email,
                    department,
                    year_of_study,
                    normalize_phone(phone),
                    password_hash,
                ),
            )
        except IntegrityError:
            flash("An account with this email or roll number already exists.", "danger")
            return render_template(
                "register.html",
                departments=Config.DEPARTMENTS,
                form_data=form_data,
            )

        flash("Account created successfully! Please log in with your credentials.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", departments=Config.DEPARTMENTS, form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate student by email or roll number and password."""
    if session.get("student_id"):
        return redirect(url_for("auth.dashboard"))

    identifier = ""
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        if not identifier or not password:
            flash("Please enter both your email/roll number and password.", "danger")
            return render_template("login.html", identifier=identifier)

        student = fetch_one(
            """
            SELECT student_id, roll_number, full_name, email, department, year_of_study,
                   password_hash, is_active
            FROM students
            WHERE LOWER(email) = LOWER(%s) OR UPPER(roll_number) = UPPER(%s)
            """,
            (identifier, identifier),
        )

        if not student or not check_password_hash(student["password_hash"], password):
            flash("Invalid email/roll number or password.", "danger")
            return render_template("login.html", identifier=identifier)

        if not student["is_active"]:
            flash("Your student account is currently deactivated. Please contact the campus admin.", "danger")
            return render_template("login.html", identifier=identifier)

        # Clear any active admin session so navigation role stays unambiguous
        session.pop("admin_id", None)
        session.pop("admin_name", None)
        session.pop("admin_role", None)

        session["student_id"] = student["student_id"]
        session["student_name"] = student["full_name"]
        session["student_roll"] = student["roll_number"]

        flash(f"Welcome back, {student['full_name']}!", "success")
        return redirect(url_for("auth.dashboard"))

    return render_template("login.html", identifier=identifier)


@auth_bp.route("/logout")
def logout():
    """Log out the current student."""
    session.pop("student_id", None)
    session.pop("student_name", None)
    session.pop("student_roll", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("events.index"))


@auth_bp.route("/dashboard")
@student_login_required
def dashboard():
    """Display student's registered events, upcoming campus events, and profile summary."""
    student_id = session["student_id"]
    student = fetch_one(
        """
        SELECT student_id, roll_number, full_name, email, department, year_of_study, phone, is_active, created_at
        FROM students
        WHERE student_id = %s
        """,
        (student_id,),
    )
    if not student or not student["is_active"]:
        session.pop("student_id", None)
        session.pop("student_name", None)
        session.pop("student_roll", None)
        flash("Your student session is no longer active. Please log in again.", "warning")
        return redirect(url_for("auth.login"))

    registered_events = fetch_all(
        """
        SELECT r.registration_id, r.registration_code, r.registration_status,
               r.checked_in, r.checked_in_at, r.registered_at,
               e.event_id, e.title, e.category, e.event_date, e.event_time, e.venue, e.status AS event_status
        FROM registrations r
        JOIN events e ON r.event_id = e.event_id
        WHERE r.student_id = %s AND r.registration_status = 'Confirmed'
        ORDER BY e.event_date ASC, e.event_time ASC
        """,
        (student_id,),
    )

    upcoming_events = fetch_all(
        """
        SELECT e.event_id, e.title, e.description, e.category, e.event_date, e.event_time,
               e.venue, e.capacity, e.status,
               COUNT(r.registration_id) AS registered_count,
               MAX(CASE WHEN r.student_id = %s THEN 1 ELSE 0 END) AS is_registered
        FROM events e
        LEFT JOIN registrations r
            ON e.event_id = r.event_id AND r.registration_status = 'Confirmed'
        WHERE e.status = 'Active' AND e.event_date >= CURDATE()
        GROUP BY e.event_id
        ORDER BY e.event_date ASC, e.event_time ASC
        """,
        (student_id,),
    )

    checked_in_count = sum(1 for item in registered_events if item["checked_in"])

    return render_template(
        "student_dashboard.html",
        student=student,
        registered_events=registered_events,
        upcoming_events=upcoming_events,
        checked_in_count=checked_in_count,
    )


@auth_bp.route("/profile", methods=["GET", "POST"])
@student_login_required
def profile():
    """Allow students to view and update their profile details and password."""
    student_id = session["student_id"]
    student = fetch_one(
        """
        SELECT student_id, roll_number, full_name, email, department, year_of_study, phone, password_hash, is_active
        FROM students
        WHERE student_id = %s
        """,
        (student_id,),
    )
    if not student or not student["is_active"]:
        session.pop("student_id", None)
        session.pop("student_name", None)
        session.pop("student_roll", None)
        flash("Your student session is no longer active. Please log in again.", "warning")
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        department = request.form.get("department", "").strip()
        year_raw = request.form.get("year_of_study", "").strip()
        phone = request.form.get("phone", "").strip()
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = []
        if len(full_name) < 2 or len(full_name) > 100:
            errors.append("Full name must be between 2 and 100 characters.")
        if department not in Config.DEPARTMENTS:
            errors.append("Please select a valid department.")
        try:
            year_of_study = int(year_raw)
            if year_of_study < 1 or year_of_study > 4:
                errors.append("Year of study must be between 1 and 4.")
        except ValueError:
            year_of_study = student["year_of_study"]
            errors.append("Please select a valid year of study.")
        if not validate_phone(phone):
            errors.append("Phone number must contain 10 to 15 digits.")

        update_password = False
        if new_password or confirm_password or current_password:
            if not current_password:
                errors.append("Enter your current password to set a new password.")
            elif not check_password_hash(student["password_hash"], current_password):
                errors.append("Current password is incorrect.")
            elif len(new_password) < 6:
                errors.append("New password must be at least 6 characters long.")
            elif new_password != confirm_password:
                errors.append("New password and confirmation do not match.")
            else:
                update_password = True

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "student_profile.html",
                student=student,
                departments=Config.DEPARTMENTS,
            )

        if update_password:
            execute_query(
                """
                UPDATE students
                SET full_name = %s, department = %s, year_of_study = %s, phone = %s, password_hash = %s
                WHERE student_id = %s
                """,
                (
                    full_name,
                    department,
                    year_of_study,
                    normalize_phone(phone),
                    generate_password_hash(new_password),
                    student_id,
                ),
            )
        else:
            execute_query(
                """
                UPDATE students
                SET full_name = %s, department = %s, year_of_study = %s, phone = %s
                WHERE student_id = %s
                """,
                (full_name, department, year_of_study, normalize_phone(phone), student_id),
            )

        session["student_name"] = full_name
        flash("Your profile has been updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template(
        "student_profile.html",
        student=student,
        departments=Config.DEPARTMENTS,
    )
