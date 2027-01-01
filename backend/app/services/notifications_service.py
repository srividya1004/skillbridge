import hashlib
import html
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlencode, urlparse
from flask import current_app
from pymongo.errors import DuplicateKeyError

from app.intelligence.job_recommender import deduplicate_jobs, rank_jobs_for_candidate
from app.services.email_brevo import render_skillbridge_email, send_transactional_email


def _is_safe_https_url(raw_url: str | None) -> str | None:
    candidate = str(raw_url or "").strip()
    if not candidate or any(ch.isspace() for ch in candidate):
        return None
    try:
        parsed = urlparse(candidate)
    except ValueError:
        return None
    if parsed.scheme.lower() != "https" or not parsed.netloc or "." not in parsed.netloc:
        return None
    return candidate


def _resolve_job_alert_links(job: dict, public_url: str, now: datetime) -> tuple[str | None, str | None, str]:
    exp = job.get("expires_at")
    if isinstance(exp, datetime):
        exp_utc = exp if exp.tzinfo is not None else exp.replace(tzinfo=timezone.utc)
        if exp_utc <= now:
            return None, None, "expired"

    if str(job.get("source") or "internal") == "internal":
        jid = quote(str(job.get("id") or ""), safe="")
        if not jid:
            return None, None, "unavailable"
        deep_link = f"{public_url}/seeker/jobs?job_id={jid}"
        return deep_link, deep_link, "internal"

    ext_url = _is_safe_https_url(job.get("apply_url")) or _is_safe_https_url(job.get("source_url"))
    if ext_url:
        return ext_url, ext_url, "external"
    return None, None, "unavailable"
def _hash_unsub(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def get_or_create_preferences(db, user_id) -> dict:
    doc = db.notification_preferences.find_one({"user_id": user_id})
    if doc:
        return doc
    raw_unsub = secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": user_id,
        "in_app_enabled": True,
        "email_application_updates": True,
        "email_recruiter_updates": True,
        "job_alerts_email": False,
        "job_alert_frequency": "daily",  # daily | weekly | off
        "min_match_score": 40,
        "unsubscribe_token": raw_unsub,
        "unsubscribe_token_hash": _hash_unsub(raw_unsub),
        "last_job_alert_at": None,
        "created_at": now,
        "updated_at": now,
    }
    try:
        db.notification_preferences.insert_one(doc)
    except DuplicateKeyError:
        doc = db.notification_preferences.find_one({"user_id": user_id})
    return doc


def serialize_preferences(doc: dict) -> dict:
    return {
        "in_app_enabled": bool(doc.get("in_app_enabled", True)),
        "email_application_updates": bool(doc.get("email_application_updates", True)),
        "email_recruiter_updates": bool(doc.get("email_recruiter_updates", True)),
        "job_alerts_email": bool(doc.get("job_alerts_email", False)),
        "job_alert_frequency": doc.get("job_alert_frequency", "daily"),
        "min_match_score": int(doc.get("min_match_score", 40)),
        "last_job_alert_at": doc["last_job_alert_at"].isoformat() if isinstance(doc.get("last_job_alert_at"), datetime) else doc.get("last_job_alert_at"),
    }


def unsubscribe_by_token(db, raw_token: str) -> bool:
    if not raw_token:
        return False
    now = datetime.now(timezone.utc)
    res = db.notification_preferences.find_one_and_update(
        {"unsubscribe_token_hash": _hash_unsub(raw_token)},
        {"$set": {"job_alerts_email": False, "job_alert_frequency": "off", "updated_at": now}},
    )
    if res is not None:
        db.email_outbox.update_many(
            {
                "recipient_id": res["user_id"],
                "event_type": "job_alert",
                "status": {"$in": ["pending", "failed"]},
            },
            {"$set": {"status": "unsubscribed", "last_error": "disabled_by_user_preference"}},
        )
    return res is not None


def create_in_app_notification(db, recipient_id, event_type: str, title: str, message: str, link: str, dedupe_key: str | None = None):
    prefs = get_or_create_preferences(db, recipient_id)
    if not prefs.get("in_app_enabled", True):
        return False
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
        return True
    except DuplicateKeyError:
        return False


def enqueue_notification_email(
    db,
    user_doc: dict,
    event_type: str,
    subject: str,
    html_content: str,
    dedupe_key: str,
    priority: str = "alert",
) -> bool:
    if not user_doc or not user_doc.get("email"):
        return False
    now = datetime.now(timezone.utc)
    doc = {
        "recipient_id": user_doc["_id"],
        "recipient_email": user_doc["email"],
        "recipient_name": user_doc.get("name", ""),
        "event_type": event_type,
        "dedupe_key": dedupe_key,
        "priority": priority,
        "subject": subject,
        "html_content": html_content,
        "status": "pending",
        "attempts": 0,
        "max_attempts": 3,
        "lease_until": None,
        "next_retry_at": now,
        "last_error": "",
        "created_at": now,
        "sent_at": None,
    }
    try:
        db.email_outbox.insert_one(doc)
        return True
    except DuplicateKeyError:
        return False


def process_email_outbox(db, batch_limit: int = 15, recipient_id=None) -> dict:
    """Process due email_outbox items with atomic lease, quota priority, and safe backoff retries."""
    now = datetime.now(timezone.utc)
    stats = {"sent": 0, "skipped_quota": 0, "failed": 0, "retried": 0}
    base_filter = {
        "$or": [
            {"status": "pending", "next_retry_at": {"$lte": now}},
            {"status": "failed", "attempts": {"$lt": 3}, "next_retry_at": {"$lte": now}},
            {"status": "processing", "lease_until": {"$lt": now}},
        ]
    }
    if recipient_id is not None:
        base_filter["recipient_id"] = recipient_id

    for _ in range(batch_limit):
        item = db.email_outbox.find_one_and_update(
            base_filter,
            {"$set": {"status": "processing", "lease_until": now + timedelta(seconds=60)}},
            sort=[("created_at", 1)],
        )
        if not item:
            break

        # Re-check current user preferences at send time so disabled preferences cancel queued optional emails
        ev_type = item.get("event_type", "")
        if item.get("priority", "alert") != "essential":
            cur_prefs = db.notification_preferences.find_one({"user_id": item["recipient_id"]}) or {}
            disabled = (
                (ev_type == "job_alert" and (not cur_prefs.get("job_alerts_email") or cur_prefs.get("job_alert_frequency") == "off"))
                or (ev_type == "application_status" and not cur_prefs.get("email_application_updates", True))
                or (ev_type == "recruiter_verification" and not cur_prefs.get("email_recruiter_updates", True))
            )
            if disabled:
                db.email_outbox.update_one(
                    {"_id": item["_id"]},
                    {"$set": {"status": "unsubscribed", "lease_until": None, "last_error": "disabled_by_user_preference"}},
                )
                continue

        sent, code_str, _ = send_transactional_email(
            item["recipient_email"],
            item.get("recipient_name", ""),
            item["subject"],
            item["html_content"],
            db=db,
            priority=item.get("priority", "alert"),
        )
        attempts = int(item.get("attempts", 0)) + 1
        if sent:
            db.email_outbox.update_one(
                {"_id": item["_id"]},
                {"$set": {"status": "sent", "attempts": attempts, "sent_at": datetime.now(timezone.utc), "lease_until": None, "last_error": ""}},
            )
            stats["sent"] += 1
        elif code_str in ("EMAIL_QUOTA_EXHAUSTED", "EMAIL_UNCONFIGURED"):
            db.email_outbox.update_one(
                {"_id": item["_id"]},
                {"$set": {"status": "skipped_quota", "attempts": attempts, "lease_until": None, "last_error": code_str}},
            )
            stats["skipped_quota"] += 1
        else:
            backoff_min = (2 ** attempts) * 5
            next_status = "failed" if attempts >= int(item.get("max_attempts", 3)) else "pending"
            db.email_outbox.update_one(
                {"_id": item["_id"]},
                {
                    "$set": {
                        "status": next_status,
                        "attempts": attempts,
                        "lease_until": None,
                        "next_retry_at": datetime.now(timezone.utc) + timedelta(minutes=backoff_min),
                        "last_error": code_str,
                    }
                },
            )
            if next_status == "failed":
                stats["failed"] += 1
            else:
                stats["retried"] += 1
    return stats


def notify_application_status_change(db, applicant_id, job_doc: dict, app_id, next_status: str, note: str = ""):
    title = f"Application Update: {job_doc.get('title', 'Role')}"
    label = next_status.replace("_", " ").title()
    msg = f"Your application at {job_doc.get('company_name', 'Company')} is now {label}."
    if note:
        msg = f"{msg} Note: {note}"
    dedupe = f"app_status:{app_id}:{next_status}"
    create_in_app_notification(db, applicant_id, "application_status", title, msg, "/seeker/applications", dedupe_key=dedupe)

    prefs = get_or_create_preferences(db, applicant_id)
    if prefs.get("email_application_updates", True):
        user_doc = db.users.find_one({"_id": applicant_id, "status": "active"})
        if user_doc:
            cfg = current_app.config
            public_url = (cfg.get("APP_PUBLIC_URL") or "https://skillbridge-kohl-six.vercel.app").rstrip("/")
            body = (
                f"<p>Hi {html.escape(user_doc.get('name') or 'there')},</p>"
                f"<p>{html.escape(msg)}</p>"
            )
            html_doc = render_skillbridge_email(title, body, cta_label="View Applications", cta_url=f"{public_url}/seeker/applications")
            if enqueue_notification_email(db, user_doc, "application_status", f"SkillBridge: {title}", html_doc, dedupe_key=dedupe, priority="alert"):
                process_email_outbox(db, batch_limit=3, recipient_id=applicant_id)


def notify_recruiter_verification(db, recruiter_user_id, action: str, reason: str = ""):
    title = "Company Verification Update"
    if action == "approve":
        msg = "Your company profile has been approved! You can now publish jobs and discover consented candidates."
    elif action == "reject":
        msg = f"Your company verification was declined. {reason}".strip()
    else:
        msg = f"Admin requested corrections on your company profile: {reason}".strip()
    dedupe = f"rec_verif:{recruiter_user_id}:{action}:{datetime.now(timezone.utc).strftime('%Y-%m-%d-%H')}"
    create_in_app_notification(db, recruiter_user_id, "recruiter_verification", title, msg, "/recruiter/company", dedupe_key=dedupe)

    prefs = get_or_create_preferences(db, recruiter_user_id)
    if prefs.get("email_recruiter_updates", True):
        user_doc = db.users.find_one({"_id": recruiter_user_id, "status": "active"})
        if user_doc:
            cfg = current_app.config
            public_url = (cfg.get("APP_PUBLIC_URL") or "https://skillbridge-kohl-six.vercel.app").rstrip("/")
            body = f"<p>Hi {html.escape(user_doc.get('name') or 'there')},</p><p>{html.escape(msg)}</p>"
            html_doc = render_skillbridge_email(title, body, cta_label="Open Recruiter Workspace", cta_url=f"{public_url}/recruiter/company")
            if enqueue_notification_email(db, user_doc, "recruiter_verification", f"SkillBridge: {title}", html_doc, dedupe_key=dedupe, priority="alert"):
                process_email_outbox(db, batch_limit=3, recipient_id=recruiter_user_id)


def generate_job_alerts_for_user(db, user_doc: dict, force: bool = False, dry_run: bool = False) -> dict:
    uid = user_doc["_id"]
    prefs = get_or_create_preferences(db, uid)
    freq = prefs.get("job_alert_frequency", "daily")
    if not force and (not prefs.get("job_alerts_email") or freq == "off"):
        return {"matched": 0, "enqueued": False, "reason": "alerts_disabled"}

    now = datetime.now(timezone.utc)
    if not force and prefs.get("last_job_alert_at"):
        last_dt = prefs["last_job_alert_at"]
        if isinstance(last_dt, datetime) and last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=timezone.utc)
        min_gap = timedelta(days=6) if freq == "weekly" else timedelta(hours=20)
        if isinstance(last_dt, datetime) and (now - last_dt < min_gap):
            return {"matched": 0, "enqueued": False, "reason": "not_due_yet"}

    profile = db.job_seeker_profiles.find_one({"user_id": uid}) or {}
    analysis_doc = None
    if profile.get("active_resume_id"):
        analysis_doc = db.resume_analyses.find_one(
            {"resume_id": profile["active_resume_id"], "owner_id": uid}, sort=[("created_at", -1)]
        )

    fresh_cutoff = now - timedelta(days=30)
    active_jobs = list(
        db.jobs.find({
            "status": "active",
            "$and": [
                {"$or": [{"expires_at": None}, {"expires_at": {"$gt": now}}, {"expires_at": {"$exists": False}}]},
                {"$or": [
                    {"source": "internal"},
                    {"posted_at": {"$gte": fresh_cutoff}},
                    {"$and": [
                        {"$or": [{"posted_at": None}, {"posted_at": {"$exists": False}}]},
                        {"updated_at": {"$gte": fresh_cutoff}},
                    ]},
                ]},
            ],
        }).sort([("updated_at", -1), ("posted_at", -1), ("_id", -1)]).limit(250)
    )
    if not active_jobs:
        return {"matched": 0, "enqueued": False, "reason": "no_active_jobs"}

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
            "apply_url": j.get("apply_url", ""),
            "source_url": j.get("source_url", ""),
            "expires_at": j.get("expires_at"),
            "posted_at": j.get("posted_at"),
        }
        for j in active_jobs
    ]

    min_score = int(prefs.get("min_match_score", 40))
    ranked = rank_jobs_for_candidate(deduplicate_jobs(job_dicts), profile, analysis_doc)
    matches = [j for j in ranked if (j.get("match_score") or 0) >= min_score][:5]
    if not matches:
        return {"matched": 0, "enqueued": False, "reason": "no_matches_above_threshold"}

    if dry_run:
        return {
            "matched": len(matches),
            "enqueued": False,
            "would_enqueue": bool(prefs.get("job_alerts_email") or force),
            "dry_run": True,
            "outbox": {"sent": 0, "skipped_quota": 0, "failed": 0, "retried": 0},
        }

    day_str = now.strftime("%Y-%m-%d")
    dedupe = f"job_alert:{uid}:{day_str}"
    top_names = ", ".join(m["title"] for m in matches[:2])
    in_app_created = create_in_app_notification(
        db,
        uid,
        "job_alert",
        f"{len(matches)} Job Match(es) for You",
        f"Top matches: {top_names}. Open Job Explorer to review details and apply.",
        "/seeker/jobs",
        dedupe_key=dedupe,
    )

    enqueued = False
    outbox_stats = {"sent": 0, "skipped_quota": 0, "failed": 0, "retried": 0}
    if prefs.get("job_alerts_email") or force:
        cfg = current_app.config
        public_url = (cfg.get("APP_PUBLIC_URL") or "https://skillbridge-kohl-six.vercel.app").rstrip("/")
        items_html = []
        for m in matches:
            title_url, apply_link, link_kind = _resolve_job_alert_links(m, public_url, now)
            safe_title = html.escape(m.get("title") or "Job Opportunity")
            safe_company = html.escape(m.get("company_name") or "Company")
            safe_loc = html.escape(m.get("location") or "Location not specified")
            score_val = m.get("match_score")
            if title_url and apply_link:
                esc_title_url = html.escape(title_url, quote=True)
                esc_apply_url = html.escape(apply_link, quote=True)
                btn_label = "View &amp; Apply Now" if link_kind == "internal" else "Apply Now"
                items_html.append(
                    f'<li style="margin-bottom:14px;list-style:none;padding:12px;border:1px solid #E2E8F0;border-radius:10px;">'
                    f'<div><a href="{esc_title_url}" style="color:#06628E;font-weight:600;font-size:15px;text-decoration:none;">'
                    f'{safe_title}</a></div>'
                    f'<div style="font-size:13px;color:#475569;margin-top:4px;">'
                    f'{safe_company} ({safe_loc}) &middot; <strong>{score_val}% match</strong></div>'
                    f'<div style="margin-top:8px;">'
                    f'<a href="{esc_apply_url}" style="display:inline-block;padding:6px 14px;background:#087DB4;color:#FFFFFF;'
                    f'font-size:12px;font-weight:600;border-radius:6px;text-decoration:none;">{btn_label}</a>'
                    f'</div></li>'
                )
            else:
                items_html.append(
                    f'<li style="margin-bottom:14px;list-style:none;padding:12px;border:1px solid #E2E8F0;border-radius:10px;">'
                    f'<div style="color:#0F172A;font-weight:600;font-size:15px;">{safe_title}</div>'
                    f'<div style="font-size:13px;color:#475569;margin-top:4px;">'
                    f'{safe_company} ({safe_loc}) &middot; <strong>{score_val}% match</strong></div>'
                    f'<div style="font-size:12px;color:#94A3B8;margin-top:6px;">Direct application link unavailable or expired.</div>'
                    f'</li>'
                )
        unsub_url = f"{public_url}/api/v1/notifications/unsubscribe?{urlencode({'token': prefs.get('unsubscribe_token', '')})}"
        body = (
            f"<p>Hi {html.escape(user_doc.get('name') or 'there')},</p>"
            f"<p>Here are <strong>{len(matches)}</strong> personalized job recommendations matching your SkillBridge profile:</p>"
            f"<ul style='padding-left:18px;margin:12px 0;'>{''.join(items_html)}</ul>"
            f"<p style='font-size:12px;color:#64748B;margin-top:16px;'>"
            f"<a href='{html.escape(unsub_url, quote=True)}' style='color:#475569;'>Unsubscribe from job alerts</a></p>"
        )
        html_doc = render_skillbridge_email(
            "Your Personalized Job Alerts",
            body,
            cta_label="Explore All Matches",
            cta_url=f"{public_url}/seeker/jobs",
        )
        enqueued = enqueue_notification_email(
            db,
            user_doc,
            "job_alert",
            f"SkillBridge: {len(matches)} personalized job match(es)",
            html_doc,
            dedupe_key=dedupe,
            priority="alert",
        )
        if enqueued:
            outbox_stats = process_email_outbox(db, batch_limit=3, recipient_id=uid)

    db.notification_preferences.update_one(
        {"user_id": uid},
        {"$set": {"last_job_alert_at": now, "updated_at": now}},
    )
    deduplicated = (not in_app_created) and (not enqueued)
    return {
        "matched": len(matches),
        "enqueued": enqueued,
        "in_app_created": in_app_created,
        "deduplicated": deduplicated,
        "reason": "already_notified_today" if deduplicated else "matched",
        "outbox": outbox_stats,
    }


def dispatch_scheduled_job_alerts(db, max_users: int = 25, dry_run: bool = False) -> dict:
    """Bounded scheduled dispatch for opted-in job seekers + outbox retries."""
    due_prefs = list(
        db.notification_preferences.find({
            "job_alerts_email": True,
            "job_alert_frequency": {"$in": ["daily", "weekly"]},
        }).limit(max_users)
    )
    processed_users = 0
    total_matched = 0
    would_enqueue = 0
    for p in due_prefs:
        u = db.users.find_one({"_id": p["user_id"], "role": "job_seeker", "status": "active"})
        if not u:
            continue
        res = generate_job_alerts_for_user(db, u, force=False, dry_run=dry_run)
        processed_users += 1
        total_matched += res.get("matched", 0)
        if res.get("would_enqueue"):
            would_enqueue += 1
    if dry_run:
        return {
            "dry_run": True,
            "users_checked": processed_users,
            "total_matched": total_matched,
            "would_enqueue": would_enqueue,
            "outbox": {"sent": 0, "skipped_quota": 0, "failed": 0, "retried": 0},
        }
    outbox = process_email_outbox(db, batch_limit=15)
    return {"dry_run": False, "users_checked": processed_users, "total_matched": total_matched, "outbox": outbox}
