-- ============================================================================
-- Smart Campus - College Event Management System
-- MySQL Database Schema
-- ============================================================================

CREATE DATABASE IF NOT EXISTS smart_campus_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE smart_campus_db;

-- ----------------------------------------------------------------------------
-- 1. Admins Table
-- Stores event coordinators / college administrators
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS admins (
    admin_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'Event Coordinator',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. Students Table
-- Stores student account credentials and academic profile details
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS students (
    student_id INT AUTO_INCREMENT PRIMARY KEY,
    roll_number VARCHAR(30) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    department VARCHAR(80) NOT NULL,
    year_of_study TINYINT NOT NULL,
    phone VARCHAR(15) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_year_of_study CHECK (year_of_study BETWEEN 1 AND 4)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. Events Table
-- Stores college events created by admins with capacity & category tracking
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    description TEXT NOT NULL,
    category ENUM('Technical', 'Cultural', 'Sports', 'Workshop', 'Seminar', 'Club Activity') NOT NULL,
    event_date DATE NOT NULL,
    event_time TIME NOT NULL,
    venue VARCHAR(150) NOT NULL,
    capacity INT NOT NULL,
    created_by INT NULL,
    status ENUM('Active', 'Cancelled', 'Completed') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_events_date (event_date),
    INDEX idx_events_category (category),
    CONSTRAINT chk_event_capacity CHECK (capacity > 0),
    CONSTRAINT fk_events_admin FOREIGN KEY (created_by)
        REFERENCES admins(admin_id)
        ON DELETE SET NULL
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. Registrations Table
-- Links students to events with unique registration codes & QR check-in state
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS registrations (
    registration_id INT AUTO_INCREMENT PRIMARY KEY,
    registration_code VARCHAR(32) NOT NULL UNIQUE,
    student_id INT NOT NULL,
    event_id INT NOT NULL,
    registration_status ENUM('Confirmed', 'Cancelled') NOT NULL DEFAULT 'Confirmed',
    checked_in BOOLEAN NOT NULL DEFAULT FALSE,
    checked_in_at DATETIME NULL,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_registrations_event (event_id, registration_status),
    INDEX idx_registrations_student (student_id, registration_status),
    CONSTRAINT uq_student_event UNIQUE (student_id, event_id),
    CONSTRAINT fk_registrations_student FOREIGN KEY (student_id)
        REFERENCES students(student_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_registrations_event FOREIGN KEY (event_id)
        REFERENCES events(event_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB;
