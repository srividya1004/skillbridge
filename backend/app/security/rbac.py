import hashlib
from datetime import datetime, timezone
from functools import wraps
from flask import current_app, g, request
from app.utils.responses import err


def hash_session_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _load_current_user():
    db = current_app.extensions.get("db")
    if db is None:
        return None, None, ("DB_UNAVAILABLE", "Database is not configured.", 503)

    raw_token = request.cookies.get(current_app.config["SESSION_COOKIE_NAME"])
    if not raw_token:
        return None, None, ("UNAUTHENTICATED", "Authentication required.", 401)

    token_hash = hash_session_token(raw_token)
    now = datetime.now(timezone.utc)
    session_doc = db.sessions.find_one({"token_hash": token_hash, "revoked": {"$ne": True}})
    if not session_doc:
        return None, None, ("UNAUTHENTICATED", "Session is invalid or expired.", 401)

    expires_at = session_doc.get("expires_at")
    if expires_at is not None:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= now:
            return None, None, ("SESSION_EXPIRED", "Session has expired. Please sign in again.", 401)

    user_doc = db.users.find_one({"_id": session_doc["user_id"]})
    if not user_doc:
        return None, None, ("UNAUTHENTICATED", "Account no longer exists.", 401)

    if user_doc.get("status") == "suspended":
        return None, None, ("ACCOUNT_SUSPENDED", "This account is suspended.", 403)

    return user_doc, session_doc, None


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_doc, session_doc, error_info = _load_current_user()
        if error_info:
            code, msg, status = error_info
            return err(code, msg, status)
        g.current_user = user_doc
        g.current_session = session_doc
        g.session_csrf = session_doc.get("csrf_token", "")
        return fn(*args, **kwargs)

    return wrapper


def require_role(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            role = g.current_user.get("role")
            if role not in allowed_roles:
                return err("FORBIDDEN", "You do not have permission to access this resource.", 403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def require_approved_recruiter(fn):
    @wraps(fn)
    @require_role("recruiter")
    def wrapper(*args, **kwargs):
        db = current_app.extensions.get("db")
        rec_profile = db.recruiter_profiles.find_one({"user_id": g.current_user["_id"]})
        if not rec_profile or rec_profile.get("verification_status") != "approved":
            status_val = rec_profile.get("verification_status", "pending") if rec_profile else "pending"
            return err(
                "RECRUITER_NOT_APPROVED",
                "Recruiter account is awaiting admin verification.",
                403,
                {"verification_status": status_val},
            )
        g.recruiter_profile = rec_profile
        return fn(*args, **kwargs)

    return wrapper
