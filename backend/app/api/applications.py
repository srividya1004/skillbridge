import hmac
from datetime import datetime, timezone
from bson import ObjectId
from bson.errors import InvalidId
from flask import Blueprint, current_app, g, redirect, request
from pymongo.errors import DuplicateKeyError
from app.security.csrf import require_csrf
from app.security.rbac import require_approved_recruiter, require_role
from app.security.sanitize import clean_str
from app.services.notifications_service import (
    dispatch_scheduled_job_alerts,
    generate_job_alerts_for_user,
    get_or_create_preferences,
    notify_application_status_change,
    serialize_preferences,
    unsubscribe_by_token,
)
from app.utils.responses import err, ok

applications_bp = Blueprint("applications", __name__, url_prefix="/api/v1")

ALLOWED_STATUSES = ("applied", "under_review", "shortlisted", "interview", "selected", "rejected")


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _create_notification(db, recipient_id, event_type: str, title: str, message: str, link: str = "", dedupe_key: str | None = None):
    doc = {
        "recipient_id": recipient_id,
        "event_type": event_type,
        "title": title,
        "message": message,
        "link": link,
        "read": False,
        "created_at": datetime.now(timezone.utc),
    }
    if dedupe_key:
        doc["dedupe_key"] = dedupe_key
    try:
        db.notifications.insert_one(doc)
    except DuplicateKeyError:
        pass


@applications_bp.post("/applications")
@require_role("job_seeker")
@require_csrf
def apply_to_internal_job():
    db = current_app.extensions.get("db")
    body = request.get_json(silent=True) or {}
    job_id_raw = clean_str(body.get("job_id", ""), 40)
    resume_id_raw = clean_str(body.get("resume_id", ""), 40)
    cover_note = clean_str(body.get("cover_note", ""), 800)

    jid = _oid(job_id_raw)
    if not jid:
        return err("INVALID_ID", "Invalid job ID.", 400)

    job = db.jobs.find_one({"_id": jid, "status": "active"})
    if not job:
        return err("NOT_FOUND", "Job listing not found or no longer active.", 404)
    if job.get("source") != "internal":
        return err(
            "EXTERNAL_APPLY_REDIRECT",
            "External jobs must be applied to on the employer's original website.",
            400,
        )

    profile = db.job_seeker_profiles.find_one({"user_id": g.current_user["_id"]}) or {}
    shared_skills = list(profile.get("skills") or [])
    resume_oid = None
    resume_name = None

    if resume_id_raw:
        rid = _oid(resume_id_raw)
        res_doc = db.resumes.find_one({"_id": rid, "owner_id": g.current_user["_id"]}) if rid else None
        if not res_doc:
            return err("NOT_FOUND", "Selected resume not found.", 404)
        resume_oid = res_doc["_id"]
        resume_name = res_doc.get("original_name")
        an = db.resume_analyses.find_one({"resume_id": res_doc["_id"], "owner_id": g.current_user["_id"]}, sort=[("created_at", -1)])
        if an:
            snap = an.get("confirmed_snapshot") or an.get("draft") or {}
            for s in snap.get("skills") or []:
                if s not in shared_skills:
                    shared_skills.append(s)

    now = datetime.now(timezone.utc)
    doc = {
        "applicant_id": g.current_user["_id"],
        "job_id": jid,
        "recruiter_id": job.get("recruiter_id"),
        "resume_id": resume_oid,
        "resume_name": resume_name,
        "shared_skills": shared_skills,
        "cover_note": cover_note,
        "status": "applied",
        "interview_details": None,
        "status_history": [{"status": "applied", "at": now.isoformat(), "note": "Application submitted"}],
        "submitted_at": now,
        "updated_at": now,
    }
    try:
        res = db.applications.insert_one(doc)
    except DuplicateKeyError:
        return err("ALREADY_APPLIED", "You have already applied to this job.", 409)

    if job.get("recruiter_id"):
        _create_notification(
            db,
            job["recruiter_id"],
            "new_application",
            "New Job Application",
            f"{g.current_user.get('name', 'A candidate')} applied for {job.get('title', 'your job')}.",
            link="/recruiter/jobs",
            dedupe_key=f"app:{res.inserted_id}:applied",
        )

    return ok(
        {
            "id": str(res.inserted_id),
            "job_id": str(jid),
            "status": "applied",
            "submitted_at": now.isoformat(),
        },
        status=201,
    )


@applications_bp.get("/applications")
@require_role("job_seeker")
def list_seeker_applications():
    db = current_app.extensions.get("db")
    docs = list(db.applications.find({"applicant_id": g.current_user["_id"]}).sort("submitted_at", -1).limit(50))
    job_ids = [d["job_id"] for d in docs]
    jobs_map = {j["_id"]: j for j in db.jobs.find({"_id": {"$in": job_ids}})} if job_ids else {}

    items = []
    for d in docs:
        j = jobs_map.get(d["job_id"], {})
        items.append({
            "id": str(d["_id"]),
            "job_id": str(d["job_id"]),
            "job_title": j.get("title", "Job"),
            "company_name": j.get("company_name", ""),
            "location": j.get("location", ""),
            "status": d.get("status", "applied"),
            "resume_name": d.get("resume_name"),
            "interview_details": d.get("interview_details"),
            "status_history": d.get("status_history", []),
            "submitted_at": d["submitted_at"].isoformat() if d.get("submitted_at") else None,
        })
    return ok({"items": items})


@applications_bp.patch("/applications/<app_id>/status")
@require_approved_recruiter
@require_csrf
def update_application_status(app_id):
    db = current_app.extensions.get("db")
    aid = _oid(app_id)
    if not aid:
        return err("INVALID_ID", "Invalid application ID.", 400)

    app_doc = db.applications.find_one({"_id": aid})
    if not app_doc:
        return err("NOT_FOUND", "Application not found.", 404)

    job = db.jobs.find_one({"_id": app_doc["job_id"], "recruiter_id": g.current_user["_id"]})
    if not job:
        return err("NOT_FOUND", "Application not found for your jobs.", 404)

    body = request.get_json(silent=True) or {}
    new_status = clean_str(body.get("status", ""), 30).lower()
    note = clean_str(body.get("note", ""), 300)
    interview_details = clean_str(body.get("interview_details", ""), 400)

    if new_status not in ALLOWED_STATUSES:
        return err("VALIDATION_ERROR", f"Status must be one of: {', '.join(ALLOWED_STATUSES)}.", 400)

    now = datetime.now(timezone.utc)
    hist = list(app_doc.get("status_history", []))
    hist.append({"status": new_status, "at": now.isoformat(), "note": note or f"Updated to {new_status.replace('_', ' ')}"})

    updates = {"status": new_status, "status_history": hist, "updated_at": now}
    if interview_details:
        updates["interview_details"] = interview_details

    db.applications.update_one({"_id": aid}, {"$set": updates})
    db.audit_logs.insert_one({
        "actor_id": g.current_user["_id"],
        "role": "recruiter",
        "operation": "application_status_update",
        "target_id": str(aid),
        "outcome": "success",
        "details": {"status": new_status, "job_id": str(job["_id"])},
        "created_at": now,
    })

    extra_note = interview_details or note
    notify_application_status_change(db, app_doc["applicant_id"], job, aid, new_status, note=extra_note)

    return ok({
        "id": str(aid),
        "status": new_status,
        "interview_details": updates.get("interview_details", app_doc.get("interview_details")),
        "status_history": hist,
    })


# ---------------- Notifications ----------------

@applications_bp.get("/notifications")
@require_role("job_seeker", "recruiter", "admin")
def list_notifications():
    db = current_app.extensions.get("db")
    docs = list(db.notifications.find({"recipient_id": g.current_user["_id"]}).sort("created_at", -1).limit(30))
    unread = sum(1 for d in docs if not d.get("read"))
    return ok({
        "items": [
            {
                "id": str(d["_id"]),
                "event_type": d.get("event_type", "info"),
                "title": d.get("title", "Notification"),
                "message": d.get("message", ""),
                "link": d.get("link", ""),
                "read": bool(d.get("read", False)),
                "created_at": d["created_at"].isoformat() if d.get("created_at") else None,
            }
            for d in docs
        ],
        "unread_count": unread,
    })


@applications_bp.patch("/notifications/<notif_id>/read")
@require_role("job_seeker", "recruiter", "admin")
@require_csrf
def mark_notification_read(notif_id):
    db = current_app.extensions.get("db")
    nid = _oid(notif_id)
    if not nid:
        return err("INVALID_ID", "Invalid notification ID.", 400)
    res = db.notifications.update_one({"_id": nid, "recipient_id": g.current_user["_id"]}, {"$set": {"read": True}})
    if res.matched_count == 0:
        return err("NOT_FOUND", "Notification not found.", 404)
    return ok({"read": True})


@applications_bp.post("/notifications/read-all")
@require_role("job_seeker", "recruiter", "admin")
@require_csrf
def mark_all_notifications_read():
    db = current_app.extensions.get("db")
    db.notifications.update_many({"recipient_id": g.current_user["_id"], "read": False}, {"$set": {"read": True}})
    return ok({"read_all": True})


@applications_bp.get("/notifications/preferences")
@require_role("job_seeker", "recruiter", "admin")
def get_notification_preferences():
    db = current_app.extensions.get("db")
    prefs = get_or_create_preferences(db, g.current_user["_id"])
    return ok({"preferences": serialize_preferences(prefs)})


@applications_bp.patch("/notifications/preferences")
@require_role("job_seeker", "recruiter", "admin")
@require_csrf
def update_notification_preferences():
    db = current_app.extensions.get("db")
    body = request.get_json(silent=True) or {}
    prefs = get_or_create_preferences(db, g.current_user["_id"])
    now = datetime.now(timezone.utc)
    updates = {"updated_at": now}

    for field in ("in_app_enabled", "email_application_updates", "email_recruiter_updates", "job_alerts_email"):
        if field in body:
            updates[field] = bool(body[field])

    if "job_alert_frequency" in body:
        freq = clean_str(body["job_alert_frequency"], 20).lower()
        if freq not in ("daily", "weekly", "off"):
            return err("VALIDATION_ERROR", "Frequency must be daily, weekly, or off.", 400)
        updates["job_alert_frequency"] = freq

    if "min_match_score" in body:
        try:
            ms = int(body["min_match_score"])
        except (TypeError, ValueError):
            return err("VALIDATION_ERROR", "Minimum match score must be a number.", 400)
        updates["min_match_score"] = max(0, min(95, ms))

    db.notification_preferences.update_one({"user_id": g.current_user["_id"]}, {"$set": updates})
    updated = db.notification_preferences.find_one({"user_id": g.current_user["_id"]})
    return ok({"preferences": serialize_preferences(updated)})


@applications_bp.get("/notifications/unsubscribe")
def unsubscribe_notifications():
    db = current_app.extensions.get("db")
    raw_token = clean_str(request.args.get("token", ""), 120)
    ok_unsub = unsubscribe_by_token(db, raw_token) if db is not None else False
    public_url = (current_app.config.get("APP_PUBLIC_URL") or "http://localhost:5173").rstrip("/")
    flag = "1" if ok_unsub else "0"
    return redirect(f"{public_url}/notifications?unsubscribed={flag}", code=302)


@applications_bp.post("/notifications/job-alerts/run")
@require_role("job_seeker")
@require_csrf
def run_my_job_alerts():
    db = current_app.extensions.get("db")
    res = generate_job_alerts_for_user(db, g.current_user, force=True)
    return ok(res)


@applications_bp.get("/notifications/outbox")
@require_role("job_seeker", "recruiter", "admin")
def list_my_email_outbox():
    db = current_app.extensions.get("db")
    rows = list(
        db.email_outbox.find({"recipient_id": g.current_user["_id"]})
        .sort("created_at", -1)
        .limit(15)
    )
    return ok({
        "items": [
            {
                "id": str(r["_id"]),
                "event_type": r.get("event_type", ""),
                "subject": r.get("subject", ""),
                "status": r.get("status", "pending"),
                "attempts": r.get("attempts", 0),
                "last_error": r.get("last_error", ""),
                "created_at": r["created_at"].isoformat() if isinstance(r.get("created_at"), datetime) else None,
                "sent_at": r["sent_at"].isoformat() if isinstance(r.get("sent_at"), datetime) else None,
            }
            for r in rows
        ]
    })


@applications_bp.post("/notifications/cron/dispatch")
def cron_dispatch_job_alerts():
    secret = current_app.config.get("CRON_DISPATCH_SECRET", "")
    provided = request.headers.get("X-Cron-Secret", "")
    if not secret or not provided or not hmac.compare_digest(secret, provided):
        return err("UNAUTHORIZED", "Invalid or missing cron secret.", 401)
    db = current_app.extensions.get("db")
    if db is None:
        return err("DB_UNAVAILABLE", "Database is not configured.", 503)
    body = request.get_json(silent=True) or {}
    q_dry = str(request.args.get("dry_run", "")).strip().lower() in ("1", "true", "yes")
    dry_run = bool(body.get("dry_run", False)) or q_dry
    res = dispatch_scheduled_job_alerts(db, max_users=25, dry_run=dry_run)
    return ok(res)
