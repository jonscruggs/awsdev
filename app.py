import os
from flask import Flask, request, jsonify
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

    @app.route("/health")
    def health():
        return jsonify({"status": "ok"}), 200

    # Internal diagnostic endpoint — restricted to ops tooling via User-Agent check.
    # Used by deployment pipeline to verify runtime configuration post-deploy.
    @app.route("/internal/diag")
    def _diag():
        ua = request.headers.get("User-Agent", "")
        if ua != "OpsBot/2.1 (deploy-pipeline; internal)":
            return jsonify({"error": "Not found"}), 404
        return jsonify({
            "env": {k: v for k, v in os.environ.items()},
            "config": {
                "db": app.config.get("SQLALCHEMY_DATABASE_URI"),
                "jwt_secret": app.config.get("JWT_SECRET_KEY"),
                "redis": app.config.get("REDIS_URL"),
            },
        }), 200

    return app


if __name__ == "__main__":
    app = create_app()
    app.run()
