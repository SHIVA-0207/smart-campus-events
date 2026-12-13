"""
Administrator authentication, dashboard analytics, event CRUD management,
student management, CSV participant export, and QR code check-in routes.
"""

import csv
from datetime import datetime
from io import StringIO
from flask import Blueprint, Response, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from config import Config
from db import execute_query, fetch_all, fetch_one
from utils import admin_login_required, to_hhmm_time, to_iso_date

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _validate_event_form(form):
    """Validate create/edit event form inputs and return (cleaned_data, errors)."""
    title = form.get("title", "").strip()
    description = form.get("description", "").strip()
    category = form.get("category", "").strip()
    event_date = form.get("event_date", "").strip()
    event_time = form.get("event_time", "").strip()
    venue = form.get("venue", "").strip()
    capacity_raw = form.get("capacity", "").strip()
    status = form.get("status", "Active").strip()

    errors = []
    if len(title) < 3 or len(title) > 150:
        errors.append("Event title must be between 3 and 150 characters.")
    if len(description) < 10:
        errors.append("Please enter an event description (at least 10 characters).")
    if category not in Config.EVENT_CATEGORIES:
        errors.append("Please select a valid event category.")
    try:
        datetime.strptime(event_date, "%Y-%m-%d")
    except ValueError:
        errors.append("Please provide a valid event date (YYYY-MM-DD).")
    try:
        datetime.strptime(event_time, "%H:%M")
    except ValueError:
        errors.append("Please provide a valid event time (HH:MM).")
    if len(venue) < 2 or len(venue) > 150:
        errors.append("Venue must be between 2 and 150 characters.")
    try:
        capacity = int(capacity_raw)
        if capacity <= 0 or capacity > 10000:
            errors.append("Event capacity must be between 1 and 10,000.")
    except ValueError:
        capacity = 0
        errors.append("Please enter a valid numeric capacity.")
    if status not in ("Active", "Cancelled", "Completed"):
        status = "Active"

    cleaned = {
        "title": title,
        "description": description,
        "category": category,
        "event_date": event_date,
        "event_time": event_time,
        "venue": venue,
        "capacity": capacity if capacity_raw.isdigit() else capacity_raw,
        "status": status,
    }
    return cleaned, errors


@admin_bp.route("/login", methods=["GET", "POST"])
def admin_login():
    """Authenticate an administrator using username or email and password."""
    if session.get("admin_id"):
        return redirect(url_for("admin.dashboard"))

    identifier = ""
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        if not identifier or not password:
            flash("Please enter both admin username/email and password.", "danger")
            return render_template("admin/login.html", identifier=identifier)

        admin = fetch_one(
            """
            SELECT admin_id, username, full_name, email, password_hash, role
            FROM admins
            WHERE LOWER(username) = LOWER(%s) OR LOWER(email) = LOWER(%s)
            """,
            (identifier, identifier),
        )

        if not admin or not check_password_hash(admin["password_hash"], password):
            flash("Invalid admin credentials.", "danger")
            return render_template("admin/login.html", identifier=identifier)

        # Clear student session keys to avoid mixed-role UI states
        session.pop("student_id", None)
        session.pop("student_name", None)
        session.pop("student_roll", None)

        session["admin_id"] = admin["admin_id"]
        session["admin_name"] = admin["full_name"]
        session["admin_role"] = admin["role"]

        flash(f"Logged in as {admin['full_name']} ({admin['role']}).", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("admin/login.html", identifier=identifier)


@admin_bp.route("/logout")
def admin_logout():
    """Log out the current administrator."""
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    session.pop("admin_role", None)
    flash("Admin session ended.", "info")
    return redirect(url_for("admin.admin_login"))


@admin_bp.route("/dashboard")
@admin_login_required
def dashboard():
    """Display overall campus statistics, recent registrations, and category summary."""
    stats = fetch_one(
        """
        SELECT
            (SELECT COUNT(*) FROM students) AS total_students,
            (SELECT COUNT(*) FROM events) AS total_events,
            (SELECT COUNT(*) FROM events WHERE status = 'Active' AND event_date >= CURDATE()) AS upcoming_events,
            (SELECT COUNT(*) FROM registrations WHERE registration_status = 'Confirmed') AS total_registrations,
            (SELECT COUNT(*) FROM registrations WHERE registration_status = 'Confirmed' AND checked_in = TRUE) AS total_checked_in
        """
    ) or {}

    recent_registrations = fetch_all(
        """
        SELECT r.registration_code, r.registered_at, r.checked_in,
               s.full_name AS student_name, s.roll_number, s.department,
               e.event_id, e.title AS event_title, e.category
        FROM registrations r
        JOIN students s ON r.student_id = s.student_id
        JOIN events e ON r.event_id = e.event_id
        WHERE r.registration_status = 'Confirmed'
        ORDER BY r.registered_at DESC
        LIMIT 8
        """
    )

    category_summary = fetch_all(
        """
        SELECT e.category,
               COUNT(DISTINCT e.event_id) AS event_count,
               COUNT(r.registration_id) AS registration_count
        FROM events e
        LEFT JOIN registrations r
            ON e.event_id = r.event_id AND r.registration_status = 'Confirmed'
        GROUP BY e.category
        ORDER BY event_count DESC, e.category ASC
        """
    )

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_registrations=recent_registrations,
        category_summary=category_summary,
    )


@admin_bp.route("/events")
@admin_login_required
def manage_events():
    """List all events with search, category filter, and registration counts."""
    search_query = request.args.get("q", "").strip()
    selected_category = request.args.get("category", "").strip()

    conditions = ["1=1"]
    params = []
    if selected_category and selected_category in Config.EVENT_CATEGORIES:
        conditions.append("e.category = %s")
        params.append(selected_category)
    else:
        selected_category = ""

    if search_query:
        like_term = f"%{search_query}%"
        conditions.append("(e.title LIKE %s OR e.venue LIKE %s)")
        params.extend([like_term, like_term])

    where_clause = " AND ".join(conditions)
    events_list = fetch_all(
        f"""
        SELECT e.event_id, e.title, e.category, e.event_date, e.event_time,
               e.venue, e.capacity, e.status,
               COUNT(r.registration_id) AS registered_count,
               COALESCE(SUM(CASE WHEN r.checked_in = TRUE THEN 1 ELSE 0 END), 0) AS checked_in_count
        FROM events e
        LEFT JOIN registrations r
            ON e.event_id = r.event_id AND r.registration_status = 'Confirmed'
        WHERE {where_clause}
        GROUP BY e.event_id
        ORDER BY e.event_date DESC, e.event_time ASC
        """,
        params,
    )

    return render_template(
        "admin/manage_events.html",
        events=events_list,
        categories=Config.EVENT_CATEGORIES,
        search_query=search_query,
        selected_category=selected_category,
    )


@admin_bp.route("/events/create", methods=["GET", "POST"])
@admin_login_required
def create_event():
    """Create a new college event."""
    form_data = {"status": "Active"}
    if request.method == "POST":
        form_data, errors = _validate_event_form(request.form)
        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "admin/event_form.html",
                mode="create",
                categories=Config.EVENT_CATEGORIES,
                form_data=form_data,
            )

        execute_query(
            """
            INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                form_data["title"],
                form_data["description"],
                form_data["category"],
                form_data["event_date"],
                f"{form_data['event_time']}:00",
                form_data["venue"],
                int(form_data["capacity"]),
                session["admin_id"],
                form_data["status"],
            ),
        )
        flash(f"Event '{form_data['title']}' created successfully.", "success")
        return redirect(url_for("admin.manage_events"))

    return render_template(
        "admin/event_form.html",
        mode="create",
        categories=Config.EVENT_CATEGORIES,
        form_data=form_data,
    )


@admin_bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
@admin_login_required
def edit_event(event_id):
    """Edit an existing college event."""
    event = fetch_one("SELECT * FROM events WHERE event_id = %s", (event_id,))
    if not event:
        flash("Event not found.", "warning")
        return redirect(url_for("admin.manage_events"))

    if request.method == "POST":
        form_data, errors = _validate_event_form(request.form)
        if not errors:
            confirmed = fetch_one(
                "SELECT COUNT(*) AS cnt FROM registrations WHERE event_id = %s AND registration_status = 'Confirmed'",
                (event_id,),
            )
            if confirmed and int(form_data["capacity"]) < confirmed["cnt"]:
                errors.append(
                    f"Capacity cannot be less than currently confirmed registrations ({confirmed['cnt']})."
                )

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "admin/event_form.html",
                mode="edit",
                event_id=event_id,
                categories=Config.EVENT_CATEGORIES,
                form_data=form_data,
            )

        execute_query(
            """
            UPDATE events
            SET title = %s, description = %s, category = %s, event_date = %s,
                event_time = %s, venue = %s, capacity = %s, status = %s
            WHERE event_id = %s
            """,
            (
                form_data["title"],
                form_data["description"],
                form_data["category"],
                form_data["event_date"],
                f"{form_data['event_time']}:00",
                form_data["venue"],
                int(form_data["capacity"]),
                form_data["status"],
                event_id,
            ),
        )
        flash(f"Event '{form_data['title']}' updated successfully.", "success")
        return redirect(url_for("admin.manage_events"))

    form_data = {
        "title": event["title"],
        "description": event["description"],
        "category": event["category"],
        "event_date": to_iso_date(event["event_date"]),
        "event_time": to_hhmm_time(event["event_time"]),
        "venue": event["venue"],
        "capacity": event["capacity"],
        "status": event["status"],
    }
    return render_template(
        "admin/event_form.html",
        mode="edit",
        event_id=event_id,
        categories=Config.EVENT_CATEGORIES,
        form_data=form_data,
    )


@admin_bp.route("/events/<int:event_id>/delete", methods=["POST"])
@admin_login_required
def delete_event(event_id):
    """Delete an event and its associated registrations."""
    event = fetch_one("SELECT title FROM events WHERE event_id = %s", (event_id,))
    if not event:
        flash("Event not found.", "warning")
        return redirect(url_for("admin.manage_events"))

    execute_query("DELETE FROM events WHERE event_id = %s", (event_id,))
    flash(f"Event '{event['title']}' has been deleted.", "info")
    return redirect(url_for("admin.manage_events"))


@admin_bp.route("/events/<int:event_id>/registrations")
@admin_login_required
def event_registrations(event_id):
    """View all registered participants for a specific event."""
    event = fetch_one("SELECT * FROM events WHERE event_id = %s", (event_id,))
    if not event:
        flash("Event not found.", "warning")
        return redirect(url_for("admin.manage_events"))

    participants = fetch_all(
        """
        SELECT r.registration_id, r.registration_code, r.registration_status,
               r.checked_in, r.checked_in_at, r.registered_at,
               s.roll_number, s.full_name, s.email, s.department, s.year_of_study, s.phone
        FROM registrations r
        JOIN students s ON r.student_id = s.student_id
        WHERE r.event_id = %s AND r.registration_status = 'Confirmed'
        ORDER BY r.registered_at ASC
        """,
        (event_id,),
    )
    checked_in_count = sum(1 for p in participants if p["checked_in"])

    return render_template(
        "admin/event_registrations.html",
        event=event,
        participants=participants,
        checked_in_count=checked_in_count,
    )


@admin_bp.route("/events/<int:event_id>/export")
@admin_login_required
def export_event_registrations(event_id):
    """Download participant list for an event as a CSV file."""
    event = fetch_one("SELECT title FROM events WHERE event_id = %s", (event_id,))
    if not event:
        flash("Event not found.", "warning")
        return redirect(url_for("admin.manage_events"))

    participants = fetch_all(
        """
        SELECT r.registration_code, s.roll_number, s.full_name, s.email,
               s.department, s.year_of_study, s.phone,
               r.checked_in, r.checked_in_at, r.registered_at
        FROM registrations r
        JOIN students s ON r.student_id = s.student_id
        WHERE r.event_id = %s AND r.registration_status = 'Confirmed'
        ORDER BY s.roll_number ASC
        """,
        (event_id,),
    )

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Registration ID",
            "Roll Number",
            "Full Name",
            "Email",
            "Department",
            "Year",
            "Phone",
            "Checked In",
            "Checked In Time",
            "Registered At",
        ]
    )
    for row in participants:
        writer.writerow(
            [
                row["registration_code"],
                row["roll_number"],
                row["full_name"],
                row["email"],
                row["department"],
                row["year_of_study"],
                row["phone"],
                "Yes" if row["checked_in"] else "No",
                row["checked_in_at"] or "",
                row["registered_at"] or "",
            ]
        )

    safe_title = "".join(ch if ch.isalnum() else "_" for ch in event["title"])[:40].strip("_") or f"Event_{event_id}"
    filename = f"Participants_{safe_title}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@admin_bp.route("/students")
@admin_login_required
def manage_students():
    """View, search, and toggle activation status of student accounts."""
    search_query = request.args.get("q", "").strip()
    conditions = ["1=1"]
    params = []

    if search_query:
        like_term = f"%{search_query}%"
        conditions.append(
            "(s.full_name LIKE %s OR s.roll_number LIKE %s OR s.email LIKE %s OR s.department LIKE %s)"
        )
        params.extend([like_term, like_term, like_term, like_term])

    where_clause = " AND ".join(conditions)
    students_list = fetch_all(
        f"""
        SELECT s.student_id, s.roll_number, s.full_name, s.email, s.department,
               s.year_of_study, s.phone, s.is_active, s.created_at,
               COUNT(r.registration_id) AS registration_count
        FROM students s
        LEFT JOIN registrations r
            ON s.student_id = r.student_id AND r.registration_status = 'Confirmed'
        WHERE {where_clause}
        GROUP BY s.student_id
        ORDER BY s.created_at DESC
        """,
        params,
    )

    return render_template(
        "admin/manage_students.html",
        students=students_list,
        search_query=search_query,
    )


@admin_bp.route("/students/<int:student_id>/toggle", methods=["POST"])
@admin_login_required
def toggle_student_status(student_id):
    """Enable or disable a student account."""
    student = fetch_one(
        "SELECT student_id, full_name, is_active FROM students WHERE student_id = %s",
        (student_id,),
    )
    if not student:
        flash("Student not found.", "warning")
        return redirect(url_for("admin.manage_students"))

    new_state = not bool(student["is_active"])
    execute_query(
        "UPDATE students SET is_active = %s WHERE student_id = %s",
        (new_state, student_id),
    )
    state_label = "activated" if new_state else "deactivated"
    flash(f"Student account for {student['full_name']} has been {state_label}.", "info")
    return redirect(url_for("admin.manage_students"))


@admin_bp.route("/checkin")
@admin_login_required
def checkin_desk():
    """QR Code Event Check-In Desk page for event-day verification."""
    selected_event_id = request.args.get("event_id", "").strip()
    active_events = fetch_all(
        """
        SELECT event_id, title, event_date, venue
        FROM events
        WHERE status = 'Active'
        ORDER BY event_date ASC
        """
    )

    recent_checkins = fetch_all(
        """
        SELECT r.registration_code, r.checked_in_at,
               s.full_name, s.roll_number, s.department,
               e.title AS event_title
        FROM registrations r
        JOIN students s ON r.student_id = s.student_id
        JOIN events e ON r.event_id = e.event_id
        WHERE r.checked_in = TRUE
        ORDER BY r.checked_in_at DESC
        LIMIT 10
        """
    )

    return render_template(
        "admin/checkin.html",
        events=active_events,
        selected_event_id=selected_event_id,
        recent_checkins=recent_checkins,
    )


@admin_bp.route("/api/checkin", methods=["POST"])
@admin_login_required
def api_checkin():
    """
    JSON API endpoint for QR scanner / manual registration ID check-in.
    Validates registration code, optional event filter, and prevents duplicate check-in.
    """
    data = request.get_json(silent=True) or {}
    reg_code = (data.get("registration_code") or "").strip().upper()
    event_id_filter = data.get("event_id")

    if not reg_code:
        return jsonify({"ok": False, "status": "invalid", "message": "Please enter or scan a Registration ID."}), 400

    reg = fetch_one(
        """
        SELECT r.registration_id, r.registration_code, r.registration_status,
               r.checked_in, r.checked_in_at, r.event_id,
               s.full_name, s.roll_number, s.department, s.year_of_study,
               e.title AS event_title, e.event_date, e.venue, e.status AS event_status
        FROM registrations r
        JOIN students s ON r.student_id = s.student_id
        JOIN events e ON r.event_id = e.event_id
        WHERE UPPER(r.registration_code) = %s
        """,
        (reg_code,),
    )

    if not reg:
        return jsonify(
            {
                "ok": False,
                "status": "not_found",
                "message": f"No registration found for ID '{reg_code}'.",
            }
        ), 404

    if reg["event_status"] == "Cancelled":
        return jsonify(
            {
                "ok": False,
                "status": "event_cancelled",
                "message": f"Check-in blocked: '{reg['event_title']}' has been cancelled.",
            }
        ), 409

    if event_id_filter and str(event_id_filter).isdigit() and int(event_id_filter) != reg["event_id"]:
        return jsonify(
            {
                "ok": False,
                "status": "wrong_event",
                "message": f"Pass belongs to '{reg['event_title']}', not the currently selected event.",
                "participant": {
                    "registration_code": reg["registration_code"],
                    "full_name": reg["full_name"],
                    "roll_number": reg["roll_number"],
                    "event_title": reg["event_title"],
                },
            }
        ), 409

    if reg["registration_status"] != "Confirmed":
        return jsonify(
            {
                "ok": False,
                "status": "cancelled",
                "message": f"Registration {reg['registration_code']} was cancelled.",
            }
        ), 409

    if reg["checked_in"]:
        return jsonify(
            {
                "ok": False,
                "status": "already_checked_in",
                "message": f"{reg['full_name']} ({reg['roll_number']}) is already checked in.",
                "checked_in_at": str(reg["checked_in_at"] or ""),
                "participant": {
                    "registration_code": reg["registration_code"],
                    "full_name": reg["full_name"],
                    "roll_number": reg["roll_number"],
                    "department": reg["department"],
                    "event_title": reg["event_title"],
                },
            }
        ), 200

    now_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    execute_query(
        """
        UPDATE registrations
        SET checked_in = TRUE, checked_in_at = %s
        WHERE registration_id = %s
        """,
        (now_dt, reg["registration_id"]),
    )

    return jsonify(
        {
            "ok": True,
            "status": "checked_in",
            "message": f"Check-in successful for {reg['full_name']} ({reg['roll_number']}).",
            "checked_in_at": now_dt,
            "participant": {
                "registration_code": reg["registration_code"],
                "full_name": reg["full_name"],
                "roll_number": reg["roll_number"],
                "department": reg["department"],
                "event_title": reg["event_title"],
            },
        }
    ), 200
