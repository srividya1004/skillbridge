from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, request
from app.intelligence.career_dev import (
    analyze_skill_gaps,
    compute_company_industry_insights,
    ensure_career_dev_catalog,
    generate_personalized_roadmap,
    suggest_career_roles,
)
from app.intelligence.job_recommender import deduplicate_jobs, rank_jobs_for_candidate
from app.intelligence.taxonomy import SKILL_TAXONOMY
from app.security.csrf import require_csrf
from app.security.rbac import require_role
from app.security.sanitize import clean_str
from app.utils.responses import err, ok

skills_bp = Blueprint("skills", __name__, url_prefix="/api/v1/skills")
learning_bp = Blueprint("learning", __name__, url_prefix="/api/v1")
assessments_bp = Blueprint("assessments", __name__, url_prefix="/api/v1/assessments")

DIFF_ORDER = ["easy", "medium", "hard"]


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _get_assessment_evidence(db, user_id) -> dict[str, dict]:
    """Return latest completed assessment per skill for the given user."""
    docs = list(
        db.assessment_attempts.find({"owner_id": user_id, "status": "completed"}).sort("completed_at", -1)
    )
    evidence = {}
    for d in docs:
        sk = d.get("skill")
        # Never claim verified skill proficiency from insufficient (<5) question attempts
        if len(d.get("responses") or []) < 5:
            continue
        if sk and sk not in evidence:
            evidence[sk] = {
                "score_pct": d.get("score_pct", 0.0),
                "proficiency_label": d.get("proficiency_label", "Developing"),
                "completed_at": d["completed_at"].isoformat() if d.get("completed_at") else None,
            }
    return evidence


def _get_analysis_for_user(db, user_id, profile: dict, resume_id_raw: str = ""):
    if resume_id_raw:
        rid = _oid(resume_id_raw)
        if not rid or not db.resumes.find_one({"_id": rid, "owner_id": user_id}):
            return None, err("NOT_FOUND", "Selected resume not found.", 404)
        doc = db.resume_analyses.find_one({"resume_id": rid, "owner_id": user_id}, sort=[("created_at", -1)])
        return doc, None
    if profile.get("active_resume_id"):
        doc = db.resume_analyses.find_one(
            {"resume_id": profile["active_resume_id"], "owner_id": user_id},
            sort=[("created_at", -1)],
        )
        return doc, None
    return None, None


def _proficiency_label(score_pct: float, answered_count: int = 10) -> str:
    if answered_count < 5:
        return "Insufficient Evidence"
    if score_pct >= 80:
        return "Strong"
    if score_pct >= 60:
        return "Proficient"
    if score_pct >= 40:
        return "Foundational"
    return "Developing"


def _ensure_catalog(db):
    if db is not None and db.questions.count_documents({}) == 0:
        ensure_career_dev_catalog(db)


def _load_role_map(db) -> dict:
    _ensure_catalog(db)
    docs = list(db.role_requirements.find({"active": True}))
    return {
        d["role_name"]: {
            "industry": d.get("industry", "General"),
            "required_skills": d.get("required_skills", []),
            "preferred_skills": d.get("preferred_skills", []),
        }
        for d in docs
    }


def _load_questions(db, skill: str = "") -> list[dict]:
    _ensure_catalog(db)
    filt = {"reviewed": True, "active": True}
    if skill:
        filt["skill_normalized"] = skill.strip().lower()
    return list(db.questions.find(filt))


def _load_supported_assessment_skills(db) -> list[str]:
    _ensure_catalog(db)
    skills = db.questions.distinct("skill", {"reviewed": True, "active": True})
    return sorted(s for s in skills if s)


def _load_resources(db) -> list[dict]:
    _ensure_catalog(db)
    return list(db.learning_resources.find({"active": True}))


def _pick_next_question(
    skill_pool: list[dict], difficulty: str, asked_ids: set[str], prior_asked_ids: set[str] | None = None
) -> tuple[dict | None, bool]:
    """Pick unseen question from DB pool prioritizing ones never seen in prior attempts."""
    pool = [q for q in skill_pool if q["id"] not in asked_ids]
    if not pool:
        return None, False
    prior = prior_asked_ids or set()
    unseen_pool = [q for q in pool if q["id"] not in prior]
    used_revision = False
    active_pool = unseen_pool
    if not active_pool:
        active_pool = pool
        used_revision = True

    exact = [q for q in active_pool if q["difficulty"] == difficulty]
    if exact:
        return exact[0], used_revision
    idx = DIFF_ORDER.index(difficulty) if difficulty in DIFF_ORDER else 1
    active_pool.sort(key=lambda q: abs(DIFF_ORDER.index(q["difficulty"]) - idx))
    return active_pool[0], used_revision


def _public_question(q: dict) -> dict:
    """Return question payload without answer key or explanation."""
    return {
        "id": q["id"],
        "skill": q["skill"],
        "difficulty": q["difficulty"],
        "format": q.get("format", "conceptual"),
        "question": q["question"],
        "options": q["options"],
    }


# ---------------- Skill Gaps & Insights ----------------

@skills_bp.get("/catalog")
@require_role("job_seeker", "recruiter", "admin")
def get_catalog():
    db = current_app.extensions.get("db")
    role_map = _load_role_map(db)
    resources = _load_resources(db)
    supported_skills = _load_supported_assessment_skills(db)
    industries = sorted({t["industry"] for t in SKILL_TAXONOMY} | {v["industry"] for v in role_map.values()})
    all_skills = sorted({t["label"] for t in SKILL_TAXONOMY} | set(supported_skills) | {r["skill"] for r in resources if r.get("skill")})
    return ok({
        "roles": sorted(role_map.keys()),
        "role_details": role_map,
        "industries": industries,
        "skills": all_skills,
        "assessment_supported_skills": supported_skills,
    })


@skills_bp.post("/gaps")
@require_role("job_seeker")
@require_csrf
def create_skill_gap():
    db = current_app.extensions.get("db")
    body = request.get_json(silent=True) or {}
    target_role = clean_str(body.get("target_role", ""), 100)
    job_id_raw = clean_str(body.get("job_id", ""), 40)
    resume_id_raw = clean_str(body.get("resume_id", ""), 40)

    profile = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]}) or {}
    analysis_doc, err_resp = _get_analysis_for_user(db, g.current_user["_id"], profile, resume_id_raw)
    if err_resp:
        return err_resp

    job_doc = None
    if job_id_raw:
        jid = _oid(job_id_raw)
        if not jid:
            return err("INVALID_ID", "Invalid job ID.", 400)
        job_doc = db.jobs.find_one({"_id": jid, "status": "active"})
        if not job_doc:
            return err("NOT_FOUND", "Selected job not found.", 404)

    if not target_role and not job_doc:
        roles = [r for r in (profile.get("target_roles") or []) if r != "Other"]
        target_role = roles[0] if roles else (profile.get("other_role") or "Backend Python Developer")

    evidence = _get_assessment_evidence(db, g.current_user["_id"])
    role_map = _load_role_map(db)
    report = analyze_skill_gaps(profile, analysis_doc, evidence, role_name=target_role, job_doc=job_doc, role_requirements_map=role_map)

    now = datetime.now(timezone.utc)
    doc = {
        "owner_id": g.current_user["_id"],
        "target_role": target_role,
        "job_id": job_doc["_id"] if job_doc else None,
        "resume_id": analysis_doc["resume_id"] if analysis_doc else None,
        "report": report,
        "created_at": now,
    }
    res = db.skill_gap_reports.insert_one(doc)
    return ok({"id": str(res.inserted_id), **report}, status=201)


@skills_bp.get("/gaps/history")
@require_role("job_seeker")
def list_gap_history():
    db = current_app.extensions.get("db")
    docs = list(db.skill_gap_reports.find({"owner_id": g.current_user["_id"]}).sort("created_at", -1).limit(15))
    items = []
    for d in docs:
        items.append({
            "id": str(d["_id"]),
            "target_role": d.get("target_role", ""),
            "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
            **d.get("report", {}),
        })
    return ok({"items": items})


@skills_bp.get("/insights")
@require_role("job_seeker", "recruiter", "admin")
def get_insights():
    db = current_app.extensions.get("db")
    industry = clean_str(request.args.get("industry", ""), 80)
    company = clean_str(request.args.get("company", ""), 80)
    now = datetime.now(timezone.utc)
    active_jobs = list(
        db.jobs.find({
            "status": "active",
            "$or": [{"expires_at": None}, {"expires_at": {"$gt": now}}, {"expires_at": {"$exists": False}}],
        }).limit(400)
    )
    insights = compute_company_industry_insights(active_jobs, industry=industry, company=company)
    return ok(insights)


# ---------------- Roadmaps & Learning Hub ----------------

def _merge_roadmap_progress(db, user_id, milestones: list[dict]) -> list[dict]:
    prog_docs = list(db.learning_progress.find({"owner_id": user_id}))
    prog_map = {p["item_key"]: p.get("status", "not_started") for p in prog_docs}
    merged = []
    for m in milestones:
        st = prog_map.get(m["milestone_key"], m.get("status", "not_started"))
        merged.append({**m, "status": st})
    return merged


@learning_bp.post("/roadmaps")
@require_role("job_seeker")
@require_csrf
def create_roadmap():
    db = current_app.extensions.get("db")
    body = request.get_json(silent=True) or {}
    target_role = clean_str(body.get("target_role", ""), 100)
    resume_id_raw = clean_str(body.get("resume_id", ""), 40)

    profile = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]}) or {}
    analysis_doc, err_resp = _get_analysis_for_user(db, g.current_user["_id"], profile, resume_id_raw)
    if err_resp:
        return err_resp

    if not target_role:
        roles = [r for r in (profile.get("target_roles") or []) if r != "Other"]
        target_role = roles[0] if roles else (profile.get("other_role") or "Backend Python Developer")

    evidence = _get_assessment_evidence(db, g.current_user["_id"])
    role_map = _load_role_map(db)
    gap = analyze_skill_gaps(profile, analysis_doc, evidence, role_name=target_role, role_requirements_map=role_map)

    # Preserve already-completed milestones from learning_progress
    prog_docs = list(db.learning_progress.find({"owner_id": g.current_user["_id"], "status": "completed"}))
    completed_skills = set()
    for p in prog_docs:
        key = p.get("item_key", "")
        if key.startswith("skill:"):
            slug = key[6:].replace("-", " ")
            for t in SKILL_TAXONOMY:
                if t["label"].lower() == slug or t["slug"].replace("-", " ") == slug:
                    completed_skills.add(t["label"])

    milestones = generate_personalized_roadmap(target_role, gap, completed_skills)
    milestones = _merge_roadmap_progress(db, g.current_user["_id"], milestones)

    now = datetime.now(timezone.utc)
    role_key = target_role.strip().lower()
    existing = db.roadmaps.find_one({"owner_id": g.current_user["_id"], "role_key": role_key})
    doc = {
        "owner_id": g.current_user["_id"],
        "role_key": role_key,
        "target_role": target_role,
        "industry": gap.get("industry", "General"),
        "readiness_score": gap.get("readiness_score"),
        "milestones": milestones,
        "created_at": now,
    }
    if existing:
        db.roadmaps.update_one({"_id": existing["_id"]}, {"$set": doc})
        rm_id = str(existing["_id"])
    else:
        res = db.roadmaps.insert_one(doc)
        rm_id = str(res.inserted_id)
    return ok({
        "id": rm_id,
        "target_role": target_role,
        "industry": doc["industry"],
        "readiness_score": doc["readiness_score"],
        "milestones": milestones,
        "completed_count": sum(1 for m in milestones if m["status"] == "completed"),
        "total_count": len(milestones),
        "created_at": now.isoformat(),
    }, status=201)


@learning_bp.get("/roadmaps")
@require_role("job_seeker")
def get_roadmaps():
    db = current_app.extensions.get("db")
    profile = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]}) or {}
    analysis_doc, _ = _get_analysis_for_user(db, g.current_user["_id"], profile, "")
    role_map = _load_role_map(db)
    suggested_roles = suggest_career_roles(profile, analysis_doc, role_requirements_map=role_map)

    docs = list(db.roadmaps.find({"owner_id": g.current_user["_id"]}).sort("created_at", -1).limit(15))
    items = []
    for d in docs:
        merged = _merge_roadmap_progress(db, g.current_user["_id"], d.get("milestones", []))
        done = sum(1 for m in merged if m["status"] == "completed")
        items.append({
            "id": str(d["_id"]),
            "target_role": d.get("target_role", ""),
            "industry": d.get("industry", "General"),
            "readiness_score": d.get("readiness_score"),
            "milestones": merged,
            "completed_count": done,
            "total_count": len(merged),
            "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
        })
    return ok({"latest": items[0] if items else None, "history": items, "suggested_roles": suggested_roles})


@learning_bp.delete("/roadmaps/<roadmap_id>")
@require_role("job_seeker")
@require_csrf
def delete_roadmap(roadmap_id):
    db = current_app.extensions.get("db")
    rid = _oid(roadmap_id)
    if not rid:
        return err("INVALID_ID", "Invalid roadmap ID.", 400)
    res = db.roadmaps.delete_one({"_id": rid, "owner_id": g.current_user["_id"]})
    if res.deleted_count == 0:
        return err("NOT_FOUND", "Roadmap not found.", 404)
    return ok({"deleted": True})


@learning_bp.get("/learning/resources")
@require_role("job_seeker")
def list_learning_resources():
    db = current_app.extensions.get("db")
    skill = clean_str(request.args.get("skill", ""), 80).lower()
    language = clean_str(request.args.get("language", ""), 40).lower()
    resource_type = clean_str(request.args.get("resource_type", ""), 50).lower()
    difficulty = clean_str(request.args.get("difficulty", ""), 40).lower()
    provider = clean_str(request.args.get("provider", ""), 60).lower()
    access_type = clean_str(request.args.get("access_type", ""), 40).lower()
    free_only = request.args.get("free_only") == "1"
    recommended_only = request.args.get("recommended") == "1"

    prog_docs = list(db.learning_progress.find({"owner_id": g.current_user["_id"]}))
    prog_map = {p["item_key"]: p.get("status", "not_started") for p in prog_docs}

    # Gather personalized priority skills from latest roadmap, latest gap report, and low assessments
    priority_skills = set()
    latest_rm = db.roadmaps.find_one({"owner_id": g.current_user["_id"]}, sort=[("created_at", -1)])
    if latest_rm:
        for m in latest_rm.get("milestones", []):
            if prog_map.get(m.get("milestone_key"), m.get("status")) != "completed":
                priority_skills.add(m["skill"].lower())
    latest_gap = db.skill_gap_reports.find_one({"owner_id": g.current_user["_id"]}, sort=[("created_at", -1)])
    if latest_gap:
        rep = latest_gap.get("report", {})
        for m in rep.get("missing_required", []) + rep.get("needs_improvement", []):
            priority_skills.add(m["skill"].lower())
    for sk, ev in _get_assessment_evidence(db, g.current_user["_id"]).items():
        if ev.get("score_pct", 100) < 60:
            priority_skills.add(sk.lower())

    all_resources = _load_resources(db)
    items = []
    for r in all_resources:
        r_clean = {k: v for k, v in r.items() if k != "_id"}
        if skill and skill not in r_clean["skill"].lower() and skill not in r_clean["title"].lower() and skill not in r_clean.get("industry", "").lower():
            continue
        if language and r_clean.get("language", "English").lower() != language:
            continue
        if resource_type and r_clean.get("resource_type", "").lower() != resource_type:
            continue
        if difficulty and r_clean.get("difficulty", "").lower() != difficulty:
            continue
        if provider and provider not in r_clean.get("provider", "").lower():
            continue
        if access_type and access_type != "all" and r_clean.get("access_type", "free").lower() != access_type:
            continue
        if free_only and r_clean.get("access_type", "free") != "free" and not r_clean.get("is_free", False):
            continue
        is_rec = r_clean["skill"].lower() in priority_skills
        if recommended_only and priority_skills and not is_rec:
            continue
        key = f"resource:{r_clean['id']}"
        items.append({**r_clean, "item_key": key, "user_status": prog_map.get(key, "not_started"), "is_recommended": is_rec})

    # Prioritize recommended + completely free first
    items.sort(key=lambda x: (0 if x["is_recommended"] else 1, 0 if x.get("access_type") == "free" else 1, x["skill"], x["title"]))
    return ok({
        "items": items,
        "filters": {
            "languages": sorted({r.get("language", "English") for r in all_resources}),
            "resource_types": sorted({r.get("resource_type", "") for r in all_resources}),
            "difficulties": sorted({r.get("difficulty", "") for r in all_resources}),
            "providers": sorted({r.get("provider", "") for r in all_resources}),
        },
    })


@learning_bp.post("/learning/resources/<resource_id>/report")
@require_role("job_seeker")
@require_csrf
def report_broken_resource(resource_id):
    db = current_app.extensions.get("db")
    rid = clean_str(resource_id, 60)
    res_obj = db.learning_resources.find_one({"id": rid, "active": True})
    if not res_obj:
        return err("NOT_FOUND", "Learning resource not found.", 404)
    body = request.get_json(silent=True) or {}
    reason = clean_str(body.get("reason", "Link unavailable or outdated"), 200)
    now = datetime.now(timezone.utc)
    db.resource_link_reports.insert_one({
        "resource_id": rid,
        "url": res_obj["url"],
        "reporter_id": g.current_user["_id"],
        "reason": reason,
        "created_at": now,
    })
    return ok({"reported": True, "resource_id": rid, "message": "Thank you. This link has been flagged for verification."})


@learning_bp.get("/learning/progress")
@require_role("job_seeker")
def get_learning_progress():
    db = current_app.extensions.get("db")
    docs = list(db.learning_progress.find({"owner_id": g.current_user["_id"]}).sort("updated_at", -1))
    items = [
        {
            "item_key": d["item_key"],
            "status": d.get("status", "not_started"),
            "updated_at": d["updated_at"].isoformat() if d.get("updated_at") else None,
        }
        for d in docs
    ]
    return ok({"items": items})


@learning_bp.patch("/learning/progress/<path:item_key>")
@require_role("job_seeker")
@require_csrf
def update_learning_progress(item_key):
    db = current_app.extensions.get("db")
    clean_key = clean_str(item_key, 100)
    if not clean_key or not (clean_key.startswith("skill:") or clean_key.startswith("resource:")):
        return err("VALIDATION_ERROR", "Invalid learning progress item key.", 400)

    body = request.get_json(silent=True) or {}
    status_val = clean_str(body.get("status", ""), 30)
    if status_val not in ("not_started", "in_progress", "completed"):
        return err("VALIDATION_ERROR", "Status must be not_started, in_progress, or completed.", 400)

    now = datetime.now(timezone.utc)
    db.learning_progress.update_one(
        {"owner_id": g.current_user["_id"], "item_key": clean_key},
        {"$set": {"status": status_val, "updated_at": now}},
        upsert=True,
    )
    return ok({"item_key": clean_key, "status": status_val, "updated_at": now.isoformat()})


# ---------------- Adaptive Skill Assessments ----------------

@assessments_bp.post("/start")
@require_role("job_seeker")
@require_csrf
def start_assessment():
    db = current_app.extensions.get("db")
    body = request.get_json(silent=True) or {}
    skill = clean_str(body.get("skill", ""), 80)
    supported = _load_supported_assessment_skills(db)
    matched_skill = next((s for s in supported if s.lower() == skill.lower()), None)
    if not matched_skill:
        # Provide relevant learning resources for skills awaiting assessment coverage
        all_res = _load_resources(db)
        rel_res = [
            {"id": r["id"], "title": r["title"], "provider": r["provider"], "url": r["url"], "access_type": r.get("access_type", "free")}
            for r in all_res
            if skill and (skill.lower() in r["skill"].lower() or skill.lower() in r["title"].lower())
        ][:4]
        return err(
            "ASSESSMENT_UNAVAILABLE",
            f"Validated assessment questions are not yet available for '{skill or 'selected skill'}'. You can study this skill in the Learning Hub meanwhile.",
            404,
            details={"supported_skills": supported, "suggested_resources": rel_res},
        )

    # Collect prior asked question IDs for this skill to avoid repeating across consecutive attempts
    prior_docs = list(
        db.assessment_attempts.find({"owner_id": g.current_user["_id"], "skill": matched_skill}, {"asked_ids": 1})
        .sort("created_at", -1)
        .limit(10)
    )
    prior_asked_ids = set()
    for pd in prior_docs:
        prior_asked_ids.update(pd.get("asked_ids") or [])

    skill_bank = _load_questions(db, matched_skill)
    total_q = min(10, len(skill_bank))
    first_q, used_revision = _pick_next_question(skill_bank, "medium", set(), prior_asked_ids)
    if not first_q:
        return err("ASSESSMENT_UNAVAILABLE", "No validated questions available for this skill.", 404)

    now = datetime.now(timezone.utc)
    doc = {
        "owner_id": g.current_user["_id"],
        "skill": matched_skill,
        "status": "in_progress",
        "total_questions": total_q,
        "current_difficulty": first_q["difficulty"],
        "current_question_id": first_q["id"],
        "asked_ids": [first_q["id"]],
        "prior_asked_ids": list(prior_asked_ids),
        "revision_mode": used_revision,
        "responses": [],
        "difficulty_trajectory": [first_q["difficulty"]],
        "score_pct": None,
        "proficiency_label": None,
        "created_at": now,
        "completed_at": None,
    }
    res = db.assessment_attempts.insert_one(doc)
    return ok({
        "attempt_id": str(res.inserted_id),
        "skill": matched_skill,
        "question_number": 1,
        "total_questions": total_q,
        "current_difficulty": first_q["difficulty"],
        "revision_mode": used_revision,
        "question": _public_question(first_q),
    }, status=201)


@assessments_bp.post("/<attempt_id>/answer")
@require_role("job_seeker")
@require_csrf
def submit_assessment_answer(attempt_id):
    db = current_app.extensions.get("db")
    aid = _oid(attempt_id)
    if not aid:
        return err("INVALID_ID", "Invalid assessment attempt ID.", 400)

    attempt = db.assessment_attempts.find_one({"_id": aid, "owner_id": g.current_user["_id"]})
    if not attempt:
        return err("NOT_FOUND", "Assessment attempt not found.", 404)
    if attempt.get("status") == "completed":
        return err("CONFLICT", "This assessment is already completed.", 409)

    body = request.get_json(silent=True) or {}
    sel = body.get("selected_index")
    if not isinstance(sel, int) or sel < 0 or sel > 3:
        return err("VALIDATION_ERROR", "Please select a valid answer option.", 400)

    cur_qid = attempt.get("current_question_id")
    q_obj = db.questions.find_one({"id": cur_qid, "active": True})
    if not q_obj:
        return err("SERVER_ERROR", "Question reference missing.", 500)

    is_correct = sel == q_obj["correct_index"]
    responses = list(attempt.get("responses", []))
    responses.append({
        "question_id": q_obj["id"],
        "question": q_obj["question"],
        "options": q_obj["options"],
        "difficulty": q_obj["difficulty"],
        "selected_index": sel,
        "correct_index": q_obj["correct_index"],
        "is_correct": is_correct,
        "explanation": q_obj["explanation"],
    })

    # Adapt difficulty: correct -> step up; incorrect -> step down
    cur_diff = attempt.get("current_difficulty", "medium")
    d_idx = DIFF_ORDER.index(cur_diff) if cur_diff in DIFF_ORDER else 1
    next_diff = DIFF_ORDER[min(2, d_idx + 1)] if is_correct else DIFF_ORDER[max(0, d_idx - 1)]

    asked_ids = list(attempt.get("asked_ids", []))
    total_q = attempt.get("total_questions", 5)

    if len(responses) >= total_q:
        correct_count = sum(1 for r in responses if r["is_correct"])
        score_pct = round((correct_count / len(responses)) * 100.0, 1)
        prof = _proficiency_label(score_pct, len(responses))
        now = datetime.now(timezone.utc)
        db.assessment_attempts.update_one(
            {"_id": aid, "owner_id": g.current_user["_id"]},
            {
                "$set": {
                    "status": "completed",
                    "responses": responses,
                    "current_question_id": None,
                    "score_pct": score_pct,
                    "proficiency_label": prof,
                    "completed_at": now,
                }
            },
        )
        return ok({
            "completed": True,
            "attempt_id": str(aid),
            "last_feedback": {
                "is_correct": is_correct,
                "correct_index": q_obj["correct_index"],
                "explanation": q_obj["explanation"],
            },
            "score_pct": score_pct,
            "proficiency_label": prof,
            "correct_count": correct_count,
            "total_questions": len(responses),
        })

    prior_asked_ids = set(attempt.get("prior_asked_ids") or [])
    skill_bank = _load_questions(db, attempt["skill"])
    next_q, used_revision = _pick_next_question(skill_bank, next_diff, set(asked_ids), prior_asked_ids)
    if not next_q:
        # Exhausted unique questions early -> complete cleanly
        correct_count = sum(1 for r in responses if r["is_correct"])
        score_pct = round((correct_count / len(responses)) * 100.0, 1)
        prof = _proficiency_label(score_pct, len(responses))
        now = datetime.now(timezone.utc)
        db.assessment_attempts.update_one(
            {"_id": aid, "owner_id": g.current_user["_id"]},
            {"$set": {"status": "completed", "responses": responses, "current_question_id": None, "score_pct": score_pct, "proficiency_label": prof, "completed_at": now}},
        )
        return ok({
            "completed": True,
            "attempt_id": str(aid),
            "last_feedback": {"is_correct": is_correct, "correct_index": q_obj["correct_index"], "explanation": q_obj["explanation"]},
            "score_pct": score_pct,
            "proficiency_label": prof,
            "correct_count": correct_count,
            "total_questions": len(responses),
        })

    asked_ids.append(next_q["id"])
    traj = list(attempt.get("difficulty_trajectory", []))
    traj.append(next_q["difficulty"])
    rev_mode = bool(attempt.get("revision_mode")) or used_revision
    db.assessment_attempts.update_one(
        {"_id": aid, "owner_id": g.current_user["_id"]},
        {
            "$set": {
                "responses": responses,
                "current_difficulty": next_q["difficulty"],
                "current_question_id": next_q["id"],
                "asked_ids": asked_ids,
                "difficulty_trajectory": traj,
                "revision_mode": rev_mode,
            }
        },
    )
    return ok({
        "completed": False,
        "attempt_id": str(aid),
        "last_feedback": {
            "is_correct": is_correct,
            "correct_index": q_obj["correct_index"],
            "explanation": q_obj["explanation"],
        },
        "question_number": len(responses) + 1,
        "total_questions": total_q,
        "current_difficulty": next_q["difficulty"],
        "revision_mode": rev_mode,
        "question": _public_question(next_q),
    })


@assessments_bp.get("/<attempt_id>/result")
@require_role("job_seeker")
def get_assessment_result(attempt_id):
    db = current_app.extensions.get("db")
    aid = _oid(attempt_id)
    if not aid:
        return err("INVALID_ID", "Invalid assessment attempt ID.", 400)
    doc = db.assessment_attempts.find_one({"_id": aid, "owner_id": g.current_user["_id"]})
    if not doc:
        return err("NOT_FOUND", "Assessment attempt not found.", 404)

    return ok({
        "id": str(doc["_id"]),
        "skill": doc.get("skill"),
        "status": doc.get("status"),
        "score_pct": doc.get("score_pct"),
        "proficiency_label": doc.get("proficiency_label"),
        "difficulty_trajectory": doc.get("difficulty_trajectory", []),
        "responses": doc.get("responses", []),
        "note": "Assessment score estimates proficiency on our validated question bank; it is not a formal certification.",
        "created_at": doc["created_at"].isoformat() if doc.get("created_at") else None,
        "completed_at": doc["completed_at"].isoformat() if doc.get("completed_at") else None,
    })


@assessments_bp.get("/history")
@require_role("job_seeker")
def list_assessment_history():
    db = current_app.extensions.get("db")
    docs = list(db.assessment_attempts.find({"owner_id": g.current_user["_id"]}).sort("created_at", -1).limit(25))
    items = [
        {
            "id": str(d["_id"]),
            "skill": d.get("skill"),
            "status": d.get("status"),
            "score_pct": d.get("score_pct"),
            "proficiency_label": d.get("proficiency_label"),
            "total_questions": d.get("total_questions"),
            "answered_count": len(d.get("responses", [])),
            "difficulty_trajectory": d.get("difficulty_trajectory", []),
            "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
            "completed_at": d["completed_at"].isoformat() if d.get("completed_at") else None,
        }
        for d in docs
    ]
    return ok({
        "items": items,
        "skill_evidence": _get_assessment_evidence(db, g.current_user["_id"]),
        "supported_skills": _load_supported_assessment_skills(db),
    })


@learning_bp.get("/users/me/dashboard")
@require_role("job_seeker")
def get_seeker_dashboard():
    """Real-time aggregated seeker overview across ATS, Skill Gaps, Roadmaps, Learning Hub, Assessments, and Jobs."""
    db = current_app.extensions.get("db")
    uid = g.current_user["_id"]
    profile = db.job_seeker_profiles.find_one({"user_id": uid}) or {}
    analysis_doc, _ = _get_analysis_for_user(db, uid, profile, "")

    # 1. Resumes & ATS evaluations
    resume_count = db.resumes.count_documents({"owner_id": uid})
    ats_docs = list(
        db.ats_evaluations.find(
            {"owner_id": uid},
            {"total_score": 1, "overall_score": 1, "mode": 1, "target_role": 1, "rubric_version": 1, "resume_name": 1, "created_at": 1},
        )
        .sort("created_at", -1)
        .limit(12)
    )

    def _ats_score(d):
        if not d:
            return None
        val = d.get("total_score")
        if val is None:
            val = d.get("overall_score")
        return round(float(val), 2) if isinstance(val, (int, float)) else None

    valid_ats_docs = [d for d in ats_docs if _ats_score(d) is not None]
    latest_ats = valid_ats_docs[0] if valid_ats_docs else None
    # Plot only comparable historical scores matching latest_ats mode, target_role, and rubric_version
    comparable_docs = []
    if latest_ats:
        l_mode = latest_ats.get("mode", "general")
        l_role = latest_ats.get("target_role", "")
        l_rubric = latest_ats.get("rubric_version", "1.1.0")
        comparable_docs = [
            d for d in valid_ats_docs
            if d.get("mode", "general") == l_mode
            and d.get("target_role", "") == l_role
            and d.get("rubric_version", "1.1.0") == l_rubric
        ][:6]
    ats_trend = [
        {
            "id": str(d["_id"]),
            "mode": d.get("mode", "general"),
            "resume_name": d.get("resume_name", ""),
            "rubric_version": d.get("rubric_version", "1.1.0"),
            "score": _ats_score(d),
            "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
        }
        for d in reversed(comparable_docs)
    ]

    # 2. Skill Gap & Readiness
    latest_gap = db.skill_gap_reports.find_one({"owner_id": uid}, sort=[("created_at", -1)])
    gap_summary = None
    if latest_gap:
        rep = latest_gap.get("report", {})
        gap_summary = {
            "target_label": rep.get("target_label"),
            "readiness_score": rep.get("readiness_score"),
            "matching_count": len(rep.get("matching_skills", [])),
            "missing_count": len(rep.get("missing_required", [])) + len(rep.get("missing_preferred", [])),
        }

    # 3. Roadmaps & Learning Progress
    roadmaps = list(db.roadmaps.find({"owner_id": uid}).sort("created_at", -1).limit(5))
    active_rm = None
    if roadmaps:
        d = roadmaps[0]
        merged = _merge_roadmap_progress(db, uid, d.get("milestones", []))
        done = sum(1 for m in merged if m["status"] == "completed")
        active_rm = {
            "id": str(d["_id"]),
            "target_role": d.get("target_role"),
            "completed_count": done,
            "total_count": len(merged),
        }
    prog_rows = list(db.learning_progress.find({"owner_id": uid}, {"status": 1}))
    prog_completed = sum(1 for r in prog_rows if r.get("status") == "completed")
    prog_in_progress = sum(1 for r in prog_rows if r.get("status") == "in_progress")

    # 4. Assessments
    assess_evidence = _get_assessment_evidence(db, uid)
    assess_count = db.assessment_attempts.count_documents({"owner_id": uid, "status": "completed"})

    # 5. Saved Jobs & Top 3 Recommendations
    saved_count = db.saved_jobs.count_documents({"user_id": uid})
    now = datetime.now(timezone.utc)
    active_jobs = list(
        db.jobs.find(
            {
                "status": "active",
                "$or": [{"expires_at": None}, {"expires_at": {"$gt": now}}, {"expires_at": {"$exists": False}}],
            },
            {
                "source": 1, "external_id": 1, "title": 1, "company_name": 1, "location": 1,
                "work_mode": 1, "industry": 1, "description": 1, "required_skills": 1,
                "experience_level": 1, "min_years": 1, "education_requirement": 1, "posted_at": 1,
            },
        )
        .sort([("updated_at", -1), ("posted_at", -1), ("_id", -1)])
        .limit(150)
    )
    job_dicts = [
        {
            "id": str(j["_id"]),
            "source": j.get("source", "internal"),
            "external_id": j.get("external_id", ""),
            "title": j.get("title", ""),
            "company_name": j.get("company_name", ""),
            "location": j.get("location", ""),
            "work_mode": j.get("work_mode", ""),
            "industry": j.get("industry", "General"),
            "description": j.get("description", ""),
            "required_skills": j.get("required_skills", []),
            "experience_level": j.get("experience_level", ""),
            "min_years": j.get("min_years"),
            "education_requirement": j.get("education_requirement", ""),
            "posted_at": j.get("posted_at").isoformat() if isinstance(j.get("posted_at"), datetime) else j.get("posted_at"),
        }
        for j in active_jobs
    ]
    top_jobs = []
    if job_dicts:
        ranked = rank_jobs_for_candidate(deduplicate_jobs(job_dicts), profile, analysis_doc)[:3]
        top_jobs = [
            {"id": j["id"], "title": j["title"], "company_name": j["company_name"], "location": j["location"], "match_score": j.get("match_score")}
            for j in ranked
        ]

    # 6. Real Recent Activity Feed
    activity = []
    if latest_ats:
        latest_ats_score = _ats_score(latest_ats)
        if latest_ats_score is not None:
            activity.append({"type": "ats", "label": f"ATS check scored {latest_ats_score}%", "at": latest_ats["created_at"].isoformat() if latest_ats.get("created_at") else None})
    if latest_gap:
        activity.append({"type": "gap", "label": f"Skill gap check for {latest_gap.get('target_role') or 'role'}", "at": latest_gap["created_at"].isoformat() if latest_gap.get("created_at") else None})
    if roadmaps:
        activity.append({"type": "roadmap", "label": f"Roadmap updated for {roadmaps[0].get('target_role')}", "at": roadmaps[0]["created_at"].isoformat() if roadmaps[0].get("created_at") else None})
    latest_assess = db.assessment_attempts.find_one(
        {"owner_id": uid, "status": "completed"},
        {"skill": 1, "score_pct": 1, "completed_at": 1},
        sort=[("completed_at", -1)],
    )
    if latest_assess:
        activity.append({"type": "assessment", "label": f"Completed {latest_assess.get('skill')} assessment ({latest_assess.get('score_pct')}%)", "at": latest_assess["completed_at"].isoformat() if latest_assess.get("completed_at") else None})
    activity.sort(key=lambda x: x.get("at") or "", reverse=True)

    return ok({
        "onboarding_completed": bool(profile.get("onboarding_completed", False)),
        "visibility": bool(profile.get("visibility", False)),
        "skills_count": len(profile.get("skills") or []),
        "resume_count": resume_count,
        "latest_ats": {
            "score": _ats_score(latest_ats),
            "mode": latest_ats.get("mode", "general"),
            "resume_name": latest_ats.get("resume_name", ""),
            "rubric_version": latest_ats.get("rubric_version", "1.1.0"),
            "created_at": latest_ats["created_at"].isoformat() if latest_ats.get("created_at") else None,
        } if latest_ats else None,
        "ats_trend": ats_trend,
        "gap_summary": gap_summary,
        "active_roadmap": active_rm,
        "roadmaps_count": len(roadmaps),
        "learning_counts": {"completed": prog_completed, "in_progress": prog_in_progress},
        "assessments": {"completed_count": assess_count, "verified_skills": assess_evidence},
        "saved_jobs_count": saved_count,
        "recommended_jobs": top_jobs,
        "recent_activity": activity[:6],
    })
