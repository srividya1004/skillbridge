from datetime import datetime, timezone
from flask import Blueprint, current_app, g, request
from app.security.csrf import require_csrf
from app.security.rbac import require_role
from app.security.sanitize import clean_str, clean_str_list, contains_nosql_operators
from app.utils.responses import err, ok

profiles_bp = Blueprint("profiles", __name__, url_prefix="/api/v1")

ALLOWED_CAREER_STAGES = ("student", "fresher", "experienced")
ALLOWED_WORK_MODES = ("remote", "hybrid", "onsite")


def _serialize_seeker_profile(doc):
    return {
        "career_stage": doc.get("career_stage"),
        "target_roles": doc.get("target_roles", []),
        "other_role": doc.get("other_role", ""),
        "location": doc.get("location", ""),
        "preferred_industries": doc.get("preferred_industries", []),
        "work_modes": doc.get("work_modes", []),
        "skills": doc.get("skills", []),
        "education": doc.get("education", []),
        "experience": doc.get("experience", []),
        "projects": doc.get("projects", []),
        "availability_date": doc.get("availability_date"),
        "visibility": bool(doc.get("visibility", False)),
        "onboarding_completed": bool(doc.get("onboarding_completed", False)),
        "resume_status": doc.get("resume_status", "none"),
    }


@profiles_bp.get("/users/me/profile")
@require_role("job_seeker")
def get_seeker_profile():
    db = current_app.extensions.get("db")
    doc = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "Job seeker profile not found.", 404)
    return ok(_serialize_seeker_profile(doc))


@profiles_bp.patch("/users/me/profile")
@require_role("job_seeker")
@require_csrf
def update_seeker_profile():
    db = current_app.extensions.get("db")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or contains_nosql_operators(payload):
        return err("VALIDATION_ERROR", "Invalid request body.", 400)

    updates = {"updated_at": datetime.now(timezone.utc)}

    if "career_stage" in payload:
        stage = clean_str(payload.get("career_stage"), 30)
        if stage not in ALLOWED_CAREER_STAGES:
            return err("VALIDATION_ERROR", "career_stage must be student, fresher, or experienced.", 400)
        updates["career_stage"] = stage

    if "target_roles" in payload:
        updates["target_roles"] = clean_str_list(payload.get("target_roles"), max_items=10, max_len=80)

    if "other_role" in payload:
        updates["other_role"] = clean_str(payload.get("other_role"), max_len=80)

    if "location" in payload:
        updates["location"] = clean_str(payload.get("location"), max_len=120)

    if "preferred_industries" in payload:
        updates["preferred_industries"] = clean_str_list(payload.get("preferred_industries"), max_items=10, max_len=80)

    if "work_modes" in payload:
        modes = [m for m in clean_str_list(payload.get("work_modes"), max_items=3, max_len=20) if m in ALLOWED_WORK_MODES]
        updates["work_modes"] = modes

    if "skills" in payload:
        updates["skills"] = clean_str_list(payload.get("skills"), max_items=50, max_len=60)

    if "availability_date" in payload:
        avail = payload.get("availability_date")
        if avail is None or avail == "":
            updates["availability_date"] = None
        elif isinstance(avail, str) and len(avail) <= 30:
            updates["availability_date"] = avail.strip()
        else:
            return err("VALIDATION_ERROR", "Invalid availability_date format.", 400)

    if "onboarding_completed" in payload:
        updates["onboarding_completed"] = bool(payload.get("onboarding_completed"))

    if "visibility" in payload:
        updates["visibility"] = bool(payload.get("visibility"))

    db.job_seeker_profiles.update_one({"user_id": g.current_user["_id"]}, {"$set": updates})
    doc = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]})
    return ok(_serialize_seeker_profile(doc))


@profiles_bp.patch("/users/me/privacy")
@require_role("job_seeker")
@require_csrf
def update_seeker_privacy():
    db = current_app.extensions.get("db")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or "visibility" not in payload or not isinstance(payload["visibility"], bool):
        return err("VALIDATION_ERROR", "visibility must be a boolean.", 400)

    db.job_seeker_profiles.update_one(
        {"user_id": g.current_user["_id"]},
        {"$set": {"visibility": payload["visibility"], "updated_at": datetime.now(timezone.utc)}},
    )
    doc = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]})
    return ok({"visibility": bool(doc.get("visibility", False))})
