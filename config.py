import os
from datetime import timedelta


class Config:
    # Flask core
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production")
    DEBUG = os.environ.get("FLASK_ENV") == "development"
    TESTING = False

    # JWT
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "change-me-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://hr_user:hr_pass@localhost:5432/hr_db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Redis session cache
    REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

    # Logging
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    SIEM_ENDPOINT = os.environ.get("SIEM_ENDPOINT", "https://siem.corp-internal.com/ingest")


class DevelopmentConfig(Config):
    DEBUG = True
    LOG_LEVEL = "DEBUG"


class ProductionConfig(Config):
    DEBUG = False
