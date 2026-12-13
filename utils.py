"""
Utility helpers for validation, registration ID generation, QR code creation,
and downloadable PDF registration confirmation passes.
"""

from datetime import date, datetime, time, timedelta
from functools import wraps
from io import BytesIO
import re
import secrets
import string

from flask import flash, redirect, session, url_for
from fpdf import FPDF
from fpdf.enums import XPos, YPos
import qrcode


# ---------------------------------------------------------------------------
# Authentication Route Decorators
# ---------------------------------------------------------------------------

def student_login_required(view_func):
    """Redirect unauthenticated visitors to the student login page."""
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get("student_id"):
            flash("Please log in with your student account to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view_func(*args, **kwargs)
    return wrapped_view


def admin_login_required(view_func):
    """Redirect unauthenticated visitors to the admin login page."""
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please log in as an administrator to access that page.", "warning")
            return redirect(url_for("admin.admin_login"))
        return view_func(*args, **kwargs)
    return wrapped_view


# ---------------------------------------------------------------------------
# Input Validation Helpers
# ---------------------------------------------------------------------------

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9]{10,15}$")
ROLL_REGEX = re.compile(r"^[A-Za-z0-9_-]{3,30}$")


def validate_email(email):
    """Return True if email matches standard email format."""
    return bool(email and EMAIL_REGEX.match(email.strip()))


def validate_phone(phone):
    """Return True if phone contains 10 to 15 digits (ignoring spaces/hyphens)."""
    if not phone:
        return False
    digits = re.sub(r"[\s\-+]", "", phone.strip())
    return bool(PHONE_REGEX.match(digits))


def normalize_phone(phone):
    """Strip spaces/hyphens from phone input for clean storage."""
    return re.sub(r"[\s\-+]", "", phone.strip())


def validate_roll_number(roll_number):
    """Return True if roll number is 3-30 alphanumeric/_/- characters."""
    return bool(roll_number and ROLL_REGEX.match(roll_number.strip()))


# ---------------------------------------------------------------------------
# Formatting Helpers for Templates & Exports
# ---------------------------------------------------------------------------

def format_time_value(value):
    """
    Convert a MySQL TIME value (datetime.timedelta, datetime.time, or str)
    into a clean 12-hour formatted string like '10:30 AM'.
    """
    if value is None:
        return ""
    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        hours = (total_seconds // 3600) % 24
        minutes = (total_seconds % 3600) // 60
        t_obj = time(hours, minutes)
        return t_obj.strftime("%I:%M %p").lstrip("0")
    if isinstance(value, time):
        return value.strftime("%I:%M %p").lstrip("0")
    if isinstance(value, str):
        for fmt in ("%H:%M:%S", "%H:%M"):
            try:
                return datetime.strptime(value, fmt).strftime("%I:%M %p").lstrip("0")
            except ValueError:
                continue
        return value
    return str(value)


def format_date_value(value):
    """Convert date or ISO date string to readable format like '20 Dec 2026'."""
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%d %b %Y")
    if isinstance(value, str):
        try:
            return datetime.strptime(value[:10], "%Y-%m-%d").strftime("%d %b %Y")
        except ValueError:
            return value
    return str(value)


def format_month_short(value):
    """Return uppercase 3-letter month abbreviation like 'DEC'."""
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%b").upper()
    if isinstance(value, str):
        try:
            return datetime.strptime(value[:10], "%Y-%m-%d").strftime("%b").upper()
        except ValueError:
            return ""
    return ""


def format_day_num(value):
    """Return 2-digit day of month like '15'."""
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%d")
    if isinstance(value, str):
        try:
            return datetime.strptime(value[:10], "%Y-%m-%d").strftime("%d")
        except ValueError:
            return ""
    return ""


def to_iso_date(value):
    """Normalize a date or date string to YYYY-MM-DD."""
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    return str(value)[:10]


def to_hhmm_time(value):
    """Normalize a MySQL TIME / timedelta / string to HH:MM for HTML time inputs."""
    if value is None:
        return ""
    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        hours = (total_seconds // 3600) % 24
        minutes = (total_seconds % 3600) // 60
        return f"{hours:02d}:{minutes:02d}"
    if isinstance(value, time):
        return value.strftime("%H:%M")
    return str(value)[:5]


# ---------------------------------------------------------------------------
# Registration Code, QR Code & PDF Pass Generation
# ---------------------------------------------------------------------------

def generate_registration_code(event_id):
    """
    Generate a readable, unique registration ID.
    Format: SC-E<event_id>-<6 random uppercase alphanumeric chars>
    Example: SC-E004-K9M2P7
    """
    alphabet = string.ascii_uppercase + string.digits
    token = "".join(secrets.choice(alphabet) for _ in range(6))
    return f"SC-E{int(event_id):03d}-{token}"


def generate_qr_png_bytes(payload):
    """Generate a crisp PNG QR code in memory and return raw bytes."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#103F4E", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.getvalue()


def _safe_pdf_text(text):
    """Encode text safely for built-in PDF Helvetica font (Latin-1)."""
    if text is None:
        return ""
    return str(text).encode("latin-1", "replace").decode("latin-1")


def generate_confirmation_pdf(registration):
    """
    Generate a clean, printable PDF Registration Confirmation Pass with
    student details, event schedule, registration ID, and embedded QR code.
    """
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header banner (Forest #103F4E with Terra Cotta #EA785B bottom stripe)
    pdf.set_fill_color(16, 63, 78)
    pdf.rect(15, 15, 180, 26, style="F")
    pdf.set_fill_color(234, 120, 91)
    pdf.rect(15, 41, 180, 2, style="F")
    pdf.set_xy(20, 20)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 8, _safe_pdf_text("SMART CAMPUS - EVENT REGISTRATION PASS"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(20)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, _safe_pdf_text("Official College Event Entry & QR Check-In Confirmation"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Registration ID highlight box (Albescent White #F7EBE0)
    pdf.set_y(49)
    pdf.set_fill_color(247, 235, 224)
    pdf.set_draw_color(200, 179, 166)
    pdf.rect(15, 49, 180, 18, style="FD")
    pdf.set_xy(20, 52)
    pdf.set_text_color(81, 85, 95)
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(0, 5, _safe_pdf_text("UNIQUE REGISTRATION ID"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(20)
    pdf.set_text_color(16, 63, 78)
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, _safe_pdf_text(registration["registration_code"]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # Event & Student details section (left column) + QR Code (right column)
    y_start = 74
    pdf.set_text_color(31, 41, 55)

    def add_field(label, value, y_pos):
        pdf.set_xy(15, y_pos)
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(115, 5, _safe_pdf_text(label.upper()), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_x(15)
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.multi_cell(115, 6, _safe_pdf_text(value))
        return pdf.get_y() + 3

    y = y_start
    y = add_field("Event Name", registration["event_title"], y)
    y = add_field("Category", registration["category"], y)
    y = add_field(
        "Date & Time",
        f"{format_date_value(registration['event_date'])} at {format_time_value(registration['event_time'])}",
        y,
    )
    y = add_field("Venue", registration["venue"], y)
    y = add_field("Student Name", registration["full_name"], y)
    y = add_field("Roll Number", registration["roll_number"], y)
    y = add_field(
        "Department & Year",
        f"{registration['department']} (Year {registration['year_of_study']})",
        y,
    )
    y = add_field("Email", registration["email"], y)
    status_text = "Checked In" if registration.get("checked_in") else registration["registration_status"]
    y = add_field("Registration Status", status_text, y)

    # Embed QR Code on the right side
    qr_bytes = generate_qr_png_bytes(registration["registration_code"])
    qr_stream = BytesIO(qr_bytes)
    pdf.set_draw_color(200, 210, 220)
    pdf.rect(138, y_start, 57, 68, style="D")
    pdf.image(qr_stream, x=142, y=y_start + 4, w=49)
    pdf.set_xy(138, y_start + 55)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(57, 5, _safe_pdf_text("SCAN AT EVENT VENUE"), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(138)
    pdf.set_font("Helvetica", "", 8)
    pdf.cell(57, 4, _safe_pdf_text(registration["registration_code"]), align="C")

    # Footer note
    footer_y = max(y + 10, 200)
    pdf.set_draw_color(220, 225, 231)
    pdf.line(15, footer_y, 195, footer_y)
    pdf.set_xy(15, footer_y + 4)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(100, 116, 139)
    pdf.multi_cell(
        180,
        5,
        _safe_pdf_text(
            "Instructions: Please present this confirmation pass (printed or on your phone) at the event "
            "registration desk for QR code check-in. Duplicate registrations are not permitted."
        ),
    )

    output = pdf.output()
    return bytes(output)
