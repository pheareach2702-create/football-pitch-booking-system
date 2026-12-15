from flask import Flask, jsonify, render_template
from .config import Config
from .db import init_db
from .routes.auth import auth_bp
from .routes.pitches import pitches_bp
from .routes.bookings import bookings_bp
from .routes.admin import admin_bp

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if not app.config.get("TESTING"):
        init_db(app)
    else:
        init_db(app)

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(pitches_bp, url_prefix="/api/pitches")
    app.register_blueprint(bookings_bp, url_prefix="/api/bookings")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/login")
    def login_page():
        return render_template("login.html")

    @app.get("/health")
    def health():
        try:
            from .db import get_db
            get_db().command("ping")
            return jsonify({"status": "ok", "database": "connected"})
        except Exception:
            return jsonify({"status": "error", "database": "unavailable"}), 503

    return app
