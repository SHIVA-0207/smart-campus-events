# Smart Campus – College Event Management System
## 15-Day Software Development Internship Project Documentation

---

## 1. Project Overview

### 1.1 Introduction
**Smart Campus – College Event Management System** is a web-based platform designed to streamline how college departments and student clubs publish events and how students discover, register for, and check in to campus activities.

### 1.2 Problem Statement
In many colleges, event announcements are scattered across notice boards and chat groups, registrations are handled through manual Google Forms or paper sheets, duplicate entries occur frequently, seat limits are difficult to enforce in real time, and event-day attendance verification is slow.

### 1.3 Objectives
- Provide a centralized, mobile-friendly portal for discovering upcoming college events.
- Allow students to maintain a single academic profile and register in one click.
- Prevent duplicate registrations and enforce live event capacity limits in the database.
- Generate a unique Registration ID, QR code pass, and downloadable PDF confirmation.
- Equip event coordinators with an Admin Dashboard for event CRUD, student oversight, CSV exports, and QR code event check-in.

---

## 2. Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript | Semantic templates (Jinja2), clean responsive styling, form validation, and live QR check-in UI |
| **Backend** | Python 3, Flask 3 | Modular routing (`auth`, `events`, `admin`), session authentication, password hashing (`Werkzeug`) |
| **Database** | MySQL 8 (`PyMySQL`) | Relational storage with foreign keys, `UNIQUE` constraints, and transaction locking (`FOR UPDATE`) |
| **Utilities** | `qrcode`, `Pillow`, `fpdf2` | Dynamic QR code PNG generation and downloadable PDF confirmation passes |
| **Tooling** | VS Code, Git, `pytest` | Development environment and automated route/workflow testing |

---

## 3. System Architecture & Module Breakdown

The application follows a clean **Model-Template-Route (Modular Flask Blueprint)** architecture:

1. **Configuration & Database Layer (`config.py`, `db.py`)**
   - Loads environment configuration via `python-dotenv`.
   - Provides a `db_cursor(commit=...)` context manager that automatically commits on success, rolls back on error, and closes connections safely.

2. **Utility Module (`utils.py`)**
   - Role-based route decorators (`@student_login_required`, `@admin_login_required`).
   - Regex and boundary input validation for email, phone numbers, and roll numbers.
   - Cryptographically random `generate_registration_code()` (`SC-E<id>-<6 chars>`).
   - `generate_qr_png_bytes()` and `generate_confirmation_pdf()` for tickets.

3. **Student Auth & Profile Module (`routes/auth_routes.py`)**
   - `/register`: Creates student accounts with duplicate email/roll number checks and salted password hashes.
   - `/login` & `/logout`: Supports login via either Roll Number or College Email.
   - `/dashboard`: Shows registered events, check-in status, and upcoming available events.
   - `/profile`: Allows updating profile fields and securely changing passwords.

4. **Event & Registration Module (`routes/event_routes.py`)**
   - `/` & `/events`: Search by keyword (`LIKE` on title, description, venue), filter by category, and switch between Upcoming / All / Past events.
   - `/events/<id>/register`: Uses `SELECT ... FOR UPDATE` inside a MySQL transaction to block overbooking and duplicate registrations, and reactivates cancelled registrations cleanly.
   - `/registration/<reg_code>`, `/qr.png`, `/download`, `/cancel`: Confirmation pass view, QR image stream, PDF pass download, and registration cancellation.

5. **Admin & Check-In Module (`routes/admin_routes.py`)**
   - `/admin/login` & `/admin/dashboard`: Displays total students, events, confirmed registrations, checked-in attendees, and category breakdown.
   - `/admin/events/...`: Create, edit (validating capacity >= current registrations), delete events, view participants, and export participant CSV.
   - `/admin/students`: Search students and activate/deactivate accounts.
   - `/admin/checkin` & `/admin/api/checkin`: Real-time QR check-in desk supporting manual input, USB QR scanners, and browser camera `BarcodeDetector`.

---

## 4. Database Design (MySQL)

### 4.1 Entity-Relationship Summary
- **admins (1) ──< (M) events**: An admin creates many events (`events.created_by -> admins.admin_id`, `ON DELETE SET NULL`).
- **students (1) ──< (M) registrations**: A student can register for many events (`registrations.student_id -> students.student_id`, `ON DELETE CASCADE`).
- **events (1) ──< (M) registrations**: An event can have many registrations (`registrations.event_id -> events.event_id`, `ON DELETE CASCADE`).
- **Unique Composite Constraint**: `UNIQUE (student_id, event_id)` guarantees at the database level that a student cannot hold duplicate rows for the same event.

### 4.2 Core Tables
1. `admins`: `admin_id`, `username`, `full_name`, `email`, `password_hash`, `role`, `created_at`
2. `students`: `student_id`, `roll_number`, `full_name`, `email`, `department`, `year_of_study`, `phone`, `password_hash`, `is_active`, `created_at`, `updated_at`
3. `events`: `event_id`, `title`, `description`, `category`, `event_date`, `event_time`, `venue`, `capacity`, `created_by`, `status`, `created_at`, `updated_at`
4. `registrations`: `registration_id`, `registration_code`, `student_id`, `event_id`, `registration_status`, `checked_in`, `checked_in_at`, `registered_at`

---

## 5. Security & Data Integrity Measures
- **Password Hashing**: Passwords are never stored in plain text; `werkzeug.security.generate_password_hash` and `check_password_hash` are used.
- **SQL Injection Prevention**: All database queries use parameterized `%s` placeholders via PyMySQL.
- **Role Isolation**: Student and Admin sessions use separate keys and protected decorators; logging into one role clears the other.
- **Access Control**: Only the owning student or an authenticated admin can view or download a registration's QR code and PDF pass.
- **Concurrency Safety**: Event registration locks the event row (`FOR UPDATE`) before checking remaining seats.

---

## 6. 15-Day Internship Work Plan & Log

| Day | Milestone / Task Completed |
| :--- | :--- |
| **Day 1** | Requirement gathering, user roles definition, and project scope finalization |
| **Day 2** | Project folder structure setup in VS Code and Git/environment configuration |
| **Day 3** | MySQL ER modeling, writing `schema.sql` and `seed.sql` |
| **Day 4** | Flask initialization (`app.py`, `config.py`) and PyMySQL helper (`db.py`) |
| **Day 5** | Base layout (`base.html`) and clean responsive CSS design system (`style.css`) |
| **Day 6** | Student registration, login, and password hashing (`auth_routes.py`) |
| **Day 7** | Student dashboard and profile update module (`student_dashboard.html`, `student_profile.html`) |
| **Day 8** | Public event directory, keyword search, and category filtering |
| **Day 9** | Event registration workflow, capacity lock, and duplicate prevention |
| **Day 10** | Unique Registration ID, QR code PNG endpoint, and PDF confirmation pass (`fpdf2`) |
| **Day 11** | Admin authentication and Admin Dashboard metrics |
| **Day 12** | Admin Event Management (Create, Edit, Delete) and participant list |
| **Day 13** | Admin Student Management and CSV export feature |
| **Day 14** | QR Code Event Check-In Desk (`/admin/checkin` & `/admin/api/checkin`) |
| **Day 15** | End-to-end testing (`pytest`), bug fixes, documentation, and presentation prep |
