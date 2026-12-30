import os
import secrets
from dotenv import load_dotenv

_ROOT_ENV = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))
if os.getenv("FLASK_ENV") not in ("testing", "production") and os.path.exists(_ROOT_ENV):
    load_dotenv(_ROOT_ENV, override=False)


def _parse_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in ("1", "true", "yes", "on")


def _parse_list(value, default=None):
    if not value:
        return default or []
    return [item.strip() for item in str(value).split(",") if item.strip()]


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    SECRET_KEY_CONFIGURED = bool(os.getenv("SECRET_KEY"))
    MONGODB_URI = os.getenv("MONGODB_URI", "").strip()
    MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "skillbridge_pilot").strip()
    SESSION_COOKIE_NAME = "sb_session"
    CSRF_COOKIE_NAME = "sb_csrf"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = _parse_bool(os.getenv("SESSION_COOKIE_SECURE"), False)
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax").strip()
    SESSION_TTL_HOURS = int(os.getenv("SESSION_TTL_HOURS", "24"))
    CORS_ORIGINS = _parse_list(
        os.getenv("CORS_ORIGINS"), ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # Google OAuth (disabled if unconfigured)
    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "").strip()
    GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "").strip()

    # Brevo Email (disabled if unconfigured; 300/day free plan limit)
    BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
    BREVO_SENDER_EMAIL = os.getenv("BREVO_SENDER_EMAIL", "").strip()
    BREVO_SENDER_NAME = os.getenv("BREVO_SENDER_NAME", "SkillBridge").strip()
    BREVO_DAILY_LIMIT = int(os.getenv("BREVO_DAILY_LIMIT", "280"))
    BREVO_RESERVED_AUTH_QUOTA = int(os.getenv("BREVO_RESERVED_AUTH_QUOTA", "50"))
    CRON_DISPATCH_SECRET = os.getenv("CRON_DISPATCH_SECRET", "").strip()

    # Jooble India API (disabled if unconfigured; 100/day official free limit)
    JOOBLE_API_KEY = os.getenv("JOOBLE_API_KEY", "").strip()
    JOOBLE_DAILY_LIMIT = int(os.getenv("JOOBLE_DAILY_LIMIT", "100"))

    # Google Gemini Free Tier (disabled by default server-side until age/region eligibility is verified)
    GEMINI_EXTERNAL_ENABLED = _parse_bool(os.getenv("GEMINI_EXTERNAL_ENABLED"), False)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    GEMINI_DAILY_LIMIT = int(os.getenv("GEMINI_DAILY_LIMIT", "250"))
    GEMINI_RPM_LIMIT = int(os.getenv("GEMINI_RPM_LIMIT", "12"))
    GEMINI_TIMEOUT_SEC = float(os.getenv("GEMINI_TIMEOUT_SEC", "6.0"))

    APP_PUBLIC_URL = os.getenv("APP_PUBLIC_URL", "http://localhost:5173").strip()
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB initial limit per SRD
    RATE_LIMIT_AUTH_MAX = int(os.getenv("RATE_LIMIT_AUTH_MAX", "15"))
    RATE_LIMIT_AUTH_WINDOW_SEC = int(os.getenv("RATE_LIMIT_AUTH_WINDOW_SEC", "60"))
    TESTING = False


class DevelopmentConfig(BaseConfig):
    DEBUG = False


class ProductionConfig(BaseConfig):
    DEBUG = False
    SESSION_COOKIE_SECURE = _parse_bool(os.getenv("SESSION_COOKIE_SECURE"), True)


class TestingConfig(BaseConfig):
    TESTING = True
    SECRET_KEY = "test-secret-key-do-not-use-in-production"
    SECRET_KEY_CONFIGURED = True
    MONGODB_URI = ""
    MONGODB_DB_NAME = os.getenv("MONGODB_TEST_DB_NAME", "skillbridge_test")
    GOOGLE_CLIENT_ID = ""
    GOOGLE_CLIENT_SECRET = ""
    GOOGLE_REDIRECT_URI = ""
    BREVO_API_KEY = ""
    BREVO_SENDER_EMAIL = ""
    SESSION_COOKIE_SECURE = False
    RATE_LIMIT_AUTH_MAX = 100
    RATE_LIMIT_AUTH_WINDOW_SEC = 60


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
