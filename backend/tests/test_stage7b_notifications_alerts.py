from datetime import datetime, timezone
from bson import ObjectId
import requests


def _csrf(client):
    c = client.get_cookie("sb_csrf")
    return {"X-CSRF-Token": c.value if c else ""}


def test_stage7b_job_alerts_dedupe_unsubscribe_and_quota_priority(app, mock_db, monkeypatch):
    app.config["BREVO_API_KEY"] = "test-brevo-key"
    app.config["BREVO_SENDER_EMAIL"] = "noreply@skillbridge.test"
    app.config["BREVO_SENDER_NAME"] = "SkillBridge"
    app.config["BREVO_DAILY_LIMIT"] = 10
    app.config["BREVO_RESERVED_AUTH_QUOTA"] = 9  # Only 1 alert allowed; 9 reserved for essential auth!
    app.config["CRON_DISPATCH_SECRET"] = "test-cron-secret-123"
    app.config["APP_PUBLIC_URL"] = "http://localhost:5173"

    c = app.test_client()
    r_reg = c.post("/api/v1/auth/register", json={
        "name": "Alert Seeker",
        "email": "alert.seeker@example.com",
        "password": "Password1",
        "role": "job_seeker",
    })
    assert r_reg.status_code == 201
    uid = ObjectId(r_reg.get_json()["data"]["user"]["id"])

    now = datetime.now(timezone.utc)
    mock_db.job_seeker_profiles.update_one(
        {"user_id": uid},
        {"$set": {"skills": ["Python", "SQL"], "target_roles": ["Python Developer"]}},
    )
    mock_db.jobs.insert_one({
        "source": "internal",
        "external_id": "s7b-job-1",
        "title": "Python Backend Developer",
        "company_name": "AlertTech",
        "location": "Bengaluru",
        "required_skills": ["Python", "SQL"],
        "status": "active",
        "posted_at": now,
    })

    # 1. Opt into daily job alerts
    r_pref = c.patch(
        "/api/v1/notifications/preferences",
        json={"job_alerts_email": True, "job_alert_frequency": "daily", "min_match_score": 30},
        headers=_csrf(c),
    )
    assert r_pref.status_code == 200
    assert r_pref.get_json()["data"]["preferences"]["job_alerts_email"] is True

    sent_emails = []

    class _Resp:
        def __init__(self, code):
            self.status_code = code

    def _mock_post(url, headers=None, json=None, **kwargs):
        sent_emails.append(json)
        return _Resp(201)

    monkeypatch.setattr(requests, "post", _mock_post)

    # 2. Run job alert check -> sends 1 email with genuine link & creates in-app notification
    r_run = c.post("/api/v1/notifications/job-alerts/run", headers=_csrf(c))
    assert r_run.status_code == 200
    d_run = r_run.get_json()["data"]
    assert d_run["matched"] == 1
    assert d_run["outbox"]["sent"] == 1
    assert len(sent_emails) == 1
    assert "Python Backend Developer" in sent_emails[0]["htmlContent"]
    assert "/seeker/jobs" in sent_emails[0]["htmlContent"]

    # 3. Running again same day does NOT send duplicate email
    r_run2 = c.post("/api/v1/notifications/job-alerts/run", headers=_csrf(c))
    assert r_run2.status_code == 200
    assert len(sent_emails) == 1
    assert mock_db.email_outbox.count_documents({"recipient_id": uid}) == 1

    # 4. Essential auth email STILL succeeds even when alert quota (10 - 9 = 1) is exhausted
    from app.services.email_brevo import send_transactional_email
    with app.app_context():
        ok_alert, code_alert, _ = send_transactional_email("x@example.com", "X", "Alert", "<p>A</p>", db=mock_db, priority="alert")
        assert ok_alert is False and code_alert == "EMAIL_QUOTA_EXHAUSTED"
        ok_auth, code_auth, _ = send_transactional_email("x@example.com", "X", "Reset", "<p>R</p>", db=mock_db, priority="essential")
        assert ok_auth is True and code_auth == "SENT"

    # 5. Cron endpoint rejects bad secret and accepts valid secret
    assert c.post("/api/v1/notifications/cron/dispatch").status_code == 401
    r_cron = c.post("/api/v1/notifications/cron/dispatch", headers={"X-Cron-Secret": "test-cron-secret-123"})
    assert r_cron.status_code == 200

    # 6. 1-click unsubscribe disables job_alerts_email
    pref_doc = mock_db.notification_preferences.find_one({"user_id": uid})
    r_unsub = c.get(f"/api/v1/notifications/unsubscribe?token={pref_doc['unsubscribe_token']}")
    assert r_unsub.status_code == 302
    assert "unsubscribed=1" in r_unsub.headers["Location"]
    updated_pref = mock_db.notification_preferences.find_one({"user_id": uid})
    assert updated_pref["job_alerts_email"] is False
    assert updated_pref["job_alert_frequency"] == "off"


def test_stage7b_retry_backoff_on_brevo_failure(app, mock_db, monkeypatch):
    app.config["BREVO_API_KEY"] = "test-brevo-key"
    app.config["BREVO_SENDER_EMAIL"] = "noreply@skillbridge.test"
    app.config["BREVO_DAILY_LIMIT"] = 100
    app.config["BREVO_RESERVED_AUTH_QUOTA"] = 10

    c = app.test_client()
    r_reg = c.post("/api/v1/auth/register", json={
        "name": "Retry User", "email": "retry.s7b@example.com", "password": "Password1", "role": "job_seeker",
    })
    uid = ObjectId(r_reg.get_json()["data"]["user"]["id"])
    user_doc = mock_db.users.find_one({"_id": uid})

    class _FailResp:
        status_code = 502

    monkeypatch.setattr(requests, "post", lambda *a, **kw: _FailResp())

    from app.services.notifications_service import enqueue_notification_email, process_email_outbox
    with app.app_context():
        enqueue_notification_email(mock_db, user_doc, "application_status", "Update", "<p>Hi</p>", dedupe_key="retry-1")
        stats = process_email_outbox(mock_db, batch_limit=5, recipient_id=uid)
    assert stats["retried"] == 1
    out_doc = mock_db.email_outbox.find_one({"recipient_id": uid, "dedupe_key": "retry-1"})
    assert out_doc["status"] == "pending"
    assert out_doc["attempts"] == 1
    assert out_doc["last_error"] == "BREVO_HTTP_502"

    # Disabling email preference cancels already-queued optional email before next retry
    c.patch("/api/v1/notifications/preferences", json={"email_application_updates": False}, headers=_csrf(c))
    mock_db.email_outbox.update_one({"_id": out_doc["_id"]}, {"$set": {"next_retry_at": datetime.now(timezone.utc)}})
    with app.app_context():
        stats2 = process_email_outbox(mock_db, batch_limit=5, recipient_id=uid)
    assert stats2["sent"] == 0
    cancelled_doc = mock_db.email_outbox.find_one({"_id": out_doc["_id"]})
    assert cancelled_doc["status"] == "unsubscribed"
