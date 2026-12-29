import hmac
import secrets
from functools import wraps
from flask import current_app, g, request
from app.utils.responses import err


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def set_csrf_cookie(response, token: str):
    response.set_cookie(
        current_app.config["CSRF_COOKIE_NAME"],
        token,
        httponly=False,
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        path="/",
    )


def clear_csrf_cookie(response):
    response.delete_cookie(
        current_app.config["CSRF_COOKIE_NAME"],
        path="/",
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        secure=current_app.config["SESSION_COOKIE_SECURE"],
    )


def require_csrf(fn):
    """Verify double-submit CSRF token on authenticated state-changing requests."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return fn(*args, **kwargs)
        cookie_token = request.cookies.get(current_app.config["CSRF_COOKIE_NAME"], "")
        header_token = request.headers.get("X-CSRF-Token", "")
        session_csrf = getattr(g, "session_csrf", "")
        if not cookie_token or not header_token:
            return err("CSRF_MISSING", "Missing CSRF protection token.", 403)
        if not hmac.compare_digest(cookie_token, header_token):
            return err("CSRF_INVALID", "Invalid CSRF protection token.", 403)
        if session_csrf and not hmac.compare_digest(session_csrf, header_token):
            return err("CSRF_INVALID", "CSRF token does not match active session.", 403)
        return fn(*args, **kwargs)

    return wrapper
