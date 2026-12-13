"""
Smart Campus - College Event Management System
Main Flask Application Entry Point.
"""

from flask import Flask, Response, render_template

from config import Config
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.event_routes import events_bp
from utils import format_date_value, format_day_num, format_month_short, format_time_value


def create_app():
    """Create, configure, and return the Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Register modular route blueprints
    app.register_blueprint(events_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    # Register Jinja2 template filters for clean date/time rendering
    app.jinja_env.filters["format_date"] = format_date_value
    app.jinja_env.filters["format_time"] = format_time_value
    app.jinja_env.filters["format_month"] = format_month_short
    app.jinja_env.filters["format_day"] = format_day_num

    # Serve inline SVG favicon to prevent browser 404 console errors
    @app.route("/favicon.ico")
    def favicon():
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
            '<rect width="32" height="32" rx="8" fill="#103f4e"/>'
            '<rect x="4" y="4" width="24" height="24" rx="5" fill="#ea785b" opacity="0.2"/>'
            '<text x="16" y="21" font-family="Arial,sans-serif" font-size="13" '
            'font-weight="bold" fill="#ffffff" text-anchor="middle">SC</text>'
            "</svg>"
        )
        return Response(svg, mimetype="image/svg+xml")

    # Simple error handlers for better user experience
    @app.errorhandler(404)
    def page_not_found(error):
        return render_template("error.html", code=404, message="The page you are looking for does not exist."), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return render_template("error.html", code=405, message="That request method is not allowed for this page."), 405

    @app.errorhandler(500)
    def internal_error(error):
        return (
            render_template(
                "error.html",
                code=500,
                message="An internal server error occurred. Please check database connectivity and try again.",
            ),
            500,
        )

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=Config.DEBUG)
