import uuid
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, request
from app.intelligence.candidate_ranker import rank_candidates_for_job
from app.security.csrf import require_csrf
from app.security.rbac import require_approved_recruiter, require_role
from app.security.sanitize import clean_str, clean_str_list
from app.utils.responses import err, ok

recruiter_bp = Blueprint("recruiter", __name__, url_prefix="/api/v1/recruiter")


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _audit(db, operation: str, target_id, outcome: str = "success", details: dict | None = None):
    try:
        db.audit_logs.insert_one({
            "actor_id": g.current_user["_id"],
            "role": g.current_user.get("role"),
            "operation": operation,
            "target_id": str(target_id) if target_id else None,
            "outcome": outcome,
            "details": details or {},
            "created_at": datetime.now(timezone.utc),
        })
    except Exception:
        pass


def _serialize_recruiter_job(doc, app_count=0):
    return {
        "id": str(doc["_id"]),
        "source": doc.get("source", "internal"),
        "title": doc.get("title", ""),
        "company_name": doc.get("company_name", ""),
        "industry": doc.get("industry", "General"),
        "location": doc.get("location", ""),
        "work_mode": doc.get("work_mode", ""),
        "job_type": doc.get("job_type", "full_time"),
        "salary_text": doc.get("salary_text", ""),
        "experience_level": doc.get("experience_level", ""),
        "min_years": doc.get("min_years"),
        "education_requirement": doc.get("education_requirement", ""),
        "required_skills": doc.get("required_skills", []),
        "preferred_skills": doc.get("preferred_skills", []),
        "description": doc.get("description", ""),
        "status": doc.get("status", "active"),
        "application_count": app_count,
        "posted_at": doc["posted_at"].isoformat() if isinstance(doc.get("posted_at"), datetime) else doc.get("posted_at"),
        "expires_at": doc["expires_at"].isoformat() if isinstance(doc.get("expires_at"), datetime) else doc.get("expires_at"),
    }


def _build_consented_candidates(db) -> list[dict]:
    """Load ONLY consented (visibility=True) active job seekers with job-relevant fields (no sensitive PII/demographics)."""
    profiles = list(db.job_seeker_profiles.find({"visibility": True}).limit(250))
    if not profiles:
        return []
    user_ids = [p["user_id"] for p in profiles]
    active_users = {
        u["_id"]: u
        for u in db.users.find({"_id": {"$in": user_ids}, "role": "job_seeker", "status": "active"}, {"name": 1})
    }

    candidates = []
    for p in profiles:
        uid = p["user_id"]
        u = active_users.get(uid)
        if not u:
            continue

        skills = list(p.get("skills") or [])
        edu_lines, exp_lines = [], []
        if p.get("active_resume_id"):
            an = db.resume_analyses.find_one(
                {"resume_id": p["active_resume_id"], "owner_id": uid}, sort=[("created_at", -1)]
            )
            if an:
                snap = an.get("confirmed_snapshot") or an.get("draft") or {}
                for s in snap.get("skills") or []:
                    if s not in skills:
                        skills.append(s)
                edu_lines = [str(e) for e in (snap.get("education") or [])]
                exp_lines = [str(e) for e in (snap.get("experience") or [])]

        # Assessment evidence (>= 5 questions completed)
        assessed = {}
        for ad in db.assessment_attempts.find({"owner_id": uid, "status": "completed"}).sort("completed_at", -1):
            if len(ad.get("responses") or []) >= 5 and ad.get("skill") and ad["skill"] not in assessed:
                assessed[ad["skill"]] = {
                    "score_pct": ad.get("score_pct"),
                    "proficiency_label": ad.get("proficiency_label"),
                }

        candidates.append({
            "user_id": str(uid),
            "display_name": u.get("name", "Candidate"),
            "career_stage": p.get("career_stage", "fresher"),
            "location": p.get("location", ""),
            "target_roles": [r for r in (p.get("target_roles") or []) if r != "Other"],
            "work_modes": p.get("work_modes", []),
            "skills": skills,
            "assessed_skills": assessed,
            "education_lines": edu_lines,
            "experience_lines": exp_lines,
        })
    return candidates


@recruiter_bp.get("/company")
@require_role("recruiter")
def get_recruiter_company():
    db = current_app.extensions.get("db")
    rec = db.recruiter_profiles.find_one({"user_id": g.current_user["_id"]})
    if not rec:
        return err("NOT_FOUND", "Recruiter profile not found.", 404)
    return ok({
        "company_name": rec.get("company_name", ""),
        "company_website": rec.get("company_website", ""),
        "industry": rec.get("industry", ""),
        "description": rec.get("description", ""),
        "verification_status": rec.get("verification_status", "pending"),
        "correction_reason": rec.get("correction_reason", ""),
    })


@recruiter_bp.patch("/company")
@require_role("recruiter")
@require_csrf
def update_recruiter_company():
    db = current_app.extensions.get("db")
    rec = db.recruiter_profiles.find_one({"user_id": g.current_user["_id"]})
    if not rec:
        return err("NOT_FOUND", "Recruiter profile not found.", 404)
    body = request.get_json(silent=True) or {}
    company_name = clean_str(body.get("company_name", rec.get("company_name", "")), 120)
    company_website = clean_str(body.get("company_website", rec.get("company_website", "")), 200)
    industry = clean_str(body.get("industry", rec.get("industry", "")), 80)
    description = clean_str(body.get("description", rec.get("description", "")), 800)

    if not company_name:
        return err("VALIDATION_ERROR", "Company name is required.", 400)

    cur_status = rec.get("verification_status", "pending")
    next_status = "pending" if cur_status in ("rejected", "correction_requested") else cur_status
    now = datetime.now(timezone.utc)
    db.recruiter_profiles.update_one(
        {"user_id": g.current_user["_id"]},
        {
            "$set": {
                "company_name": company_name,
                "company_website": company_website,
                "industry": industry,
                "description": description,
                "verification_status": next_status,
                "correction_reason": "" if next_status == "pending" else rec.get("correction_reason", ""),
                "updated_at": now,
            }
        },
    )
    _audit(db, "recruiter_company_update", g.current_user["_id"], details={"verification_status": next_status})
    return ok({
        "company_name": company_name,
        "company_website": company_website,
        "industry": industry,
        "description": description,
        "verification_status": next_status,
    })


@recruiter_bp.get("/dashboard")
@require_role("recruiter")
def get_recruiter_dashboard():
    db = current_app.extensions.get("db")
    rec = db.recruiter_profiles.find_one({"user_id": g.current_user["_id"]}) or {}
    ver_status = rec.get("verification_status", "pending")
    jobs = list(db.jobs.find({"recruiter_id": g.current_user["_id"]}).sort("posted_at", -1).limit(50))
    job_ids = [j["_id"] for j in jobs]
    apps = list(db.applications.find({"job_id": {"$in": job_ids}})) if job_ids else []

    pipeline = {"applied": 0, "under_review": 0, "shortlisted": 0, "interview": 0, "selected": 0, "rejected": 0}
    for a in apps:
        st = a.get("status", "applied")
        if st in pipeline:
            pipeline[st] += 1

    top_candidates = []
    if ver_status == "approved" and jobs:
        active_job = next((j for j in jobs if j.get("status") == "active"), jobs[0])
        cands = _build_consented_candidates(db)
        top_candidates = rank_candidates_for_job(active_job, cands)[:4]

    return ok({
        "verification_status": ver_status,
        "company_name": rec.get("company_name", ""),
        "correction_reason": rec.get("correction_reason", ""),
        "active_jobs_count": sum(1 for j in jobs if j.get("status") == "active"),
        "total_jobs_count": len(jobs),
        "total_applications": len(apps),
        "pipeline": pipeline,
        "top_candidates": top_candidates,
    })


@recruiter_bp.get("/jobs")
@require_approved_recruiter
def list_recruiter_jobs():
    db = current_app.extensions.get("db")
    docs = list(db.jobs.find({"recruiter_id": g.current_user["_id"]}).sort("posted_at", -1).limit(100))
    job_ids = [d["_id"] for d in docs]
    counts = {}
    if job_ids:
        for a in db.applications.find({"job_id": {"$in": job_ids}}, {"job_id": 1}):
            k = str(a["job_id"])
            counts[k] = counts.get(k, 0) + 1
    return ok({"items": [_serialize_recruiter_job(d, counts.get(str(d["_id"]), 0)) for d in docs]})


@recruiter_bp.post("/jobs")
@require_approved_recruiter
@require_csrf
def create_recruiter_job():
    db = current_app.extensions.get("db")
    rec = db.recruiter_profiles.find_one({"user_id": g.current_user["_id"]}) or {}
    body = request.get_json(silent=True) or {}

    title = clean_str(body.get("title", ""), 120)
    location = clean_str(body.get("location", ""), 80)
    industry = clean_str(body.get("industry", rec.get("industry", "General")), 80) or "General"
    work_mode = clean_str(body.get("work_mode", ""), 30).lower()
    job_type = clean_str(body.get("job_type", "full_time"), 30).lower()
    salary_text = clean_str(body.get("salary_text", ""), 80)
    experience_level = clean_str(body.get("experience_level", ""), 40)
    education_requirement = clean_str(body.get("education_requirement", ""), 100)
    description = clean_str(body.get("description", ""), 4000)
    required_skills = clean_str_list(body.get("required_skills"), max_items=25, max_len=60)
    preferred_skills = clean_str_list(body.get("preferred_skills"), max_items=20, max_len=60)
    status_val = clean_str(body.get("status", "active"), 20).lower()
    if status_val not in ("active", "draft"):
        status_val = "active"
    min_years = body.get("min_years")
    if min_years is not None and not isinstance(min_years, (int, float)):
        min_years = None

    if not title or not description:
        return err("VALIDATION_ERROR", "Job title and description are required.", 400)

    now = datetime.now(timezone.utc)
    doc = {
        "source": "internal",
        "external_id": f"int-{uuid.uuid4().hex[:12]}",
        "recruiter_id": g.current_user["_id"],
        "company_name": rec.get("company_name", "Verified Employer"),
        "title": title,
        "industry": industry,
        "location": location,
        "work_mode": work_mode if work_mode in ("remote", "hybrid", "onsite") else "",
        "job_type": job_type if job_type in ("full_time", "part_time", "internship", "contract") else "full_time",
        "salary_text": salary_text,
        "experience_level": experience_level,
        "min_years": min_years,
        "education_requirement": education_requirement,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "description": description,
        "is_partial_snippet": False,
        "status": status_val,
        "posted_at": now,
        "updated_at": now,
        "expires_at": now + timedelta(days=60),
    }
    res = db.jobs.insert_one(doc)
    doc["_id"] = res.inserted_id
    _audit(db, "recruiter_job_create", res.inserted_id, details={"title": title, "status": status_val})
    return ok(_serialize_recruiter_job(doc, 0), status=201)


@recruiter_bp.patch("/jobs/<job_id>")
@require_approved_recruiter
@require_csrf
def update_recruiter_job(job_id):
    db = current_app.extensions.get("db")
    jid = _oid(job_id)
    if not jid:
        return err("INVALID_ID", "Invalid job ID.", 400)
    job = db.jobs.find_one({"_id": jid, "recruiter_id": g.current_user["_id"]})
    if not job:
        return err("NOT_FOUND", "Job not found.", 404)

    body = request.get_json(silent=True) or {}
    updates = {"updated_at": datetime.now(timezone.utc)}
    for field, limit in [("title", 120), ("location", 80), ("industry", 80), ("salary_text", 80), ("experience_level", 40), ("education_requirement", 100), ("description", 4000)]:
        if field in body:
            updates[field] = clean_str(body[field], limit)
    if "work_mode" in body and body["work_mode"] in ("", "remote", "hybrid", "onsite"):
        updates["work_mode"] = body["work_mode"]
    if "job_type" in body and body["job_type"] in ("full_time", "part_time", "internship", "contract"):
        updates["job_type"] = body["job_type"]
    if "required_skills" in body:
        updates["required_skills"] = clean_str_list(body["required_skills"], max_items=25, max_len=60)
    if "preferred_skills" in body:
        updates["preferred_skills"] = clean_str_list(body["preferred_skills"], max_items=20, max_len=60)
    if "status" in body and body["status"] in ("active", "draft", "closed"):
        updates["status"] = body["status"]

    db.jobs.update_one({"_id": jid, "recruiter_id": g.current_user["_id"]}, {"$set": updates})
    updated = db.jobs.find_one({"_id": jid})
    _audit(db, "recruiter_job_update", jid, details={"status": updated.get("status")})
    return ok(_serialize_recruiter_job(updated))


@recruiter_bp.get("/jobs/<job_id>/candidates")
@require_approved_recruiter
def discover_candidates_for_job(job_id):
    db = current_app.extensions.get("db")
    jid = _oid(job_id)
    if not jid:
        return err("INVALID_ID", "Invalid job ID.", 400)
    job = db.jobs.find_one({"_id": jid, "recruiter_id": g.current_user["_id"]})
    if not job:
        return err("NOT_FOUND", "Job not found.", 404)

    candidates = _build_consented_candidates(db)
    ranked = rank_candidates_for_job(job, candidates)
    return ok({
        "job_title": job.get("title"),
        "items": ranked[:50],
        "disclaimer": "Match scores measure job-relevant skill and profile alignment only. Recruiters retain full hiring responsibility.",
    })


@recruiter_bp.get("/jobs/<job_id>/applications")
@require_approved_recruiter
def list_job_applications(job_id):
    db = current_app.extensions.get("db")
    jid = _oid(job_id)
    if not jid:
        return err("INVALID_ID", "Invalid job ID.", 400)
    job = db.jobs.find_one({"_id": jid, "recruiter_id": g.current_user["_id"]})
    if not job:
        return err("NOT_FOUND", "Job not found.", 404)

    apps = list(db.applications.find({"job_id": jid}).sort("submitted_at", -1))
    items = []
    for a in apps:
        user_doc = db.users.find_one({"_id": a["applicant_id"]}, {"name": 1}) or {}
        items.append({
            "id": str(a["_id"]),
            "job_id": str(a["job_id"]),
            "applicant_name": user_doc.get("name", "Applicant"),
            "status": a.get("status", "applied"),
            "shared_skills": a.get("shared_skills", []),
            "resume_name": a.get("resume_name"),
            "cover_note": a.get("cover_note", ""),
            "interview_details": a.get("interview_details"),
            "status_history": a.get("status_history", []),
            "submitted_at": a["submitted_at"].isoformat() if a.get("submitted_at") else None,
        })
    return ok({"job_title": job.get("title"), "items": items})
