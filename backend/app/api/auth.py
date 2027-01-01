import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from flask import Blueprint, current_app, g, redirect, request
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
from app.services.email_brevo import get_email_service_status, send_password_reset_email
from app.services.oauth_google import (
    build_google_auth_url,
    consume_oauth_state,
    exchange_and_verify_google_code,
    get_google_oauth_status,
)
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


def _sanitize_next_path(raw_next: str, role_val: str = "") -> str:
    val = str(raw_next or "").strip()
    if not val or not val.startswith("/") or val.startswith("//") or "\\" in val or val.startswith("/auth"):
        return ""
    if not role_val:
        return val if len(val) <= 200 else ""
    if role_val == "job_seeker" and (val.startswith("/seeker") or val.startswith("/notifications")):
        return val[:200]
    if role_val == "recruiter" and (val.startswith("/recruiter") or val.startswith("/notifications")):
        return val[:200]
    if role_val == "admin" and (val.startswith("/admin") or val.startswith("/notifications")):
        return val[:200]
    return ""


@auth_bp.get("/google/start")
@rate_limit("auth_oauth")
def google_start():
    status = get_google_oauth_status()
    if not status["configured"]:
        return err(
            "INTEGRATION_UNCONFIGURED",
            "Google sign-in is not available right now. Please sign in with your email and password.",
            503,
            status,
        )
    db = current_app.extensions.get("db")
    if db is None:
        return err("DB_UNAVAILABLE", "Database is not configured.", 503)

    role = clean_str(request.args.get("role") or "job_seeker", max_len=30)
    mode = clean_str(request.args.get("mode") or "login", max_len=20)
    if role == "admin":
        return err("FORBIDDEN_ROLE", "Admin accounts cannot be created via Google Sign-In.", 403)
    if role not in ALLOWED_PUBLIC_ROLES:
        role = "job_seeker"
    if mode not in ("login", "register"):
        mode = "login"

    raw_next = clean_str(request.args.get("next") or "", max_len=200)
    next_path = _sanitize_next_path(raw_next)
    auth_url = build_google_auth_url(db, role, mode, next_path=next_path)
    if request.args.get("format") == "json":
        return ok({"auth_url": auth_url})
    return redirect(auth_url, code=302)


@auth_bp.get("/google/callback")
@rate_limit("auth_oauth")
def google_callback():
    status = get_google_oauth_status()
    if not status["configured"]:
        return err(
            "INTEGRATION_UNCONFIGURED",
            "Google sign-in is not available right now. Please sign in with your email and password.",
            503,
            status,
        )
    db = current_app.extensions.get("db")
    if db is None:
        return err("DB_UNAVAILABLE", "Database is not configured.", 503)

    public_url = (current_app.config.get("APP_PUBLIC_URL") or "http://localhost:5173").rstrip("/")
    oauth_err = request.args.get("error")
    if oauth_err:
        return redirect(f"{public_url}/auth?mode=login&{urlencode({'oauth_error': 'Google sign-in was cancelled or denied.'})}", code=302)

    raw_state = request.args.get("state", "")
    code = request.args.get("code", "")
    state_doc = consume_oauth_state(db, raw_state)
    if not state_doc or not code:
        return redirect(f"{public_url}/auth?mode=login&{urlencode({'oauth_error': 'Invalid or expired Google sign-in session. Please try again.'})}", code=302)

    claims, reason = exchange_and_verify_google_code(code, state_doc["code_verifier"], state_doc["nonce"])
    if not claims:
        return redirect(f"{public_url}/auth?mode=login&{urlencode({'oauth_error': f'Google sign-in verification failed ({reason}).'})}", code=302)

    sub = claims["sub"]
    email = claims["email"]
    email_norm = normalize_email(email)
    now = datetime.now(timezone.utc)

    user_doc = db.users.find_one({"google_sub": sub})
    if not user_doc:
        existing_email_user = db.users.find_one({"email_normalized": email_norm})
        if existing_email_user:
            # Never auto-link an existing password-based account solely by matching email
            return redirect(
                f"{public_url}/auth?mode=login&{urlencode({'oauth_error': 'An account with this email already exists. Please sign in with your password.'})}",
                code=302,
            )

    if user_doc:
        if user_doc.get("status") == "suspended":
            return redirect(f"{public_url}/auth?mode=login&{urlencode({'oauth_error': 'This account is suspended.'})}", code=302)
    else:
        role = state_doc.get("role", "job_seeker")
        if role not in ALLOWED_PUBLIC_ROLES:
            role = "job_seeker"
        user_doc = {
            "name": claims["name"],
            "email": email,
            "email_normalized": email_norm,
            "password_hash": "",
            "auth_provider": "google",
            "google_sub": sub,
            "role": role,
            "status": "active",
            "email_verified": True,
            "created_at": now,
            "updated_at": now,
        }
        ins = db.users.insert_one(user_doc)
        user_doc["_id"] = ins.inserted_id
        if role == "job_seeker":
            db.job_seeker_profiles.insert_one({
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
                "visibility": False,
                "onboarding_completed": False,
                "resume_status": "none",
                "created_at": now,
                "updated_at": now,
            })
        elif role == "recruiter":
            db.recruiter_profiles.insert_one({
                "user_id": user_doc["_id"],
                "company_name": "",
                "company_website": "",
                "verification_status": "pending",
                "correction_reason": "",
                "created_at": now,
                "updated_at": now,
            })

    raw_token, csrf_token, expires_at = _issue_session(db, user_doc)
    role_val = user_doc.get("role", "job_seeker")
    if role_val == "admin":
        dest = "/admin"
    elif role_val == "recruiter":
        rec = db.recruiter_profiles.find_one({"user_id": user_doc["_id"]}) or {}
        dest = "/recruiter/company" if not rec.get("company_name") else "/recruiter"
    else:
        prof = db.job_seeker_profiles.find_one({"user_id": user_doc["_id"]}) or {}
        dest = "/seeker" if prof.get("onboarding_completed") else "/seeker/onboarding"

    safe_next = _sanitize_next_path(state_doc.get("next_path", ""), role_val)
    resp = redirect(f"{public_url}{safe_next or dest}", code=302)
    _attach_auth_cookies(resp, raw_token, csrf_token, expires_at)
    return resp


@auth_bp.post("/forgot-password")
@rate_limit("auth_recovery")
def forgot_password():
    email_status = get_email_service_status()
    if not email_status["configured"]:
        return err(
            "INTEGRATION_UNCONFIGURED",
            "Password recovery email is not available right now. Please try again later.",
            503,
            email_status,
        )
    db = current_app.extensions.get("db")
    if db is None:
        return err("DB_UNAVAILABLE", "Database is not configured.", 503)

    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict) or contains_nosql_operators(payload):
        return err("VALIDATION_ERROR", "Invalid request body.", 400)

    email_norm = normalize_email(payload.get("email", ""))
    if not is_valid_email(email_norm):
        return err("VALIDATION_ERROR", "Please enter a valid email address.", 400)

    user_doc = db.users.find_one({"email_normalized": email_norm})
    if user_doc and user_doc.get("status", "active") == "active":
        now = datetime.now(timezone.utc)
        db.auth_tokens.update_many(
            {"user_id": user_doc["_id"], "purpose": "password_reset", "used": False},
            {"$set": {"used": True, "invalidated_at": now}},
        )
        raw_reset = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_reset.encode("utf-8")).hexdigest()
        db.auth_tokens.insert_one({
            "user_id": user_doc["_id"],
            "purpose": "password_reset",
            "token_hash": token_hash,
            "used": False,
            "created_at": now,
            "expires_at": now + timedelta(minutes=30),
        })
        public_url = (current_app.config.get("APP_PUBLIC_URL") or "http://localhost:5173").rstrip("/")
        reset_url = f"{public_url}/reset-password?{urlencode({'token': raw_reset})}"
        sent, code_str, _ = send_password_reset_email(user_doc["email"], user_doc.get("name", ""), reset_url, db=db)
        if not sent:
            current_app.logger.warning("Password reset email delivery failed: %s", code_str)

    # Always return generic 200 to prevent account enumeration
    return ok(
        {
            "accepted": True,
            "message": "If an account exists for that email, password reset instructions have been sent.",
        }
    )


@auth_bp.post("/reset-password")
@rate_limit("auth_recovery")
def reset_password():
    db = current_app.extensions.get("db")
    if db is None:
        return err("DB_UNAVAILABLE", "Database is not configured.", 503)

    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict) or contains_nosql_operators(payload):
        return err("VALIDATION_ERROR", "Invalid request body.", 400)

    raw_token = clean_str(payload.get("token", ""), max_len=200)
    new_password = payload.get("password", "")
    if not raw_token:
        return err("VALIDATION_ERROR", "Reset token is required.", 400)

    pw_ok, pw_msg = validate_password_strength(new_password)
    if not pw_ok:
        return err("VALIDATION_ERROR", pw_msg, 400)

    now = datetime.now(timezone.utc)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    tok_doc = db.auth_tokens.find_one_and_update(
        {"token_hash": token_hash, "purpose": "password_reset", "used": False, "expires_at": {"$gt": now}},
        {"$set": {"used": True, "used_at": now}},
    )
    if not tok_doc:
        return err("INVALID_OR_EXPIRED_TOKEN", "This password reset link is invalid or has expired.", 400)

    uid = tok_doc["user_id"]
    db.users.update_one(
        {"_id": uid},
        {"$set": {"password_hash": hash_password(new_password), "email_verified": True, "updated_at": now}},
    )
    # Revoke all active sessions after password reset
    db.sessions.update_many(
        {"user_id": uid, "revoked": False},
        {"$set": {"revoked": True, "revoked_at": now}},
    )
    db.audit_logs.insert_one({
        "actor_id": uid,
        "role": "user",
        "operation": "auth.password_reset",
        "target_id": str(uid),
        "outcome": "success",
        "created_at": now,
    })
    return ok({"reset": True, "message": "Your password has been updated. Please sign in with your new password."})


@auth_bp.post("/verify")
@require_auth
@require_csrf
def request_verification():
    email_status = get_email_service_status()
    if not email_status["configured"]:
        return err(
            "INTEGRATION_UNCONFIGURED",
            "Password recovery email is not available right now. Please try again later.",
            503,
            email_status,
        )
    return err("NOT_IMPLEMENTED_YET", "Email verification dispatch requires live Brevo setup.", 503, email_status)
