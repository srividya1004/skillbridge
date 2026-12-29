import secrets
from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, g, request
from app.security.csrf import clear_csrf_cookie, generate_csrf_token, require_csrf, set_csrf_cookie
from app.security.passwords import hash_password, verify_password
from app.security.rate_limit import rate_limit
from app.security.rbac import hash_session_token, require_auth
from app.security.sanitize import (
    clean_str,
    contains_nosql_operators,
    is_valid_email,
    normalize_email,
    validate_password_strength,
)
from app.services.email_brevo import get_email_service_status
from app.services.oauth_google import get_google_oauth_status
from app.utils.responses import err, ok

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")

ALLOWED_PUBLIC_ROLES = ("job_seeker", "recruiter")


def _issue_session(db, user_doc):
    raw_token = secrets.token_urlsafe(48)
    csrf_token = generate_csrf_token()
    now = datetime.now(timezone.utc)
    ttl_hours = current_app.config.get("SESSION_TTL_HOURS", 24)
    expires_at = now + timedelta(hours=ttl_hours)

    db.sessions.insert_one(
        {
            "user_id": user_doc["_id"],
            "token_hash": hash_session_token(raw_token),
            "csrf_token": csrf_token,
            "revoked": False,
            "created_at": now,
            "expires_at": expires_at,
        }
    )
    return raw_token, csrf_token, expires_at


def _attach_auth_cookies(response, raw_token: str, csrf_token: str, expires_at: datetime):
    response.set_cookie(
        current_app.config["SESSION_COOKIE_NAME"],
        raw_token,
        httponly=True,
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        expires=expires_at,
        path="/",
    )
    set_csrf_cookie(response, csrf_token)


def _serialize_user(db, user_doc):
    role = user_doc["role"]
    profile_summary = {}
    if role == "job_seeker":
        prof = db.job_seeker_profiles.find_one({"user_id": user_doc["_id"]}) or {}
        profile_summary = {
            "onboarding_completed": bool(prof.get("onboarding_completed", False)),
            "visibility": bool(prof.get("visibility", False)),
            "career_stage": prof.get("career_stage"),
        }
    elif role == "recruiter":
        rec = db.recruiter_profiles.find_one({"user_id": user_doc["_id"]}) or {}
        profile_summary = {
            "verification_status": rec.get("verification_status", "pending"),
            "company_name": rec.get("company_name", ""),
            "correction_reason": rec.get("correction_reason", ""),
        }

    return {
        "id": str(user_doc["_id"]),
        "name": user_doc.get("name", ""),
        "email": user_doc.get("email", ""),
        "role": role,
        "status": user_doc.get("status", "active"),
        "email_verified": bool(user_doc.get("email_verified", False)),
        "profile": profile_summary,
    }


@auth_bp.get("/providers")
def providers():
    return ok(
        {
            "google_oauth": get_google_oauth_status(),
            "email_brevo": get_email_service_status(),
        }
    )


@auth_bp.post("/register")
@rate_limit("auth_register")
def register():
    db = current_app.extensions.get("db")
    if db is None:
        return err("DB_UNAVAILABLE", "Database is not configured.", 503)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or contains_nosql_operators(payload):
        return err("VALIDATION_ERROR", "Invalid request body.", 400)

    name = clean_str(payload.get("name"), max_len=100)
    email = payload.get("email", "")
    email_norm = normalize_email(email)
    password = payload.get("password", "")
    role = clean_str(payload.get("role"), max_len=30)

    if role == "admin":
        return err("FORBIDDEN_ROLE", "Admin accounts cannot be publicly registered.", 403)
    if role not in ALLOWED_PUBLIC_ROLES:
        return err("VALIDATION_ERROR", "Role must be job_seeker or recruiter.", 400)
    if len(name) < 2:
        return err("VALIDATION_ERROR", "Full name must be at least 2 characters.", 400)
    if not is_valid_email(email_norm):
        return err("VALIDATION_ERROR", "Please enter a valid email address.", 400)

    pw_ok, pw_msg = validate_password_strength(password)
    if not pw_ok:
        return err("VALIDATION_ERROR", pw_msg, 400)

    company_name = clean_str(payload.get("company_name"), max_len=120)
    company_website = clean_str(payload.get("company_website"), max_len=200)
    if role == "recruiter" and len(company_name) < 2:
        return err("VALIDATION_ERROR", "Company name is required for recruiter registration.", 400)

    if db.users.find_one({"email_normalized": email_norm}):
        return err("EMAIL_EXISTS", "An account with this email already exists.", 409)

    now = datetime.now(timezone.utc)
    user_doc = {
        "name": name,
        "email": email.strip(),
        "email_normalized": email_norm,
        "password_hash": hash_password(password),
        "role": role,
        "status": "active",
        "email_verified": False,
        "created_at": now,
        "updated_at": now,
    }
    res = db.users.insert_one(user_doc)
    user_doc["_id"] = res.inserted_id

    if role == "job_seeker":
        db.job_seeker_profiles.insert_one(
            {
                "user_id": user_doc["_id"],
                "career_stage": None,
                "target_roles": [],
                "other_role": "",
                "location": "",
                "preferred_industries": [],
                "work_modes": [],
                "skills": [],
                "education": [],
                "experience": [],
                "projects": [],
                "availability_date": None,
                "visibility": False,  # Private by default per PRD/SRD
                "onboarding_completed": False,
                "resume_status": "none",
                "created_at": now,
                "updated_at": now,
            }
        )
    elif role == "recruiter":
        db.recruiter_profiles.insert_one(
            {
                "user_id": user_doc["_id"],
                "company_name": company_name,
                "company_website": company_website,
                "verification_status": "pending",
                "correction_reason": "",
                "created_at": now,
                "updated_at": now,
            }
        )

    raw_token, csrf_token, expires_at = _issue_session(db, user_doc)
    resp, status = ok({"user": _serialize_user(db, user_doc), "csrf_token": csrf_token}, status=201)
    _attach_auth_cookies(resp, raw_token, csrf_token, expires_at)
    return resp, status


@auth_bp.post("/login")
@rate_limit("auth_login")
def login():
    db = current_app.extensions.get("db")
    if db is None:
        return err("DB_UNAVAILABLE", "Database is not configured.", 503)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or contains_nosql_operators(payload):
        return err("VALIDATION_ERROR", "Invalid request body.", 400)

    email_norm = normalize_email(payload.get("email", ""))
    password = payload.get("password", "")

    if not email_norm or not isinstance(password, str) or not password:
        return err("INVALID_CREDENTIALS", "Invalid email or password.", 401)

    user_doc = db.users.find_one({"email_normalized": email_norm})
    if not user_doc or not verify_password(user_doc.get("password_hash", ""), password):
        return err("INVALID_CREDENTIALS", "Invalid email or password.", 401)

    if user_doc.get("status") == "suspended":
        return err("ACCOUNT_SUSPENDED", "This account is suspended.", 403)

    raw_token, csrf_token, expires_at = _issue_session(db, user_doc)
    resp, status = ok({"user": _serialize_user(db, user_doc), "csrf_token": csrf_token})
    _attach_auth_cookies(resp, raw_token, csrf_token, expires_at)
    return resp, status


@auth_bp.post("/logout")
@require_auth
@require_csrf
def logout():
    db = current_app.extensions.get("db")
    db.sessions.update_one(
        {"_id": g.current_session["_id"]},
        {"$set": {"revoked": True, "revoked_at": datetime.now(timezone.utc)}},
    )
    resp, status = ok({"logged_out": True})
    resp.delete_cookie(
        current_app.config["SESSION_COOKIE_NAME"],
        path="/",
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        secure=current_app.config["SESSION_COOKIE_SECURE"],
    )
    clear_csrf_cookie(resp)
    return resp, status


@auth_bp.get("/me")
@require_auth
def me():
    db = current_app.extensions.get("db")
    return ok({"user": _serialize_user(db, g.current_user), "csrf_token": g.session_csrf})


@auth_bp.get("/google/start")
def google_start():
    status = get_google_oauth_status()
    if not status["configured"]:
        return err(
            "INTEGRATION_UNCONFIGURED",
            "Google OAuth is not configured on this server.",
            503,
            status,
        )
    return err("NOT_IMPLEMENTED_YET", "Google OAuth callback flow requires live credentials.", 503, status)


@auth_bp.get("/google/callback")
def google_callback():
    status = get_google_oauth_status()
    if not status["configured"]:
        return err(
            "INTEGRATION_UNCONFIGURED",
            "Google OAuth is not configured on this server.",
            503,
            status,
        )
    return err("NOT_IMPLEMENTED_YET", "Google OAuth callback flow requires live credentials.", 503, status)


@auth_bp.post("/forgot-password")
@rate_limit("auth_recovery")
def forgot_password():
    email_status = get_email_service_status()
    if not email_status["configured"]:
        return err(
            "INTEGRATION_UNCONFIGURED",
            "Transactional email service (Brevo) is not configured on this server.",
            503,
            email_status,
        )
    return ok(
        {
            "accepted": True,
            "message": "If an account exists for that email, recovery instructions have been queued.",
        }
    )


@auth_bp.post("/verify")
@require_auth
@require_csrf
def request_verification():
    email_status = get_email_service_status()
    if not email_status["configured"]:
        return err(
            "INTEGRATION_UNCONFIGURED",
            "Transactional email service (Brevo) is not configured on this server.",
            503,
            email_status,
        )
    return err("NOT_IMPLEMENTED_YET", "Email verification dispatch requires live Brevo setup.", 503, email_status)
