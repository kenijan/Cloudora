import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "development-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'cloudora.db'}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
    TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "").lstrip("@")
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    AUTH_TOKEN_MAX_AGE_SECONDS = int(os.getenv("AUTH_TOKEN_MAX_AGE_SECONDS", "604800"))
    TELEGRAM_LOGIN_CHALLENGE_TTL_SECONDS = int(os.getenv("TELEGRAM_LOGIN_CHALLENGE_TTL_SECONDS", "300"))
    TELEGRAM_CHANNEL_CHALLENGE_TTL_SECONDS = int(os.getenv("TELEGRAM_CHANNEL_CHALLENGE_TTL_SECONDS", "600"))


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class TestingConfig(BaseConfig):
    TESTING = True
    SECRET_KEY = "test-only-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    TELEGRAM_BOT_USERNAME = "cloudora_test_bot"
    TELEGRAM_BOT_TOKEN = "test-bot-token"
    TELEGRAM_WEBHOOK_SECRET = "test-webhook-secret"
    AUTH_TOKEN_MAX_AGE_SECONDS = 3600
    TELEGRAM_LOGIN_CHALLENGE_TTL_SECONDS = 300
    TELEGRAM_CHANNEL_CHALLENGE_TTL_SECONDS = 600


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False


def get_config():
    environment = os.getenv("FLASK_ENV", "development").lower()
    return {"development": DevelopmentConfig, "testing": TestingConfig, "production": ProductionConfig}.get(environment, DevelopmentConfig)
