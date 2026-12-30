import hashlib
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, request
from werkzeug.utils import secure_filename
from app.intelligence.resume_parser import parse_resume_intelligence, validate_resume_bytes
from app.security.csrf import require_csrf
from app.security.rbac import require_role
from app.security.sanitize import clean_str, clean_str_list, contains_nosql_operators
from app.services.resume_storage import delete_resume_blob, read_resume_blob, save_resume_blob
from app.utils.responses import err, ok

resumes_bp = Blueprint("resumes", __name__, url_prefix="/api/v1/resumes")

MAX_VERSIONS_PER_USER = 3


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _serialize_resume(doc):
    return {
        "id": str(doc["_id"]),
        "original_name": doc.get("original_name", ""),
        "file_type": doc.get("file_type", ""),
        "size_bytes": doc.get("size_bytes", 0),
        "version": doc.get("version", 1),
        "is_active": bool(doc.get("is_active", False)),
        "parse_status": doc.get("parse_status", "pending"),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
    }


def _serialize_analysis(doc):
    return {
        "id": str(doc["_id"]),
        "resume_id": str(doc["resume_id"]),
        "parse_status": doc.get("parse_status", "parsed"),
        "page_count": doc.get("page_count", 0),
        "warnings": doc.get("warnings", []),
        "sections_detected": doc.get("sections_detected", []),
        "draft": doc.get("draft", {}),
        "confirmed_snapshot": doc.get("confirmed_snapshot"),
        "confirmed_at": doc["confirmed_at"].isoformat() if doc.get("confirmed_at") else None,
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
    }


@resumes_bp.post("")
@require_role("job_seeker")
@require_csrf
def upload_resume():
    db = current_app.extensions.get("db")
    if "file" not in request.files:
        return err("VALIDATION_ERROR", "No resume file provided.", 400)

    f = request.files["file"]
    safe_name = secure_filename(f.filename or "resume")
    raw_bytes = f.read()

    valid, file_type, msg = validate_resume_bytes(safe_name, raw_bytes)
    if not valid:
        status = 413 if "size limit" in msg.lower() else 400
        return err("INVALID_RESUME_FILE", msg, status)

    existing = list(db.resumes.find({"owner_id": g.current_user["_id"]}).sort("version", 1))
    if len(existing) >= MAX_VERSIONS_PER_USER:
        return err(
            "VERSION_LIMIT_REACHED",
            f"Maximum {MAX_VERSIONS_PER_USER} resume versions allowed. Delete an older version before uploading a new one.",
            409,
        )

    next_version = (existing[-1]["version"] + 1) if existing else 1
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    mime = "application/pdf" if file_type == "pdf" else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    file_id = save_resume_blob(db, safe_name, raw_bytes, mime, g.current_user["_id"])
    parsed = parse_resume_intelligence(raw_bytes, file_type)
    now = datetime.now(timezone.utc)

    # Deactivate previous resumes atomically per user
    db.resumes.update_many({"owner_id": g.current_user["_id"]}, {"$set": {"is_active": False}})

    resume_doc = {
        "owner_id": g.current_user["_id"],
        "file_id": file_id,
        "sha256": sha256,
        "mime": mime,
        "file_type": file_type,
        "size_bytes": len(raw_bytes),
        "original_name": safe_name,
        "version": next_version,
        "is_active": True,
        "parse_status": parsed["parse_status"],
        "created_at": now,
    }
    res = db.resumes.insert_one(resume_doc)
    resume_doc["_id"] = res.inserted_id

    analysis_doc = {
        "owner_id": g.current_user["_id"],
        "resume_id": resume_doc["_id"],
        "extraction_version": "2.0.0",
        "parse_status": parsed["parse_status"],
        "page_count": parsed["page_count"],
        "warnings": parsed["warnings"],
        "raw_text": parsed["raw_text"],
        "sections_detected": parsed["sections_detected"],
        "draft": parsed["draft"],
        "confirmed_snapshot": None,
        "created_at": now,
    }
    ares = db.resume_analyses.insert_one(analysis_doc)
    analysis_doc["_id"] = ares.inserted_id

    db.job_seeker_profiles.update_one(
        {"user_id": g.current_user["_id"]},
        {
            "$set": {
                "active_resume_id": resume_doc["_id"],
                "resume_status": parsed["parse_status"],
                "updated_at": now,
            }
        },
    )

    return ok(
        {
            "resume": _serialize_resume(resume_doc),
            "analysis": _serialize_analysis(analysis_doc),
        },
        status=201,
    )


@resumes_bp.get("")
@require_role("job_seeker")
def list_resumes():
    db = current_app.extensions.get("db")
    docs = list(db.resumes.find({"owner_id": g.current_user["_id"]}).sort("version", -1))
    return ok({"items": [_serialize_resume(d) for d in docs]})


@resumes_bp.get("/<resume_id>")
@require_role("job_seeker")
def get_resume(resume_id):
    db = current_app.extensions.get("db")
    rid = _oid(resume_id)
    if not rid:
        return err("NOT_FOUND", "Resume not found.", 404)
    doc = db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "Resume not found.", 404)
    latest_analysis = db.resume_analyses.find_one(
        {"resume_id": rid, "owner_id": g.current_user["_id"]}, sort=[("created_at", -1)]
    )
    return ok(
        {
            "resume": _serialize_resume(doc),
            "latest_analysis": _serialize_analysis(latest_analysis) if latest_analysis else None,
        }
    )


@resumes_bp.delete("/<resume_id>")
@require_role("job_seeker")
@require_csrf
def delete_resume(resume_id):
    db = current_app.extensions.get("db")
    rid = _oid(resume_id)
    if not rid:
        return err("NOT_FOUND", "Resume not found.", 404)
    doc = db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "Resume not found.", 404)

    delete_resume_blob(db, doc["file_id"])
    db.resume_analyses.delete_many({"resume_id": rid, "owner_id": g.current_user["_id"]})
    db.resumes.delete_one({"_id": rid, "owner_id": g.current_user["_id"]})

    if doc.get("is_active"):
        replacement = db.resumes.find_one(
            {"owner_id": g.current_user["_id"]}, sort=[("version", -1)]
        )
        if replacement:
            db.resumes.update_one({"_id": replacement["_id"]}, {"$set": {"is_active": True}})
            db.job_seeker_profiles.update_one(
                {"user_id": g.current_user["_id"]},
                {"$set": {"active_resume_id": replacement["_id"]}},
            )
        else:
            db.job_seeker_profiles.update_one(
                {"user_id": g.current_user["_id"]},
                {"$set": {"active_resume_id": None, "resume_status": "none"}},
            )

    return ok({"deleted": True, "id": resume_id})


@resumes_bp.post("/<resume_id>/activate")
@require_role("job_seeker")
@require_csrf
def activate_resume(resume_id):
    db = current_app.extensions.get("db")
    rid = _oid(resume_id)
    if not rid:
        return err("NOT_FOUND", "Resume not found.", 404)
    doc = db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "Resume not found.", 404)

    db.resumes.update_many({"owner_id": g.current_user["_id"]}, {"$set": {"is_active": False}})
    db.resumes.update_one({"_id": rid}, {"$set": {"is_active": True}})
    db.job_seeker_profiles.update_one(
        {"user_id": g.current_user["_id"]},
        {"$set": {"active_resume_id": rid, "resume_status": doc.get("parse_status", "parsed")}},
    )
    doc["is_active"] = True
    return ok({"resume": _serialize_resume(doc)})


@resumes_bp.post("/<resume_id>/analyze")
@require_role("job_seeker")
@require_csrf
def reanalyze_resume(resume_id):
    db = current_app.extensions.get("db")
    rid = _oid(resume_id)
    if not rid:
        return err("NOT_FOUND", "Resume not found.", 404)
    doc = db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "Resume not found.", 404)

    raw_bytes = read_resume_blob(db, doc["file_id"])
    if raw_bytes is None:
        return err("FILE_MISSING", "Stored resume file could not be read.", 404)

    parsed = parse_resume_intelligence(raw_bytes, doc["file_type"])
    now = datetime.now(timezone.utc)
    analysis_doc = {
        "owner_id": g.current_user["_id"],
        "resume_id": rid,
        "extraction_version": "2.0.0",
        "parse_status": parsed["parse_status"],
        "page_count": parsed["page_count"],
        "warnings": parsed["warnings"],
        "raw_text": parsed["raw_text"],
        "sections_detected": parsed["sections_detected"],
        "draft": parsed["draft"],
        "confirmed_snapshot": None,
        "created_at": now,
    }
    ares = db.resume_analyses.insert_one(analysis_doc)
    analysis_doc["_id"] = ares.inserted_id
    return ok({"analysis": _serialize_analysis(analysis_doc)})


@resumes_bp.get("/<resume_id>/analyses")
@require_role("job_seeker")
def get_resume_analyses(resume_id):
    db = current_app.extensions.get("db")
    rid = _oid(resume_id)
    if not rid:
        return err("NOT_FOUND", "Resume not found.", 404)
    doc = db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "Resume not found.", 404)
    items = list(
        db.resume_analyses.find({"resume_id": rid, "owner_id": g.current_user["_id"]}).sort("created_at", -1)
    )
    return ok({"items": [_serialize_analysis(a) for a in items]})


@resumes_bp.post("/<resume_id>/confirm")
@require_role("job_seeker")
@require_csrf
def confirm_resume_extraction(resume_id):
    db = current_app.extensions.get("db")
    rid = _oid(resume_id)
    if not rid:
        return err("NOT_FOUND", "Resume not found.", 404)
    doc = db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "Resume not found.", 404)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or contains_nosql_operators(payload):
        return err("VALIDATION_ERROR", "Invalid confirmation payload.", 400)

    latest = db.resume_analyses.find_one(
        {"resume_id": rid, "owner_id": g.current_user["_id"]}, sort=[("created_at", -1)]
    )
    if not latest:
        return err("NOT_FOUND", "No analysis found for this resume.", 404)

    confirmed = {
        "name": clean_str(payload.get("name", ""), 100),
        "email": clean_str(payload.get("email", ""), 150),
        "phone": clean_str(payload.get("phone", ""), 40),
        "links": clean_str_list(payload.get("links", []), 8, 200),
        "skills": clean_str_list(payload.get("skills", []), 50, 80),
        "education": clean_str_list(payload.get("education", []), 15, 250),
        "experience": clean_str_list(payload.get("experience", []), 20, 300),
        "projects": clean_str_list(payload.get("projects", []), 15, 300),
        "certifications": clean_str_list(payload.get("certifications", []), 15, 200),
    }

    now = datetime.now(timezone.utc)
    db.resume_analyses.update_one(
        {"_id": latest["_id"]},
        {"$set": {"confirmed_snapshot": confirmed, "confirmed_at": now}},
    )
    db.job_seeker_profiles.update_one(
        {"user_id": g.current_user["_id"]},
        {
            "$set": {
                "skills": confirmed["skills"],
                "education": confirmed["education"],
                "experience": confirmed["experience"],
                "projects": confirmed["projects"],
                "certifications": confirmed["certifications"],
                "resume_status": "confirmed",
                "updated_at": now,
            }
        },
    )
    latest["confirmed_snapshot"] = confirmed
    latest["confirmed_at"] = now
    return ok({"analysis": _serialize_analysis(latest)})
