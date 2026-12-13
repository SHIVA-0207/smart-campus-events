# Smart Campus – College Event Management System

A practical, full-stack web application built with **HTML, CSS, JavaScript, Python Flask, and MySQL** as a 15-day software development internship project.

Students can browse and filter campus events, create accounts, register with duplicate and capacity protection, view QR-coded passes, and download PDF confirmation tickets. Administrators can manage events and students, export participant lists as CSV, and verify event-day attendance using the QR Code Check-In Desk.

---

## Project Folder Structure

```text
smart_campus_event_system/
├── app.py                        # Flask application entry point and blueprint registration
├── config.py                     # App and MySQL configuration loaded from .env
├── db.py                         # PyMySQL connection and transaction helper functions
├── utils.py                      # Validation, unique Registration ID, QR PNG & PDF generation
├── requirements.txt              # Python package dependencies
├── .env.example                  # Sample environment variables template
├── database/
│   ├── schema.sql                # MySQL database and table definitions
│   ├── seed.sql                  # Sample admin, students, events, and registrations
│   └── init_db.py                # Python helper script to apply schema.sql and seed.sql
├── routes/
│   ├── __init__.py
│   ├── auth_routes.py            # Student register, login, logout, dashboard, profile
│   ├── event_routes.py           # Event directory, search/filter, registration, QR & PDF pass
│   └── admin_routes.py           # Admin login, dashboard, event CRUD, students, QR check-in
├── static/
│   ├── css/
│   │   └── style.css             # Clean, responsive, consistent campus stylesheet
│   └── js/
│       ├── main.js               # Mobile menu, alerts, confirm prompts, client validation
│       └── qr_checkin.js         # Admin QR check-in scanner & live check-in API client
├── templates/
│   ├── base.html                 # Shared navigation bar, flash messages, and footer
│   ├── index.html                # Home / Event Directory with search and category filters
│   ├── event_detail.html         # Event details, capacity bar, and registration button
│   ├── login.html                # Student login page
│   ├── register.html             # Student registration page
│   ├── student_dashboard.html    # Student dashboard (registered & upcoming events)
│   ├── student_profile.html      # Student profile view & edit form
│   ├── ticket_confirmation.html  # Registration pass with QR code and PDF download
│   ├── error.html                # Friendly 404 / 500 error page
│   └── admin/
│       ├── login.html            # Admin login page
│       ├── dashboard.html        # Admin metrics and recent registrations
│       ├── manage_events.html    # Admin event list with edit/delete/participants
│       ├── event_form.html       # Create / Edit event form
│       ├── event_registrations.html # Event participants table & CSV export
│       ├── manage_students.html  # Student directory and account activation toggle
│       └── checkin.html          # QR Code Event Check-In Desk
├── tests/
│   └── test_app.py               # Automated pytest suite covering all core workflows
└── docs/
    ├── PROJECT_DOCUMENTATION.md  # Complete internship report & technical documentation
    └── PRESENTATION_OUTLINE.md   # Slide-by-slide final project presentation outline
```

---

## Prerequisites

- **Python 3.10+** (tested with Python 3.11)
- **MySQL Server 8.0+** (or MariaDB / XAMPP MySQL)
- **VS Code** (recommended IDE)

---

## Installation Instructions

1. **Open the project folder in VS Code** (`smart_campus_event_system`).

2. **Create and activate a Python virtual environment:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**
   Copy `.env.example` to `.env` and update your MySQL username and password:
   - **Windows (PowerShell):**
     ```powershell
     Copy-Item .env.example .env
     ```
   - **macOS / Linux:**
     ```bash
     cp .env.example .env
     ```
   Edit `.env`:
   ```ini
   SECRET_KEY=your-random-secret-key
   FLASK_DEBUG=True
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_mysql_password
   DB_NAME=smart_campus_db
   ```

---

## MySQL Database Setup

### Option A: Using the Python helper script (Recommended)
Ensure MySQL Server is running, then execute:
```bash
python database/init_db.py --seed
```
This creates `smart_campus_db`, creates all 4 tables (`admins`, `students`, `events`, `registrations`), and loads sample demo data.

### Option B: Using the MySQL CLI / MySQL Workbench
```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/seed.sql
```

---

## Running the Project Locally

1. Ensure your virtual environment is active and MySQL Server is running.
2. Start the Flask development server:
   ```bash
   python app.py
   ```
3. Open your browser and visit:
   - **Public / Student Portal:** http://127.0.0.1:5000/
   - **Admin Portal:** http://127.0.0.1:5000/admin/login

### Demo Credentials (when seeded with `seed.sql`)

| Role | Login Identifier | Password |
| :--- | :--- | :--- |
| **Student** | `23CS101` (or `ananya.23cs101@smartcampus.edu`) | `Student@123` |
| **Admin** | `admin` (or `admin@smartcampus.edu`) | `Admin@123` |

---

## Testing Instructions

### 1. Run the Automated Test Suite
The repository includes an automated `pytest` suite covering student accounts, event filtering, duplicate/capacity enforcement, QR/PDF pass generation, admin event CRUD, CSV export, and QR check-in:
```bash
pytest -v tests/test_app.py
```
*(Note: `tests/test_app.py` uses an in-memory SQLite compatibility wrapper for `db.get_db_connection` so all Flask routes and SQL logic can be verified even when a local MySQL daemon is unavailable.)*

### 2. Manual End-to-End Verification Checklist (with Live MySQL)
1. **Student Account Flow:** Register a new student at `/register`, log in at `/login`, update phone/department at `/profile`, and verify changes persist on `/dashboard`.
2. **Search & Category Filter:** Filter events by category (`Technical`, `Workshop`, etc.) and search keywords on `/`.
3. **Event Registration & Capacity:** Register for an event, note the generated Registration ID (`SC-E00X-XXXXXX`), confirm duplicate registration redirects back to your pass, and test capacity blocking when `capacity` is reached.
4. **QR Pass & PDF Download:** Open `/registration/<reg_code>`, verify the QR image renders, and click **Download PDF Pass** to confirm a valid `.pdf` file downloads.
5. **Admin Management:** Log in at `/admin/login`, check dashboard totals, create/edit/delete an event, export participant CSV, and deactivate/reactivate a student.
6. **QR Check-In Desk:** Open `/admin/checkin`, enter a valid Registration ID (or scan via camera in Chrome/Edge), verify check-in succeeds, and re-submit the same ID to confirm duplicate check-in warning appears.
