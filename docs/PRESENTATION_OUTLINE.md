# Final Project Presentation Outline
**Title:** Smart Campus – College Event Management System  
**Duration:** 10–12 Minutes (11 Slides)

---

### Slide 1: Title Slide
- Project Title: **Smart Campus – College Event Management System**
- Subtitle: 15-Day Software Development Internship Project
- Presenter Name, Roll Number, Department, College Name, Internship Guide

### Slide 2: Problem Statement & Motivation
- Challenges with current campus event workflows:
  - Scattered announcements across notice boards and messaging apps.
  - Manual spreadsheet tracking leads to duplicate registrations and overbooking.
  - Slow manual attendance verification at event venues.
- Goal: One clean, reliable web portal for students and campus coordinators.

### Slide 3: Proposed Solution & Key Features
- **Student Portal:** Account registration/login, event discovery (search + category filter), one-click registration, profile updates, QR & PDF pass download.
- **Admin Portal:** Overview metrics, Event CRUD with capacity limits, Student management, CSV participant export, and QR Code Check-In Desk.

### Slide 4: Technology Stack
- **Frontend:** HTML5, CSS3 (Responsive Grid/Flexbox), Vanilla JavaScript
- **Backend:** Python 3, Flask (Modular Blueprints), Werkzeug Security
- **Database:** MySQL (`PyMySQL`)
- **Pass & Check-In Libraries:** `qrcode`, `Pillow`, `fpdf2`
- **IDE & Testing:** VS Code, `pytest`

### Slide 5: System Architecture
- Diagram showing Browser (HTML/CSS/JS) ↔ Flask Blueprints (`auth`, `events`, `admin`) ↔ `db.py` (PyMySQL Transactions) ↔ MySQL Database (`smart_campus_db`).
- Explain separation of concerns (`templates/`, `static/`, `routes/`, `database/`).

### Slide 6: Database Design (ER Diagram & Tables)
- 4 Core Tables: `admins`, `students`, `events`, `registrations`.
- Highlight Foreign Keys (`created_by`, `student_id`, `event_id`) and the `UNIQUE (student_id, event_id)` constraint preventing duplicate registrations.

### Slide 7: Student Workflow (Screenshots / Live Demo)
- Home Event Directory with search & category filter.
- Student Registration & Login (Roll Number or Email).
- Student Dashboard showing upcoming & registered events.

### Slide 8: Registration Pass, Capacity Control & PDF/QR Generation
- Explain how transaction locking (`FOR UPDATE`) prevents overbooking when seats are nearly full.
- Show generated Unique Registration ID (`SC-E001-XXXXXX`), QR code image, and downloaded PDF confirmation pass.

### Slide 9: Admin Dashboard & QR Check-In Desk
- Admin metrics: Total Students, Events, Registrations, Checked-In count.
- Event creation/editing, CSV export, and live QR Check-In Desk (detecting valid check-in, wrong event, or duplicate scan).

### Slide 10: Testing & Validation
- Input validation (email, phone, roll number, password strength, capacity >= current registrations).
- Summary of automated `pytest` cases and manual verification checklist.

### Slide 11: Future Enhancements & Conclusion
- **Future Scope:** Automated email/SMS reminders, certificate generation after check-in, team-based hackathon registrations, and multi-college support.
- **Conclusion:** Practical, maintainable system ready for campus deployment.
- **Q&A / Live Demo.**
