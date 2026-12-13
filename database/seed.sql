-- ============================================================================
-- Smart Campus - College Event Management System
-- Sample Seed Data for Testing & Demonstration
--
-- Demo Credentials:
--   Admin   -> username: admin       | password: Admin@123
--   Student -> roll_no:  23CS101     | password: Student@123
-- ============================================================================

USE smart_campus_db;

-- 1. Sample Admin Accounts
INSERT IGNORE INTO admins (username, full_name, email, password_hash, role) VALUES
(
    'admin',
    'Dr. Kavitha Ramesh',
    'admin@smartcampus.edu',
    'pbkdf2:sha256:1000000$GgKnp0A7X2NbAu58$1ba4c60a1ce12371918be9ac1d20cb64b85d3224e8dd25dc0dcbfd1795bb23e9',
    'Chief Event Coordinator'
),
(
    'coordinator',
    'Prof. Arjun Menon',
    'arjun.menon@smartcampus.edu',
    'pbkdf2:sha256:1000000$GgKnp0A7X2NbAu58$1ba4c60a1ce12371918be9ac1d20cb64b85d3224e8dd25dc0dcbfd1795bb23e9',
    'Cultural & Tech Coordinator'
);

-- 2. Sample Student Accounts (password for all demo students: Student@123)
INSERT IGNORE INTO students (roll_number, full_name, email, department, year_of_study, phone, password_hash) VALUES
(
    '23CS101',
    'Ananya Sharma',
    'ananya.23cs101@smartcampus.edu',
    'Computer Science & Engineering',
    3,
    '9876543210',
    'pbkdf2:sha256:1000000$4EzrGFFrI5UKtEl8$3b2ed89321037fde2006b16c60f2fd927d5bcdcf3b6da7896b06f91222bd3074'
),
(
    '23IT114',
    'Rahul Verma',
    'rahul.23it114@smartcampus.edu',
    'Information Technology',
    3,
    '9876543211',
    'pbkdf2:sha256:1000000$4EzrGFFrI5UKtEl8$3b2ed89321037fde2006b16c60f2fd927d5bcdcf3b6da7896b06f91222bd3074'
),
(
    '24EC042',
    'Priya Nair',
    'priya.24ec042@smartcampus.edu',
    'Electronics & Communication',
    2,
    '9876543212',
    'pbkdf2:sha256:1000000$4EzrGFFrI5UKtEl8$3b2ed89321037fde2006b16c60f2fd927d5bcdcf3b6da7896b06f91222bd3074'
),
(
    '22ME018',
    'Vikram Patel',
    'vikram.22me018@smartcampus.edu',
    'Mechanical Engineering',
    4,
    '9876543213',
    'pbkdf2:sha256:1000000$4EzrGFFrI5UKtEl8$3b2ed89321037fde2006b16c60f2fd927d5bcdcf3b6da7896b06f91222bd3074'
);

-- 3. Sample Campus Events (looks up admin_id dynamically and avoids duplicates)
INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
SELECT
    'Campus Hackathon 2026: Build for Sustainability',
    'A 24-hour inter-department coding and prototyping sprint focused on green campus solutions, smart energy, and waste reduction. Teams of 2-4 students welcome; laptops required.',
    'Technical',
    DATE_ADD(CURDATE(), INTERVAL 4 DAY),
    '09:30:00',
    'Main Auditorium, Block A',
    120,
    (SELECT admin_id FROM admins WHERE username = 'admin' LIMIT 1),
    'Active'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM events WHERE title = 'Campus Hackathon 2026: Build for Sustainability');

INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
SELECT
    'Hands-On Flask & MySQL Web Development Workshop',
    'Practical boot camp covering REST routing, database schema design, session security, and deploying Python web applications. Ideal for 2nd and 3rd year students.',
    'Workshop',
    DATE_ADD(CURDATE(), INTERVAL 7 DAY),
    '14:00:00',
    'CS Seminar Lab 2, Block C',
    45,
    (SELECT admin_id FROM admins WHERE username = 'admin' LIMIT 1),
    'Active'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM events WHERE title = 'Hands-On Flask & MySQL Web Development Workshop');

INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
SELECT
    'Annual Cultural Fest: Kalotsav Auditions',
    'Open campus auditions for solo singing, classical and contemporary dance, street play, and instrumental performances ahead of the annual college cultural evening.',
    'Cultural',
    DATE_ADD(CURDATE(), INTERVAL 10 DAY),
    '16:00:00',
    'Open Air Theatre',
    200,
    (SELECT admin_id FROM admins WHERE username = 'coordinator' LIMIT 1),
    'Active'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM events WHERE title = 'Annual Cultural Fest: Kalotsav Auditions');

INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
SELECT
    'Inter-Department Badminton Championship',
    'Knockout singles and doubles tournament across all engineering and management departments. Non-marking court shoes mandatory.',
    'Sports',
    DATE_ADD(CURDATE(), INTERVAL 12 DAY),
    '08:00:00',
    'Indoor Sports Complex',
    64,
    (SELECT admin_id FROM admins WHERE username = 'coordinator' LIMIT 1),
    'Active'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM events WHERE title = 'Inter-Department Badminton Championship');

INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
SELECT
    'Industry Talk: Careers in Cloud & Data Engineering',
    'Guest seminar by senior alumni engineers discussing real-world system architecture, internship preparation, and technical interview tips.',
    'Seminar',
    DATE_ADD(CURDATE(), INTERVAL 15 DAY),
    '11:00:00',
    'Dr. APJ Kalam Seminar Hall',
    150,
    (SELECT admin_id FROM admins WHERE username = 'admin' LIMIT 1),
    'Active'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM events WHERE title = 'Industry Talk: Careers in Cloud & Data Engineering');

INSERT INTO events (title, description, category, event_date, event_time, venue, capacity, created_by, status)
SELECT
    'Robotics & IoT Club Orientation Meet',
    'Introductory session for freshers and enthusiasts to explore autonomous bots, Arduino/ESP32 kits, and upcoming national robotics competitions.',
    'Club Activity',
    DATE_ADD(CURDATE(), INTERVAL 18 DAY),
    '15:30:00',
    'Innovation Garage, Ground Floor',
    50,
    (SELECT admin_id FROM admins WHERE username = 'coordinator' LIMIT 1),
    'Active'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM events WHERE title = 'Robotics & IoT Club Orientation Meet');

-- 4. Sample Registrations (looks up student_id and event_id dynamically)
INSERT IGNORE INTO registrations (registration_code, student_id, event_id, registration_status, checked_in)
SELECT 'SC-E001-A1B2C3', s.student_id, e.event_id, 'Confirmed', FALSE
FROM students s
JOIN events e ON e.title = 'Campus Hackathon 2026: Build for Sustainability'
WHERE s.roll_number = '23CS101';

INSERT IGNORE INTO registrations (registration_code, student_id, event_id, registration_status, checked_in)
SELECT 'SC-E002-D4E5F6', s.student_id, e.event_id, 'Confirmed', FALSE
FROM students s
JOIN events e ON e.title = 'Hands-On Flask & MySQL Web Development Workshop'
WHERE s.roll_number = '23CS101';

INSERT IGNORE INTO registrations (registration_code, student_id, event_id, registration_status, checked_in)
SELECT 'SC-E001-G7H8J9', s.student_id, e.event_id, 'Confirmed', FALSE
FROM students s
JOIN events e ON e.title = 'Campus Hackathon 2026: Build for Sustainability'
WHERE s.roll_number = '23IT114';

INSERT IGNORE INTO registrations (registration_code, student_id, event_id, registration_status, checked_in)
SELECT 'SC-E003-K1L2M3', s.student_id, e.event_id, 'Confirmed', FALSE
FROM students s
JOIN events e ON e.title = 'Annual Cultural Fest: Kalotsav Auditions'
WHERE s.roll_number = '24EC042';
