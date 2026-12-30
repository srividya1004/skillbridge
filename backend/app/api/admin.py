import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, request
from pymongo.errors import DuplicateKeyError
from app.security.csrf import require_csrf
from app.security.rbac import require_role
from app.security.sanitize import clean_str, clean_str_list
from app.utils.responses import err, ok

admin_bp = Blueprint("admin", __name__, url_prefix="/api/v1/admin")


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _audit(db, operation: str, target_id, outcome: str = "success", details: dict | None = None):
    try:
        db.audit_logs.insert_one({
            "actor_id": g.current_user["_id"],
            "role": "admin",
            "operation": operation,
            "target_id": str(target_id) if target_id else None,
            "outcome": outcome,
            "details": details or {},
            "created_at": datetime.now(timezone.utc),
        })
    except Exception:
        pass


@admin_bp.get("/overview")
@require_role("admin")
def get_admin_overview():
    db = current_app.extensions.get("db")
    days_raw = clean_str(request.args.get("days", "30"), 10).lower()
    since_dt = None
    if days_raw in ("7", "30", "90"):
        since_dt = datetime.now(timezone.utc) - timedelta(days=int(days_raw))

    users_by_role = {
        "job_seeker": db.users.count_documents({"role": "job_seeker"}),
        "recruiter": db.users.count_documents({"role": "recruiter"}),
        "admin": db.users.count_documents({"role": "admin"}),
    }

    # Genuine user registration trend within selected date window
    reg_filt = {"created_at": {"$gte": since_dt}} if since_dt else {}
    reg_counts = Counter()
    for u in db.users.find(reg_filt, {"created_at": 1}).sort("created_at", 1).limit(2000):
        dt = u.get("created_at")
        if isinstance(dt, datetime):
            reg_counts[dt.strftime("%Y-%m-%d")] += 1
    registration_trend = [{"date": d, "count": c} for d, c in sorted(reg_counts.items())[-14:]]

    recruiters_by_status = {
        "pending": db.recruiter_profiles.count_documents({"verification_status": "pending"}),
        "approved": db.recruiter_profiles.count_documents({"verification_status": "approved"}),
        "rejected": db.recruiter_profiles.count_documents({"verification_status": "rejected"}),
        "correction_requested": db.recruiter_profiles.count_documents({"verification_status": "correction_requested"}),
    }

    jobs_counts = {
        "active": db.jobs.count_documents({"status": "active"}),
        "internal": db.jobs.count_documents({"source": "internal"}),
        "external": db.jobs.count_documents({"source": {"$ne": "internal"}}),
        "closed": db.jobs.count_documents({"status": {"$in": ["closed", "moderated"]}}),
    }

    # Genuine industry distribution across active jobs
    ind_counts = Counter()
    for j in db.jobs.find({"status": "active"}, {"industry": 1}).limit(500):
        ind_counts[j.get("industry") or "General"] += 1
    jobs_by_industry = [{"industry": ind, "count": cnt} for ind, cnt in ind_counts.most_common(8)]

    # Genuine application status distribution
    app_filt = {"submitted_at": {"$gte": since_dt}} if since_dt else {}
    applications_by_status = {
        st: db.applications.count_documents({**app_filt, "status": st})
        for st in ("applied", "under_review", "shortlisted", "interview", "selected", "rejected")
    }

    catalog_counts = {
        "roles": db.role_requirements.count_documents({"active": True}),
        "resources": db.learning_resources.count_documents({"active": True}),
        "questions": db.questions.count_documents({"active": True}),
    }
    recent_audit = [
        {
            "id": str(a["_id"]),
            "role": a.get("role"),
            "operation": a.get("operation"),
            "target_id": a.get("target_id"),
            "outcome": a.get("outcome"),
            "details": a.get("details", {}),
            "created_at": a["created_at"].isoformat() if a.get("created_at") else None,
        }
        for a in db.audit_logs.find().sort("created_at", -1).limit(12)
    ]
    return ok({
        "days": days_raw,
        "users_by_role": users_by_role,
        "total_users": sum(users_by_role.values()),
        "registration_trend": registration_trend,
        "recruiters_by_status": recruiters_by_status,
        "jobs": jobs_counts,
        "jobs_by_industry": jobs_by_industry,
        "applications_by_status": applications_by_status,
        "total_applications": sum(applications_by_status.values()),
        "catalog": catalog_counts,
        "recent_audit": recent_audit,
    })


@admin_bp.get("/recruiters")
@require_role("admin")
def list_recruiters():
    db = current_app.extensions.get("db")
    status_f = clean_str(request.args.get("status", ""), 40)
    filt = {"verification_status": status_f} if status_f else {}
    recs = list(db.recruiter_profiles.find(filt).sort("created_at", -1).limit(100))
    uids = [r["user_id"] for r in recs]
    users_map = {u["_id"]: u for u in db.users.find({"_id": {"$in": uids}}, {"name": 1, "email": 1, "status": 1})} if uids else {}

    items = []
    for r in recs:
        u = users_map.get(r["user_id"], {})
        items.append({
            "user_id": str(r["user_id"]),
            "name": u.get("name", ""),
            "email": u.get("email", ""),
            "account_status": u.get("status", "active"),
            "company_name": r.get("company_name", ""),
            "company_website": r.get("company_website", ""),
            "industry": r.get("industry", ""),
            "verification_status": r.get("verification_status", "pending"),
            "correction_reason": r.get("correction_reason", ""),
        })
    return ok({"items": items})


@admin_bp.patch("/recruiters/<user_id>/verification")
@require_role("admin")
@require_csrf
def review_recruiter(user_id):
    db = current_app.extensions.get("db")
    uid = _oid(user_id)
    if not uid:
        return err("INVALID_ID", "Invalid recruiter user ID.", 400)
    rec = db.recruiter_profiles.find_one({"user_id": uid})
    if not rec:
        return err("NOT_FOUND", "Recruiter profile not found.", 404)

    body = request.get_json(silent=True) or {}
    decision = clean_str(body.get("verification_status", ""), 40)
    reason = clean_str(body.get("correction_reason", ""), 400)
    if decision not in ("approved", "rejected", "correction_requested"):
        return err("VALIDATION_ERROR", "verification_status must be approved, rejected, or correction_requested.", 400)
    if decision in ("rejected", "correction_requested") and not reason:
        return err("VALIDATION_ERROR", "Please provide a clear reason when rejecting or requesting corrections.", 400)

    now = datetime.now(timezone.utc)
    db.recruiter_profiles.update_one(
        {"user_id": uid},
        {
            "$set": {
                "verification_status": decision,
                "correction_reason": "" if decision == "approved" else reason,
                "reviewed_by": g.current_user["_id"],
                "reviewed_at": now,
            }
        },
    )
    _audit(db, f"recruiter_{decision}", uid, details={"reason": reason})

    try:
        db.notifications.insert_one({
            "recipient_id": uid,
            "event_type": "recruiter_verification",
            "title": "Company Verification Update",
            "message": (
                "Your company verification has been approved. You can now publish jobs."
                if decision == "approved"
                else f"Verification status: {decision.replace('_', ' ').title()}. Note: {reason}"
            ),
            "link": "/recruiter/company",
            "read": False,
            "created_at": now,
        })
    except DuplicateKeyError:
        pass

    return ok({"user_id": str(uid), "verification_status": decision, "correction_reason": reason})


@admin_bp.get("/users")
@require_role("admin")
def list_users():
    db = current_app.extensions.get("db")
    role_f = clean_str(request.args.get("role", ""), 30)
    filt = {"role": role_f} if role_f in ("job_seeker", "recruiter", "admin") else {}
    docs = list(db.users.find(filt, {"password_hash": 0}).sort("created_at", -1).limit(100))
    return ok({
        "items": [
            {
                "id": str(u["_id"]),
                "name": u.get("name", ""),
                "email": u.get("email", ""),
                "role": u.get("role", "job_seeker"),
                "status": u.get("status", "active"),
                "created_at": u["created_at"].isoformat() if u.get("created_at") else None,
            }
            for u in docs
        ]
    })


@admin_bp.patch("/users/<user_id>/status")
@require_role("admin")
@require_csrf
def update_user_status(user_id):
    db = current_app.extensions.get("db")
    uid = _oid(user_id)
    if not uid:
        return err("INVALID_ID", "Invalid user ID.", 400)
    if uid == g.current_user["_id"]:
        return err("VALIDATION_ERROR", "You cannot suspend your own admin account.", 400)

    body = request.get_json(silent=True) or {}
    new_status = clean_str(body.get("status", ""), 20)
    if new_status not in ("active", "suspended"):
        return err("VALIDATION_ERROR", "status must be active or suspended.", 400)

    res = db.users.update_one({"_id": uid}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc)}})
    if res.matched_count == 0:
        return err("NOT_FOUND", "User not found.", 404)
    if new_status == "suspended":
        db.sessions.update_many({"user_id": uid}, {"$set": {"revoked": True}})

    _audit(db, f"user_{new_status}", uid)
    return ok({"id": str(uid), "status": new_status})


@admin_bp.get("/jobs")
@require_role("admin")
def list_jobs_for_moderation():
    db = current_app.extensions.get("db")
    docs = list(db.jobs.find().sort("posted_at", -1).limit(100))
    return ok({
        "items": [
            {
                "id": str(j["_id"]),
                "title": j.get("title", ""),
                "company_name": j.get("company_name", ""),
                "source": j.get("source", "internal"),
                "industry": j.get("industry", "General"),
                "status": j.get("status", "active"),
            }
            for j in docs
        ]
    })


@admin_bp.patch("/jobs/<job_id>/moderation")
@require_role("admin")
@require_csrf
def moderate_job(job_id):
    db = current_app.extensions.get("db")
    jid = _oid(job_id)
    if not jid:
        return err("INVALID_ID", "Invalid job ID.", 400)
    body = request.get_json(silent=True) or {}
    new_status = clean_str(body.get("status", ""), 20)
    if new_status not in ("active", "closed", "moderated"):
        return err("VALIDATION_ERROR", "status must be active, closed, or moderated.", 400)
    res = db.jobs.update_one({"_id": jid}, {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc)}})
    if res.matched_count == 0:
        return err("NOT_FOUND", "Job not found.", 404)
    _audit(db, f"job_{new_status}", jid)
    return ok({"id": str(jid), "status": new_status})


# ---------------- Catalog Management (Roles, Resources, Questions) ----------------

@admin_bp.get("/catalog/roles")
@require_role("admin")
def admin_list_roles():
    db = current_app.extensions.get("db")
    docs = list(db.role_requirements.find({"active": True}).sort("role_name", 1))
    return ok({"items": [{k: v for k, v in d.items() if k != "_id"} for d in docs]})


@admin_bp.post("/catalog/roles")
@require_role("admin")
@require_csrf
def admin_upsert_role():
    db = current_app.extensions.get("db")
    body = request.get_json(silent=True) or {}
    role_name = clean_str(body.get("role_name", ""), 100)
    industry = clean_str(body.get("industry", "General"), 80) or "General"
    req_skills = clean_str_list(body.get("required_skills"), max_items=20, max_len=60)
    pref_skills = clean_str_list(body.get("preferred_skills"), max_items=20, max_len=60)
    if not role_name or not req_skills:
        return err("VALIDATION_ERROR", "role_name and required_skills are required.", 400)

    now = datetime.now(timezone.utc)
    db.role_requirements.update_one(
        {"role_key": role_name.lower()},
        {
            "$set": {
                "role_key": role_name.lower(),
                "role_name": role_name,
                "industry": industry,
                "required_skills": req_skills,
                "preferred_skills": pref_skills,
                "active": True,
                "updated_at": now,
            }
        },
        upsert=True,
    )
    _audit(db, "catalog_role_upsert", role_name.lower())
    return ok({"role_name": role_name, "industry": industry, "required_skills": req_skills}, status=201)


@admin_bp.post("/catalog/questions")
@require_role("admin")
@require_csrf
def admin_add_question():
    db = current_app.extensions.get("db")
    body = request.get_json(silent=True) or {}
    skill = clean_str(body.get("skill", ""), 80)
    difficulty = clean_str(body.get("difficulty", "medium"), 20).lower()
    q_format = clean_str(body.get("format", "conceptual"), 30).lower()
    question = clean_str(body.get("question", ""), 500)
    options = clean_str_list(body.get("options"), max_items=4, max_len=200)
    correct_index = body.get("correct_index")
    explanation = clean_str(body.get("explanation", ""), 500)

    if not skill or not question or len(options) != 4 or not isinstance(correct_index, int) or correct_index < 0 or correct_index > 3:
        return err("VALIDATION_ERROR", "skill, question, 4 options, and valid correct_index (0-3) are required.", 400)
    if difficulty not in ("easy", "medium", "hard"):
        return err("VALIDATION_ERROR", "difficulty must be easy, medium, or hard.", 400)

    qid = f"q-adm-{uuid.uuid4().hex[:8]}"
    db.questions.insert_one({
        "id": qid,
        "skill": skill,
        "skill_normalized": skill.lower(),
        "industry": clean_str(body.get("industry", "General"), 80),
        "difficulty": difficulty,
        "format": q_format,
        "question": question,
        "options": options,
        "correct_index": correct_index,
        "explanation": explanation,
        "reviewed": True,
        "active": True,
        "created_at": datetime.now(timezone.utc),
    })
    _audit(db, "catalog_question_add", qid, details={"skill": skill})
    return ok({"id": qid, "skill": skill, "difficulty": difficulty}, status=201)


@admin_bp.post("/catalog/resources")
@require_role("admin")
@require_csrf
def admin_add_resource():
    db = current_app.extensions.get("db")
    body = request.get_json(silent=True) or {}
    skill = clean_str(body.get("skill", ""), 80)
    title = clean_str(body.get("title", ""), 160)
    provider = clean_str(body.get("provider", ""), 100)
    url = clean_str(body.get("url", ""), 400)
    if not skill or not title or not url.startswith("https://"):
        return err("VALIDATION_ERROR", "skill, title, and https:// url are required.", 400)

    rid = f"res-adm-{uuid.uuid4().hex[:8]}"
    access_type = clean_str(body.get("access_type", "free"), 30)
    db.learning_resources.insert_one({
        "id": rid,
        "skill": skill,
        "skill_normalized": skill.lower(),
        "industry": clean_str(body.get("industry", "General"), 80),
        "title": title,
        "provider": provider or "Verified Provider",
        "url": url,
        "resource_type": clean_str(body.get("resource_type", "Course"), 40),
        "difficulty": clean_str(body.get("difficulty", "Beginner"), 30),
        "language": clean_str(body.get("language", "English"), 30),
        "duration_text": clean_str(body.get("duration_text", "Self-paced"), 40),
        "access_type": access_type,
        "is_free": access_type == "free",
        "link_verified": True,
        "verified_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "active": True,
        "created_at": datetime.now(timezone.utc),
    })
    _audit(db, "catalog_resource_add", rid, details={"skill": skill})
    return ok({"id": rid, "skill": skill, "title": title}, status=201)


@admin_bp.get("/audit")
@require_role("admin")
def list_audit_logs():
    db = current_app.extensions.get("db")
    docs = list(db.audit_logs.find().sort("created_at", -1).limit(50))
    return ok({
        "items": [
            {
                "id": str(d["_id"]),
                "role": d.get("role"),
                "operation": d.get("operation"),
                "target_id": d.get("target_id"),
                "outcome": d.get("outcome"),
                "details": d.get("details", {}),
                "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
            }
            for d in docs
        ]
    })
