import re
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, request
from pymongo.errors import DuplicateKeyError
from app.intelligence.job_recommender import RECOMMENDER_VERSION, deduplicate_jobs, rank_jobs_for_candidate
from app.security.csrf import require_csrf
from app.security.rate_limit import _limiter
from app.security.rbac import require_role
from app.security.sanitize import clean_str
from app.services.job_providers import fetch_jooble_india_jobs, get_jooble_status
from app.utils.responses import err, ok

jobs_bp = Blueprint("jobs", __name__, url_prefix="/api/v1/jobs")

LOC_ALIASES = {
    "bengaluru": ("bengaluru", "bangalore"),
    "bangalore": ("bengaluru", "bangalore"),
    "mumbai": ("mumbai", "bombay", "navi mumbai", "thane"),
    "delhi": ("delhi", "new delhi", "ncr", "gurgaon", "gurugram", "noida"),
    "chennai": ("chennai", "madras"),
    "kolkata": ("kolkata", "calcutta"),
    "hyderabad": ("hyderabad", "secunderabad"),
}

ROLE_SYNONYMS = {
    "digital marketing": ["digital marketing", "seo", "sem", "performance marketing", "social media marketing", "growth marketing"],
    "human resources": ["human resources", "talent acquisition", "recruiter", "recruitment", "hris", "hr executive", "hr manager", "hr generalist", "hr coordinator", "hr operations", "hr business partner", "people operations"],
    "software engineer": ["software engineer", "software developer", "sde", "full stack", "backend developer", "frontend developer"],
    "python developer": ["python developer", "python engineer", "python", "django", "flask", "fastapi"],
    "finance": ["finance", "financial", "accounting", "accountant", "auditing", "tally", "gst", "taxation"],
}

STOP_TOKENS = {"in", "at", "for", "and", "or", "the", "of", "with", "to"}


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _serialize_job(doc, saved_ids=None):
    jid = str(doc["_id"])
    posted = doc.get("posted_at")
    updated = doc.get("updated_at")
    expires = doc.get("expires_at")
    return {
        "id": jid,
        "source": doc.get("source", "internal"),
        "external_id": doc.get("external_id", ""),
        "source_url": doc.get("source_url", ""),
        "title": doc.get("title", ""),
        "company_name": doc.get("company_name", ""),
        "location": doc.get("location", ""),
        "work_mode": doc.get("work_mode", ""),
        "job_type": doc.get("job_type", ""),
        "industry": doc.get("industry", "General"),
        "description": doc.get("description", ""),
        "is_partial_snippet": bool(doc.get("is_partial_snippet", False)),
        "required_skills": doc.get("required_skills", []),
        "preferred_skills": doc.get("preferred_skills", []),
        "experience_level": doc.get("experience_level", ""),
        "min_years": doc.get("min_years"),
        "education_requirement": doc.get("education_requirement", ""),
        "salary_text": doc.get("salary_text", ""),
        "status": doc.get("status", "active"),
        "is_saved": jid in (saved_ids or set()),
        "posted_at": posted.isoformat() if isinstance(posted, datetime) else posted,
        "updated_at": updated.isoformat() if isinstance(updated, datetime) else updated,
        "expires_at": expires.isoformat() if isinstance(expires, datetime) else expires,
    }


def _upsert_external_jobs(db, ext_jobs: list[dict]):
    for job in ext_jobs:
        try:
            db.jobs.update_one(
                {"source": job["source"], "external_id": job["external_id"]},
                {"$set": job},
                upsert=True,
            )
        except DuplicateKeyError:
            pass


def _matches_query(job: dict, q: str) -> tuple[bool, bool]:
    """Return (strict_match, related_match) for query string q."""
    if not q:
        return True, True
    ql = q.strip().lower()
    title_company = f"{job.get('title', '')} {job.get('company_name', '')}".lower()
    full_blob = " ".join([
        job.get("title") or "",
        job.get("company_name") or "",
        job.get("description") or "",
        job.get("industry") or "",
        " ".join(job.get("required_skills") or []),
    ]).lower()

    # 1. For known domain roles, require synonym match in title/company/skills (avoid description boilerplate false positives)
    title_role_blob = " ".join([
        job.get("title") or "",
        job.get("company_name") or "",
        " ".join(job.get("required_skills") or []),
    ]).lower()
    if ql in ROLE_SYNONYMS:
        syns = ROLE_SYNONYMS[ql]
        if any(syn in title_role_blob for syn in syns):
            return True, True
        return False, False

    # 2. Exact phrase match in title/company/description/skills
    if ql in full_blob:
        return True, True

    # 3. For general multi-word queries, require ALL significant tokens in full_blob for strict match
    tokens = [t for t in re.findall(r"[a-z0-9+#.]+", ql) if t not in STOP_TOKENS and len(t) >= 2]
    if not tokens:
        return True, True
    if all(tok in full_blob for tok in tokens):
        return True, True
    # Related match: at least half the tokens appear in the job title
    title_hits = sum(1 for tok in tokens if tok in title_company)
    if len(tokens) > 1 and title_hits >= max(1, len(tokens) - 1):
        return False, True
    return False, False


def _matches_location(job: dict, location: str) -> bool:
    if not location:
        return True
    ll = location.strip().lower()
    if ll == "india":
        return True
    job_loc = (job.get("location") or "").lower()
    terms = LOC_ALIASES.get(ll, (ll,))
    return any(t in job_loc for t in terms)


def _format_label(val: str) -> str:
    return val.replace("_", "-").capitalize() if val else ""


def _evaluate_filters(job: dict, q: str, location: str, work_mode: str, job_type: str, industry: str):
    """Evaluate exact match vs alternative with explicit plain-English mismatch reasons."""
    strict_q, related_q = _matches_query(job, q)
    if not strict_q and not related_q:
        return False, False, []

    mismatches = []
    if not strict_q and related_q:
        mismatches.append("Related role")

    if location and not _matches_location(job, location):
        mismatches.append(f"Different location ({job.get('location') or 'Location not specified'})")

    if work_mode:
        jm = (job.get("work_mode") or "").lower()
        if not jm:
            mismatches.append(f"Work mode not specified (requested {work_mode})")
        elif jm != work_mode.lower():
            mismatches.append(f"{_format_label(jm)} instead of {work_mode}")

    if job_type:
        jt = (job.get("job_type") or "").lower()
        if not jt:
            mismatches.append(f"Employment type not specified (requested {job_type.replace('_', ' ')})")
        elif jt != job_type.lower():
            mismatches.append(f"{jt.replace('_', '-').capitalize()} instead of {job_type.replace('_', '-')}")

    if industry:
        ji = (job.get("industry") or "").lower()
        if ji and ji != industry.lower():
            mismatches.append(f"Industry: {job.get('industry')}")

    is_exact = strict_q and len(mismatches) == 0
    return is_exact, (len(mismatches) > 0), mismatches


def _load_active_jobs(db, source=""):
    now = datetime.now(timezone.utc)
    filt = {
        "status": "active",
        "$or": [{"expires_at": None}, {"expires_at": {"$gt": now}}, {"expires_at": {"$exists": False}}],
    }
    if source:
        filt["source"] = source
    return list(db.jobs.find(filt).sort([("updated_at", -1), ("posted_at", -1), ("_id", -1)]).limit(250))


def _interleave_by_industry(jobs: list[dict]) -> list[dict]:
    """Interleave genuine cached/internal jobs across industries in round-robin order for default browsing."""
    buckets: dict[str, list[dict]] = {}
    for job in jobs:
        ind = job.get("industry") or "General"
        buckets.setdefault(ind, []).append(job)
    out: list[dict] = []
    while buckets:
        empty_keys = []
        for ind, items in buckets.items():
            if items:
                out.append(items.pop(0))
            if not items:
                empty_keys.append(ind)
        for k in empty_keys:
            del buckets[k]
    return out


def _get_saved_id_set(db, user_id):
    return {str(s["job_id"]) for s in db.saved_jobs.find({"user_id": user_id}, {"job_id": 1})}


@jobs_bp.get("")
def list_jobs():
    db = current_app.extensions.get("db")
    if db is None:
        return err("DB_UNAVAILABLE", "Database is not configured.", 503)

    q = clean_str(request.args.get("q", ""), 100)
    location = clean_str(request.args.get("location", ""), 80)
    work_mode = clean_str(request.args.get("work_mode", ""), 30)
    job_type = clean_str(request.args.get("job_type", ""), 30)
    industry = clean_str(request.args.get("industry", ""), 80)
    source = clean_str(request.args.get("source", ""), 30)
    sync_ext = request.args.get("sync") == "1"
    page = max(1, int(request.args.get("page", 1) or 1))
    limit = min(50, max(1, int(request.args.get("limit", 20) or 20)))

    last_sync = None
    if sync_ext and source != "internal":
        client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
        allowed, _ = _limiter.check(f"jooble_sync:{client_ip}", max_requests=5, window_sec=300)
        if not allowed:
            last_sync = {
                "status": "rate_limited",
                "message": "Search refresh is temporarily limited to protect shared daily capacity. Showing cached and saved jobs.",
            }
        else:
            search_kw = q or industry or "jobs"
            ext_jobs, fetch_meta = fetch_jooble_india_jobs(keywords=search_kw, location=location or "India", page=1)
            if ext_jobs:
                _upsert_external_jobs(db, ext_jobs)
            last_sync = fetch_meta

    provider_status = get_jooble_status()
    if last_sync is not None:
        provider_status["last_sync"] = last_sync

    raw_docs = _load_active_jobs(db, source=source)
    has_filters = any([q, location, work_mode, job_type, industry])

    # Cold-start fallback: if default browsing has fewer than 5 cached/internal jobs, do one quota-conscious general fetch
    if not has_filters and not sync_ext and source != "internal" and len(raw_docs) < 5:
        ext_jobs, fetch_meta = fetch_jooble_india_jobs(keywords="jobs", location="India", page=1)
        if ext_jobs:
            _upsert_external_jobs(db, ext_jobs)
            raw_docs = _load_active_jobs(db, source=source)
        if last_sync is None:
            provider_status["last_sync"] = fetch_meta

    serialized = deduplicate_jobs([_serialize_job(d) for d in raw_docs])

    exact_items = []
    alt_candidates = []

    for job in serialized:
        if not has_filters:
            exact_items.append(job)
            continue
        is_exact, is_alt, mismatches = _evaluate_filters(job, q, location, work_mode, job_type, industry)
        if is_exact:
            exact_items.append(job)
        elif is_alt:
            # Do not show alternatives if query didn't match at all (q was given and role didn't match)
            alt_candidates.append({**job, "mismatch_reasons": mismatches})

    if not has_filters:
        exact_items = _interleave_by_industry(exact_items)

    # Rank alternatives by fewest mismatches, prioritizing exact role over related role
    alt_candidates.sort(key=lambda x: (1 if "Related role" in x["mismatch_reasons"] else 0, len(x["mismatch_reasons"])))

    start = (page - 1) * limit
    paged_exact = exact_items[start : start + limit]
    alternatives = alt_candidates[:10] if len(exact_items) < 5 and has_filters else []

    return ok(
        {
            "items": paged_exact,
            "alternatives": alternatives,
            "provider_status": provider_status,
        },
        meta={"total": len(exact_items), "alternatives_total": len(alternatives), "page": page, "limit": limit},
    )


@jobs_bp.get("/recommendations")
@require_role("job_seeker")
def get_recommendations():
    db = current_app.extensions.get("db")
    resume_id_raw = clean_str(request.args.get("resume_id", ""), 40)
    q = clean_str(request.args.get("q", ""), 100)
    location = clean_str(request.args.get("location", ""), 80)
    work_mode = clean_str(request.args.get("work_mode", ""), 30)
    job_type = clean_str(request.args.get("job_type", ""), 30)
    industry = clean_str(request.args.get("industry", ""), 80)

    profile = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]}) or {}
    analysis_doc = None
    if resume_id_raw:
        rid = _oid(resume_id_raw)
        if not rid or not db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]}):
            return err("NOT_FOUND", "Selected resume not found.", 404)
        analysis_doc = db.resume_analyses.find_one(
            {"resume_id": rid, "owner_id": g.current_user["_id"]}, sort=[("created_at", -1)]
        )
    elif profile.get("active_resume_id"):
        analysis_doc = db.resume_analyses.find_one(
            {"resume_id": profile["active_resume_id"], "owner_id": g.current_user["_id"]},
            sort=[("created_at", -1)],
        )

    raw_docs = _load_active_jobs(db)
    saved_ids = _get_saved_id_set(db, g.current_user["_id"])
    serialized = deduplicate_jobs([_serialize_job(d, saved_ids=saved_ids) for d in raw_docs])

    exact_pool = []
    alt_pool = []
    has_filters = any([q, location, work_mode, job_type, industry])

    for job in serialized:
        if not has_filters:
            exact_pool.append(job)
            continue
        is_exact, is_alt, mismatches = _evaluate_filters(job, q, location, work_mode, job_type, industry)
        if is_exact:
            exact_pool.append(job)
        elif is_alt:
            alt_pool.append({**job, "mismatch_reasons": mismatches})

    ranked_exact = rank_jobs_for_candidate(exact_pool, profile, analysis_doc)[:30]
    ranked_alts = (
        rank_jobs_for_candidate(alt_pool, profile, analysis_doc)[:10]
        if len(ranked_exact) < 5 and has_filters
        else []
    )
    ranked_alts.sort(key=lambda x: (len(x.get("mismatch_reasons", [])), -x.get("match_score", 0)))

    return ok({
        "items": ranked_exact,
        "alternatives": ranked_alts,
        "rubric_version": RECOMMENDER_VERSION,
        "provider_status": get_jooble_status(),
    })


@jobs_bp.get("/saved")
@require_role("job_seeker")
def list_saved_jobs():
    db = current_app.extensions.get("db")
    saved = list(db.saved_jobs.find({"user_id": g.current_user["_id"]}).sort("saved_at", -1))
    job_ids = [s["job_id"] for s in saved]
    docs = list(db.jobs.find({"_id": {"$in": job_ids}})) if job_ids else []
    saved_ids = {str(jid) for jid in job_ids}
    return ok({"items": [_serialize_job(d, saved_ids=saved_ids) for d in docs]})


@jobs_bp.get("/<job_id>")
def get_job_detail(job_id):
    db = current_app.extensions.get("db")
    jid = _oid(job_id)
    if not jid:
        return err("NOT_FOUND", "Job not found.", 404)
    doc = db.jobs.find_one({"_id": jid})
    if not doc:
        return err("NOT_FOUND", "Job not found.", 404)
    return ok(_serialize_job(doc))


@jobs_bp.post("/<job_id>/save")
@require_role("job_seeker")
@require_csrf
def save_job(job_id):
    db = current_app.extensions.get("db")
    jid = _oid(job_id)
    if not jid or not db.jobs.find_one({"_id": jid}):
        return err("NOT_FOUND", "Job not found.", 404)
    db.saved_jobs.update_one(
        {"user_id": g.current_user["_id"], "job_id": jid},
        {"$set": {"user_id": g.current_user["_id"], "job_id": jid, "saved_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    return ok({"saved": True, "job_id": job_id})


@jobs_bp.delete("/<job_id>/save")
@require_role("job_seeker")
@require_csrf
def unsave_job(job_id):
    db = current_app.extensions.get("db")
    jid = _oid(job_id)
    if not jid:
        return err("NOT_FOUND", "Job not found.", 404)
    db.saved_jobs.delete_one({"user_id": g.current_user["_id"], "job_id": jid})
    return ok({"saved": False, "job_id": job_id})
