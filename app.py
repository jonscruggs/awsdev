from flask import Flask
from flask_jwt_extended import JWTManager
from config import Config
from api.users import users_bp
from api.reports import reports_bp
from auth.routes import auth_bp
from utils.logger import configure_logging

def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if config:
        app.config.update(config)

    JWTManager(app)
    configure_logging(app)

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(reports_bp, url_prefix="/api/reports")

    return app

if __name__ == "__main__":
    app = create_app()
    app.run()
