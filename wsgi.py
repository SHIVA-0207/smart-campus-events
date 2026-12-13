"""
WSGI entry point for production deployment (PythonAnywhere, Gunicorn, etc.).
"""

from app import app as application  # noqa: F401
