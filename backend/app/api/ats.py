import hashlib
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, Response, current_app, g, request
from app.intelligence.ats_engine import (
    evaluate_general_ats,
    evaluate_job_specific_ats,
    generate_rewrite_suggestions,
)
from app.intelligence.report_pdf import build_ats_pdf_report
from app.security.csrf import require_csrf
from app.security.rbac import require_role
from app.security.sanitize import clean_str, clean_str_list, contains_nosql_operators
from app.utils.responses import err, ok

ats_bp = Blueprint("ats", __name__, url_prefix="/api/v1/ats")


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _serialize_ats(doc):
    return {
        "id": str(doc["_id"]),
        "resume_id": str(doc["resume_id"]),
        "resume_name": doc.get("resume_name", ""),
        "resume_version": doc.get("resume_version", 1),
        "mode": doc.get("mode", "general"),
        "target_role": doc.get("target_role", ""),
        "jd_hash": doc.get("jd_hash"),
        "job_description_preview": doc.get("job_description_preview", ""),
        "rubric_version": doc.get("rubric_version", "1.1.0"),
        "total_score": doc.get("total_score", 0.0),
        "previous_score": doc.get("previous_score"),
        "score_delta": doc.get("score_delta"),
        "comparable": bool(doc.get("comparable", False)),
        "compared_resume_name": doc.get("compared_resume_name", ""),
        "compared_same_resume": doc.get("compared_same_resume"),
        "summary": doc.get("summary", ""),
        "breakdown": doc.get("breakdown", []),
        "issues": doc.get("issues", []),
        "suggestions": doc.get("suggestions", []),
        "achievement_analysis": doc.get("achievement_analysis", {}),
        "readability_notes": doc.get("readability_notes", []),
        "matched_skills": doc.get("matched_skills", []),
        "missing_skills": doc.get("missing_skills", []),
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
    }


@ats_bp.post("/evaluate")
@require_role("job_seeker")
@require_csrf
def evaluate_ats():
    db = current_app.extensions.get("db")
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or contains_nosql_operators(payload):
        return err("VALIDATION_ERROR", "Invalid request body.", 400)

    mode = clean_str(payload.get("mode", "general"), 30)
    if mode not in ("general", "job_specific"):
        return err("VALIDATION_ERROR", "mode must be 'general' or 'job_specific'.", 400)

    target_role = clean_str(payload.get("target_role", ""), 100) if mode == "job_specific" else ""
    jd_text = payload.get("job_description", "")
    if mode == "job_specific" and (not isinstance(jd_text, str) or len(jd_text.strip()) < 30):
        return err(
            "VALIDATION_ERROR",
            "Please paste a job description (at least 30 characters) for job-specific ATS evaluation.",
            400,
        )

    resume_id_raw = payload.get("resume_id")
    if resume_id_raw:
        rid = _oid(resume_id_raw)
        if not rid:
            return err("NOT_FOUND", "Resume not found.", 404)
        resume_doc = db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]})
        if not resume_doc:
            return err("NOT_FOUND", "Resume not found.", 404)
    else:
        resume_doc = db.resumes.find_one({"owner_id": g.current_user["_id"], "is_active": True})

    if not resume_doc:
        return err("NO_ACTIVE_RESUME", "Upload or select a resume before running ATS evaluation.", 400)

    analysis_doc = db.resume_analyses.find_one(
        {"resume_id": resume_doc["_id"], "owner_id": g.current_user["_id"]},
        sort=[("created_at", -1)],
    )
    if not analysis_doc:
        return err("NOT_FOUND", "Resume analysis not found.", 404)

    if analysis_doc.get("parse_status") != "parsed":
        return err(
            "UNREADABLE_RESUME",
            "Selected resume has no selectable text (scanned/empty). Upload a text-based PDF/DOCX or enter your profile manually.",
            400,
        )

    profile = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]}) or {}
    career_stage = profile.get("career_stage") or "fresher"

    if mode == "general":
        result = evaluate_general_ats(analysis_doc, career_stage=career_stage, target_role=target_role)
        jd_hash = None
        jd_preview = ""
    else:
        result = evaluate_job_specific_ats(analysis_doc, jd_text, career_stage=career_stage)
        jd_norm = " ".join(jd_text.strip().split())
        jd_hash = hashlib.sha256(jd_norm.encode("utf-8")).hexdigest()
        jd_preview = jd_norm[:300]

    # Compare across original and revised resume versions when mode, target_role, jd_hash, and rubric_version match
    prev = db.ats_evaluations.find_one(
        {
            "owner_id": g.current_user["_id"],
            "mode": mode,
            "target_role": target_role,
            "jd_hash": jd_hash,
            "rubric_version": result["rubric_version"],
        },
        sort=[("created_at", -1)],
    )
    comparable = prev is not None
    prev_score = prev["total_score"] if comparable else None
    score_delta = round(result["total_score"] - prev_score, 2) if comparable else None
    compared_resume_name = prev.get("resume_name", "") if comparable else ""
    compared_same_resume = (prev.get("resume_id") == resume_doc["_id"]) if comparable else None

    now = datetime.now(timezone.utc)
    eval_doc = {
        "owner_id": g.current_user["_id"],
        "resume_id": resume_doc["_id"],
        "resume_name": resume_doc.get("original_name", ""),
        "resume_version": resume_doc.get("version", 1),
        "mode": mode,
        "target_role": target_role,
        "jd_hash": jd_hash,
        "job_description_preview": jd_preview,
        "rubric_version": result["rubric_version"],
        "total_score": result["total_score"],
        "previous_score": prev_score,
        "score_delta": score_delta,
        "comparable": comparable,
        "compared_resume_name": compared_resume_name,
        "compared_same_resume": compared_same_resume,
        "summary": result["summary"],
        "breakdown": result["breakdown"],
        "issues": result["issues"],
        "suggestions": result["suggestions"],
        "achievement_analysis": result["achievement_analysis"],
        "readability_notes": result["readability_notes"],
        "matched_skills": result["matched_skills"],
        "missing_skills": result["missing_skills"],
        "created_at": now,
    }
    ins = db.ats_evaluations.insert_one(eval_doc)
    eval_doc["_id"] = ins.inserted_id
    return ok(_serialize_ats(eval_doc), status=201)


@ats_bp.get("/history")
@require_role("job_seeker")
def ats_history():
    db = current_app.extensions.get("db")
    docs = list(
        db.ats_evaluations.find({"owner_id": g.current_user["_id"]}).sort("created_at", -1).limit(30)
    )
    return ok({"items": [_serialize_ats(d) for d in docs]})


@ats_bp.get("/<eval_id>")
@require_role("job_seeker")
def get_ats_detail(eval_id):
    db = current_app.extensions.get("db")
    eid = _oid(eval_id)
    if not eid:
        return err("NOT_FOUND", "ATS evaluation not found.", 404)
    doc = db.ats_evaluations.find_one({"_id": eid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "ATS evaluation not found.", 404)
    return ok(_serialize_ats(doc))


@ats_bp.get("/<eval_id>/report")
@require_role("job_seeker")
def download_ats_report(eval_id):
    db = current_app.extensions.get("db")
    eid = _oid(eval_id)
    if not eid:
        return err("NOT_FOUND", "ATS evaluation not found.", 404)
    doc = db.ats_evaluations.find_one({"_id": eid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "ATS evaluation not found.", 404)

    pdf_bytes = build_ats_pdf_report(
        doc,
        resume_name=doc.get("resume_name", "Resume"),
        user_name=g.current_user.get("name", "Candidate"),
    )
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="skillbridge-ats-report-{eval_id}.pdf"'
        },
    )


@ats_bp.post("/<eval_id>/rewrite-suggestions")
@require_role("job_seeker")
@require_csrf
def rewrite_suggestions(eval_id):
    db = current_app.extensions.get("db")
    eid = _oid(eval_id)
    if not eid:
        return err("NOT_FOUND", "ATS evaluation not found.", 404)
    ats_doc = db.ats_evaluations.find_one({"_id": eid, "owner_id": g.current_user["_id"]})
    if not ats_doc:
        return err("NOT_FOUND", "ATS evaluation not found.", 404)

    analysis_doc = db.resume_analyses.find_one(
        {"resume_id": ats_doc["resume_id"], "owner_id": g.current_user["_id"]},
        sort=[("created_at", -1)],
    )
    if not analysis_doc:
        return err("NOT_FOUND", "Resume analysis not found.", 404)

    items = generate_rewrite_suggestions(analysis_doc, ats_doc)
    return ok({"suggestions": items})


@ats_bp.post("/<eval_id>/apply-rewrites")
@require_role("job_seeker")
@require_csrf
def apply_approved_rewrites(eval_id):
    """Apply only user-approved bullet rewrites to confirmed_snapshot of the evaluated resume."""
    db = current_app.extensions.get("db")
    eid = _oid(eval_id)
    if not eid:
        return err("NOT_FOUND", "ATS evaluation not found.", 404)
    ats_doc = db.ats_evaluations.find_one({"_id": eid, "owner_id": g.current_user["_id"]})
    if not ats_doc:
        return err("NOT_FOUND", "ATS evaluation not found.", 404)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or contains_nosql_operators(payload):
        return err("VALIDATION_ERROR", "Invalid payload.", 400)

    approved_bullets = clean_str_list(payload.get("experience", []), 20, 300)
    analysis_doc = db.resume_analyses.find_one(
        {"resume_id": ats_doc["resume_id"], "owner_id": g.current_user["_id"]},
        sort=[("created_at", -1)],
    )
    if not analysis_doc:
        return err("NOT_FOUND", "Resume analysis not found.", 404)

    base = dict(analysis_doc.get("confirmed_snapshot") or analysis_doc.get("draft") or {})
    base["experience"] = approved_bullets
    now = datetime.now(timezone.utc)
    db.resume_analyses.update_one(
        {"_id": analysis_doc["_id"]},
        {"$set": {"confirmed_snapshot": base, "confirmed_at": now}},
    )
    return ok({"updated": True, "experience_count": len(approved_bullets)})
