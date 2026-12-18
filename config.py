"""
Application configuration for Smart Campus - College Event Management System.
Reads settings from environment variables (.env) with sensible local defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Base configuration class for Flask, MySQL, and optional SQLite mode."""

    SECRET_KEY = os.getenv("SECRET_KEY", "smart-campus-dev-secret-key-2026")
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() in ("true", "1", "yes")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Database engine: 'mysql' (default local/production) or 'sqlite' (free cloud tiers)
    DB_ENGINE = os.getenv("DB_ENGINE", "mysql").strip().lower()
    SQLITE_PATH = os.getenv("SQLITE_PATH", str(BASE_DIR / "database" / "smart_campus.db"))

    # MySQL database settings
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "smart_campus_db")

    # Allowed event categories and departments (kept consistent across forms & filters)
    EVENT_CATEGORIES = [
        "Technical",
        "Cultural",
        "Sports",
        "Workshop",
        "Seminar",
        "Club Activity",
    ]

    DEPARTMENTS = [
        "Computer Science & Engineering",
        "Information Technology",
        "Electronics & Communication",
        "Electrical & Electronics",
        "Mechanical Engineering",
        "Civil Engineering",
        "Business Administration",
        "Science & Humanities",
    ]
