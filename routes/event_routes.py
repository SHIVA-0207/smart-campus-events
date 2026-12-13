"""
Public & student event browsing, search, category filtering, registration,
QR ticket viewing, and PDF confirmation download routes.
"""

from datetime import date
from flask import Blueprint, Response, flash, redirect, render_template, request, session, url_for

from config import Config
from db import db_cursor, execute_query, fetch_all, fetch_one
from utils import (
    generate_confirmation_pdf,
    generate_qr_png_bytes,
    generate_registration_code,
    student_login_required,
    to_iso_date,
)

events_bp = Blueprint("events", __name__)


def _get_registration_details(reg_code):
    """Fetch complete registration, student, and event details by registration_code."""
    return fetch_one(
        """
        SELECT r.registration_id, r.registration_code, r.registration_status,
               r.checked_in, r.checked_in_at, r.registered_at,
               s.student_id, s.roll_number, s.full_name, s.email, s.department, s.year_of_study, s.phone,
               e.event_id, e.title AS event_title, e.description, e.category,
               e.event_date, e.event_time, e.venue, e.capacity, e.status AS event_status
        FROM registrations r
        JOIN students s ON r.student_id = s.student_id
        JOIN events e ON r.event_id = e.event_id
        WHERE r.registration_code = %s
        """,
        (reg_code,),
    )


def _authorize_registration_access(reg):
    """Return True if the current user owns the registration or is a logged-in admin."""
    if not reg:
        return False
    if session.get("admin_id"):
        return True
    if session.get("student_id") and session.get("student_id") == reg["student_id"]:
        return True
    return False


@events_bp.route("/")
@events_bp.route("/events")
def index():
    """
    Home page & Event Directory.
    Supports keyword search (?q=), category filtering (?category=), and timeframe (?timeframe=).
    """
    search_query = request.args.get("q", "").strip()
    selected_category = request.args.get("category", "").strip()
    timeframe = request.args.get("timeframe", "upcoming").strip().lower()
    if timeframe not in ("upcoming", "all", "past"):
        timeframe = "upcoming"

    if timeframe == "upcoming":
        base_time_cond = "e.status = 'Active' AND e.event_date >= CURDATE()"
    elif timeframe == "past":
        base_time_cond = "(e.event_date < CURDATE() OR e.status = 'Completed') AND e.status != 'Cancelled'"
    else:
        base_time_cond = "e.status != 'Cancelled'"

    conditions = [base_time_cond]
    params = []

    if selected_category and selected_category in Config.EVENT_CATEGORIES:
        conditions.append("e.category = %s")
        params.append(selected_category)
    else:
        selected_category = ""

    if search_query:
        like_term = f"%{search_query}%"
        conditions.append("(e.title LIKE %s OR e.description LIKE %s OR e.venue LIKE %s)")
        params.extend([like_term, like_term, like_term])

    where_clause = " AND ".join(conditions)
    student_id = session.get("student_id") or 0

    events_list = fetch_all(
        f"""
        SELECT e.event_id, e.title, e.description, e.category, e.event_date, e.event_time,
               e.venue, e.capacity, e.status,
               COUNT(r.registration_id) AS registered_count,
               MAX(CASE WHEN r.student_id = %s THEN 1 ELSE 0 END) AS is_registered,
               MAX(CASE WHEN r.student_id = %s THEN r.registration_code ELSE NULL END) AS my_reg_code
        FROM events e
        LEFT JOIN registrations r
            ON e.event_id = r.event_id AND r.registration_status = 'Confirmed'
        WHERE {where_clause}
        GROUP BY e.event_id
        ORDER BY e.event_date ASC, e.event_time ASC
        """,
        [student_id, student_id] + params,
    )

    cat_rows = fetch_all(
        f"""
        SELECT e.category, COUNT(*) AS cnt
        FROM events e
        WHERE {base_time_cond}
        GROUP BY e.category
        """
    )
    category_counts = {cat: 0 for cat in Config.EVENT_CATEGORIES}
    for row in cat_rows:
        if row["category"] in category_counts:
            category_counts[row["category"]] = row["cnt"]
    total_timeframe_events = sum(category_counts.values())

    campus_stats = fetch_one(
        """
        SELECT
            (SELECT COUNT(*) FROM events WHERE status = 'Active' AND event_date >= CURDATE()) AS upcoming_count,
            (SELECT COUNT(*) FROM students WHERE is_active = TRUE) AS student_count,
            (SELECT COUNT(*) FROM registrations WHERE registration_status = 'Confirmed') AS registration_count
        """
    ) or {"upcoming_count": 0, "student_count": 0, "registration_count": 0}

    return render_template(
        "index.html",
        events=events_list,
        campus_stats=campus_stats,
        categories=Config.EVENT_CATEGORIES,
        category_counts=category_counts,
        total_timeframe_events=total_timeframe_events,
        search_query=search_query,
        selected_category=selected_category,
        timeframe=timeframe,
        today_iso=date.today().isoformat(),
    )


@events_bp.route("/events/<int:event_id>")
def event_detail(event_id):
    """Display full details for a single event including seat availability and registration status."""
    event = fetch_one(
        """
        SELECT e.event_id, e.title, e.description, e.category, e.event_date, e.event_time,
               e.venue, e.capacity, e.status,
               a.full_name AS organizer_name,
               COUNT(r.registration_id) AS registered_count
        FROM events e
        LEFT JOIN admins a ON e.created_by = a.admin_id
        LEFT JOIN registrations r
            ON e.event_id = r.event_id AND r.registration_status = 'Confirmed'
        WHERE e.event_id = %s
        GROUP BY e.event_id
        """,
        (event_id,),
    )

    if not event:
        flash("The requested event could not be found.", "warning")
        return redirect(url_for("events.index"))

    existing_registration = None
    if session.get("student_id"):
        existing_registration = fetch_one(
            """
            SELECT registration_id, registration_code, registration_status, checked_in
            FROM registrations
            WHERE student_id = %s AND event_id = %s AND registration_status = 'Confirmed'
            """,
            (session["student_id"], event_id),
        )

    seats_left = max(0, event["capacity"] - (event["registered_count"] or 0))
    is_past = to_iso_date(event["event_date"]) < date.today().isoformat()

    return render_template(
        "event_detail.html",
        event=event,
        seats_left=seats_left,
        is_past=is_past,
        existing_registration=existing_registration,
    )


@events_bp.route("/events/<int:event_id>/register", methods=["POST"])
@student_login_required
def register_for_event(event_id):
    """
    Register the logged-in student for an event.
    Uses a transaction lock to prevent overbooking and blocks duplicate registrations.
    """
    student_id = session["student_id"]

    with db_cursor(commit=True) as cursor:
        cursor.execute(
            "SELECT student_id, is_active FROM students WHERE student_id = %s",
            (student_id,),
        )
        active_student = cursor.fetchone()
        if not active_student or not active_student["is_active"]:
            session.pop("student_id", None)
            session.pop("student_name", None)
            session.pop("student_roll", None)
            flash("Your student account is inactive. Please contact the campus admin.", "danger")
            return redirect(url_for("auth.login"))

        cursor.execute(
            """
            SELECT event_id, title, event_date, capacity, status
            FROM events
            WHERE event_id = %s
            FOR UPDATE
            """,
            (event_id,),
        )
        event = cursor.fetchone()

        if not event:
            flash("Event not found.", "danger")
            return redirect(url_for("events.index"))

        if event["status"] != "Active":
            flash("Registrations are closed because this event is no longer active.", "warning")
            return redirect(url_for("events.event_detail", event_id=event_id))

        if to_iso_date(event["event_date"]) < date.today().isoformat():
            flash("You cannot register for an event that has already passed.", "warning")
            return redirect(url_for("events.event_detail", event_id=event_id))

        # Check for existing registration record (confirmed or cancelled)
        cursor.execute(
            """
            SELECT registration_id, registration_code, registration_status
            FROM registrations
            WHERE student_id = %s AND event_id = %s
            """,
            (student_id, event_id),
        )
        existing = cursor.fetchone()

        if existing and existing["registration_status"] == "Confirmed":
            flash("You are already registered for this event.", "info")
            return redirect(
                url_for("events.registration_confirmation", reg_code=existing["registration_code"])
            )

        # Check live capacity
        cursor.execute(
            """
            SELECT COUNT(*) AS confirmed_count
            FROM registrations
            WHERE event_id = %s AND registration_status = 'Confirmed'
            """,
            (event_id,),
        )
        count_row = cursor.fetchone()
        confirmed_count = count_row["confirmed_count"] if count_row else 0

        if confirmed_count >= event["capacity"]:
            flash("Sorry, this event has reached full capacity.", "danger")
            return redirect(url_for("events.event_detail", event_id=event_id))

        # Generate guaranteed unique registration code
        reg_code = generate_registration_code(event_id)
        for _ in range(5):
            cursor.execute(
                "SELECT registration_id FROM registrations WHERE registration_code = %s",
                (reg_code,),
            )
            if not cursor.fetchone():
                break
            reg_code = generate_registration_code(event_id)

        if existing and existing["registration_status"] == "Cancelled":
            cursor.execute(
                """
                UPDATE registrations
                SET registration_code = %s,
                    registration_status = 'Confirmed',
                    checked_in = FALSE,
                    checked_in_at = NULL,
                    registered_at = CURRENT_TIMESTAMP
                WHERE registration_id = %s
                """,
                (reg_code, existing["registration_id"]),
            )
        else:
            cursor.execute(
                """
                INSERT INTO registrations (registration_code, student_id, event_id, registration_status)
                VALUES (%s, %s, %s, 'Confirmed')
                """,
                (reg_code, student_id, event_id),
            )

    flash(f"Registration confirmed! Your Registration ID is {reg_code}.", "success")
    return redirect(url_for("events.registration_confirmation", reg_code=reg_code))


@events_bp.route("/registration/<reg_code>")
def registration_confirmation(reg_code):
    """Display registration confirmation details and QR code ticket."""
    if not session.get("student_id") and not session.get("admin_id"):
        flash("Please log in to view your registration pass.", "warning")
        return redirect(url_for("auth.login"))

    reg = _get_registration_details(reg_code)
    if not _authorize_registration_access(reg):
        flash("Registration pass not found or access denied.", "danger")
        return redirect(url_for("auth.dashboard") if session.get("student_id") else url_for("admin.dashboard"))

    is_past = to_iso_date(reg["event_date"]) < date.today().isoformat()
    return render_template("ticket_confirmation.html", reg=reg, is_past=is_past)


@events_bp.route("/registration/<reg_code>/qr.png")
def registration_qr_image(reg_code):
    """Return QR code PNG image for a registration code."""
    reg = _get_registration_details(reg_code)
    if not _authorize_registration_access(reg):
        return Response("Unauthorized", status=403)

    png_bytes = generate_qr_png_bytes(reg["registration_code"])
    return Response(png_bytes, mimetype="image/png")


@events_bp.route("/registration/<reg_code>/download")
def download_registration_pdf(reg_code):
    """Generate and download a PDF registration confirmation pass."""
    if not session.get("student_id") and not session.get("admin_id"):
        flash("Please log in to download a registration pass.", "warning")
        return redirect(url_for("auth.login"))

    reg = _get_registration_details(reg_code)
    if not _authorize_registration_access(reg):
        flash("Registration pass not found or access denied.", "danger")
        return redirect(url_for("auth.dashboard") if session.get("student_id") else url_for("admin.dashboard"))

    if reg["registration_status"] != "Confirmed":
        flash("Cancelled registrations cannot be downloaded as an active pass.", "warning")
        return redirect(url_for("auth.dashboard"))

    pdf_bytes = generate_confirmation_pdf(reg)
    filename = f"SmartCampus_Pass_{reg['registration_code']}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@events_bp.route("/registration/<reg_code>/cancel", methods=["POST"])
@student_login_required
def cancel_registration(reg_code):
    """Allow a student to cancel an upcoming, non-checked-in registration."""
    reg = _get_registration_details(reg_code)
    if not reg or reg["student_id"] != session.get("student_id"):
        flash("Registration not found.", "danger")
        return redirect(url_for("auth.dashboard"))

    if reg["registration_status"] == "Cancelled":
        flash("This registration is already cancelled.", "info")
        return redirect(url_for("auth.dashboard"))

    if reg["checked_in"]:
        flash("Cannot cancel a registration that has already been checked in.", "warning")
        return redirect(url_for("events.registration_confirmation", reg_code=reg_code))

    if to_iso_date(reg["event_date"]) < date.today().isoformat():
        flash("Past event registrations cannot be cancelled.", "warning")
        return redirect(url_for("auth.dashboard"))

    execute_query(
        """
        UPDATE registrations
        SET registration_status = 'Cancelled'
        WHERE registration_id = %s AND student_id = %s
        """,
        (reg["registration_id"], session["student_id"]),
    )
    flash(f"Your registration ({reg_code}) for '{reg['event_title']}' has been cancelled.", "info")
    return redirect(url_for("auth.dashboard"))
