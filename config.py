"""Application configuration for AI TrustCheck."""

import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"

# Load environment variables from local .env if present
load_dotenv(BASE_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


class Config:
    """Default configuration driven by environment variables."""

    # Secret key for sessions and CSRF tokens; never hardcode production secrets
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)

    # SQLite database stored inside instance/ outside static/
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{(INSTANCE_DIR / 'trustcheck.db').as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session and cookie security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _parse_bool(os.getenv("SESSION_COOKIE_SECURE"), default=False)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    # Request and input size limits
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1 MB max HTTP payload
    ANALYZER_MAX_RESPONSE_CHARS = 5000
    ANALYZER_MAX_PROMPT_CHARS = 1000
    ANALYZER_MIN_RESPONSE_CHARS = 20

    # Google Gemini API settings (read only on the backend)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    GEMINI_TIMEOUT_SECONDS = _parse_int(os.getenv("GEMINI_TIMEOUT_SECONDS"), default=25)

    # Rate limiting storage (memory is suitable for single-process local development)
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_ENABLED = True


class TestingConfig(Config):
    """Isolated configuration for automated tests."""

    TESTING = True
    SECRET_KEY = "test-only-ephemeral-secret-key-not-for-production"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = True
    RATELIMIT_ENABLED = False
    SESSION_COOKIE_SECURE = False
    GEMINI_API_KEY = ""
