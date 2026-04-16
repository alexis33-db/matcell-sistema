import os

from flask import Flask, redirect, url_for
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

from config import config_by_name

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Inicia sesion para continuar."


def create_app() -> Flask:
    app = Flask(__name__)
    env_name = os.getenv("FLASK_ENV", "development")
    app.config.from_object(config_by_name.get(env_name, config_by_name["development"]))

    db.init_app(app)
    login_manager.init_app(app)

    from app.controllers.auth_controller import auth_bp
    from app.controllers.clients_controller import clients_bp
    from app.controllers.cash_controller import cash_bp
    from app.controllers.dashboard_controller import dashboard_bp
    from app.controllers.invoices_controller import invoices_bp
    from app.controllers.payments_controller import payments_bp
    from app.controllers.products_controller import products_bp
    from app.controllers.reports_controller import reports_bp
    from app.controllers.services_controller import services_bp
    from app.controllers.tracking_controller import tracking_bp
    from app.controllers.users_controller import users_bp
    from app.models import seed_default_data
    from app.schema import ensure_schema_updates

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(clients_bp)
    app.register_blueprint(cash_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(services_bp)
    app.register_blueprint(invoices_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(tracking_bp)
    app.register_blueprint(users_bp)

    @app.route("/")
    def index():
        return redirect(url_for("dashboard.home"))

    with app.app_context():
        db.create_all()
        ensure_schema_updates()
        seed_default_data()

    @app.after_request
    def add_security_headers(response):
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.errorhandler(403)
    def forbidden(_error):
        return (
            "<h2>Acceso denegado</h2><p>No tienes permisos para esta accion.</p>",
            403,
        )

    @app.errorhandler(401)
    def unauthorized(_error):
        return (
            "<h2>No autenticado</h2><p>Inicia sesion para continuar.</p>",
            401,
        )

    return app
