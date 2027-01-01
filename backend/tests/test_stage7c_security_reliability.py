from datetime import datetime, timedelta, timezone
import logging
from bson import ObjectId
import mongomock

from app import create_app
from app.services.notifications_service import (
    enqueue_notification_email,
    generate_job_alerts_for_user,
    get_or_create_preferences,
)
from app.utils.responses import RedactingFilter


def _csrf(client):
    for c in client.cookie_jar:
        if c.name == "sb_csrf":
            return c.value
    return ""


def test_security_headers_and_log_redaction():
    db = mongomock.MongoClient().db
    app = create_app("testing", db_override=db)
    client = app.test_client()

    res = client.get("/api/v1/auth/me")
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert res.headers.get("Permissions-Policy") == "camera=(), geolocation=()"
    assert res.headers.get("Cache-Control") == "no-store"

    flt = RedactingFilter()
    rec = logging.LogRecord("test", logging.INFO, "", 0, "uri=mongodb+srv://user:pass@cluster.mongodb.net/db Bearer secret_tok_123 api_key=xkeysib-12345", (), None)
    flt.filter(rec)
    assert "user:pass" not in rec.msg
    assert "secret_tok_123" not in rec.msg
    assert "xkeysib-12345" not in rec.msg


def test_cron_dry_run_and_unsubscribe_cancels_queued_and_freshness(monkeypatch):
    db = mongomock.MongoClient().db
    app = create_app("testing", db_override=db)
    app.config["CRON_DISPATCH_SECRET"] = "cron-secret-7c"
    client = app.test_client()

    now = datetime.now(timezone.utc)
    uid = db.users.insert_one({
        "name": "PhaseC Seeker",
        "email": "phasec_seeker@example.com",
        "email_normalized": "phasec_seeker@example.com",
        "role": "job_seeker",
        "status": "active",
        "created_at": now,
    }).inserted_id
    db.job_seeker_profiles.insert_one({
        "user_id": uid,
        "skills": ["Python", "SQL", "Flask"],
        "target_roles": ["Backend Engineer"],
        "preferred_locations": ["Bengaluru"],
    })
    prefs = get_or_create_preferences(db, uid)
    db.notification_preferences.update_one(
        {"user_id": uid},
        {"$set": {"job_alerts_email": True, "job_alert_frequency": "daily", "min_match_score": 10}},
    )

    # Insert one stale external job (45 days old) and one fresh external job (2 days old)
    stale_id = ObjectId()
    fresh_id = ObjectId()
    db.jobs.insert_many([
        {
            "_id": stale_id,
            "source": "jooble",
            "external_id": "stale-1",
            "title": "Stale Python Developer",
            "company_name": "Old Corp",
            "location": "Bengaluru",
            "required_skills": ["Python", "SQL"],
            "status": "active",
            "posted_at": now - timedelta(days=45),
        },
        {
            "_id": fresh_id,
            "source": "jooble",
            "external_id": "fresh-1",
            "title": "Fresh Python Flask Engineer",
            "company_name": "Fresh Corp",
            "location": "Bengaluru",
            "required_skills": ["Python", "Flask", "SQL"],
            "status": "active",
            "posted_at": now - timedelta(days=2),
        },
    ])

    brevo_calls = []
    monkeypatch.setattr(
        "app.services.notifications_service.send_transactional_email",
        lambda *a, **kw: brevo_calls.append(a) or (True, "msg-1", ""),
    )

    # 1. Dry-run cron dispatch must match fresh job without writing notifications/outbox or calling Brevo
    r_dry = client.post(
        "/api/v1/notifications/cron/dispatch",
        headers={"X-Cron-Secret": "cron-secret-7c"},
        json={"dry_run": True},
    )
    assert r_dry.status_code == 200
    data = r_dry.get_json()["data"]
    assert data["dry_run"] is True
    assert data["users_checked"] == 1
    assert data["total_matched"] == 1
    assert data["would_enqueue"] == 1
    assert db.notifications.count_documents({"recipient_id": uid}) == 0
    assert db.email_outbox.count_documents({"recipient_id": uid}) == 0
    assert len(brevo_calls) == 0

    # 2. Enqueue a pending job alert, then unsubscribe with valid token -> queued email must be cancelled
    enqueue_notification_email(
        db,
        {"_id": uid, "email": "phasec_seeker@example.com", "name": "PhaseC Seeker"},
        "job_alert",
        "Queued Alert",
        "<p>Test</p>",
        dedupe_key=f"job_alert:{uid}:queued-test",
    )
    assert db.email_outbox.count_documents({"recipient_id": uid, "status": "pending"}) == 1

    r_unsub = client.get(f"/api/v1/notifications/unsubscribe?token={prefs['unsubscribe_token']}")
    assert r_unsub.status_code == 302
    assert "unsubscribed=1" in r_unsub.headers["Location"]
    outbox_row = db.email_outbox.find_one({"dedupe_key": f"job_alert:{uid}:queued-test"})
    assert outbox_row["status"] == "unsubscribed"
    assert outbox_row["last_error"] == "disabled_by_user_preference"

    # 3. Direct generate_job_alerts_for_user with force=True & dry_run=True still only matches fresh job (1, not 2)
    with app.app_context():
        res_fresh = generate_job_alerts_for_user(
            db,
            {"_id": uid, "email": "phasec_seeker@example.com", "name": "PhaseC Seeker"},
            force=True,
            dry_run=True,
        )
    assert res_fresh["matched"] == 1


def test_bootstrap_admin_login_dashboard_and_isolation(monkeypatch):
    from app.utils import bootstrap_admin

    db = mongomock.MongoClient().db
    app = create_app("testing", db_override=db)

    class _DummyClient:
        def __init__(self, target_db):
            self._db = target_db
            self.admin = self

        def command(self, name):
            if name == "connectionStatus":
                return {"authInfo": {"authenticatedUsers": [{"user": "skillbridge_prod_user"}]}}
            return {"ok": 1}

        def __getitem__(self, _name):
            return self._db

    monkeypatch.setenv("MONGODB_URI", "mongodb+srv://unused.example.net")
    monkeypatch.setenv("MONGODB_DB_NAME", "skillbridge_pilot")
    monkeypatch.setenv("BOOTSTRAP_EXPECTED_DB", "skillbridge_pilot")
    monkeypatch.setenv("BOOTSTRAP_EXPECTED_DB_USER", "skillbridge_prod_user")
    monkeypatch.setenv("ADMIN_BOOTSTRAP_EMAIL", "Pilot.Admin@Example.com ")
    monkeypatch.setenv("ADMIN_BOOTSTRAP_PASSWORD", "AdminProd!2026")
    monkeypatch.setenv("ADMIN_BOOTSTRAP_NAME", "SkillBridge Admin")
    monkeypatch.setattr(bootstrap_admin, "create_mongo_client", lambda _uri: _DummyClient(db))

    assert bootstrap_admin.main() == 0
    # Re-running must not overwrite or duplicate
    assert bootstrap_admin.main() == 0
    assert db.users.count_documents({"role": "admin"}) == 1

    client = app.test_client()
    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": "pilot.admin@example.com", "password": "AdminProd!2026"},
    )
    assert r_login.status_code == 200
    assert r_login.get_json()["data"]["user"]["role"] == "admin"

    csrf_tok = r_login.get_json()["data"]["csrf_token"]

    r_ov = client.get("/api/v1/admin/overview")
    assert r_ov.status_code == 200

    # Cross-role isolation: admin cannot access job_seeker-only or recruiter-only endpoints
    assert client.post("/api/v1/notifications/job-alerts/run", headers={"X-CSRF-Token": csrf_tok}).status_code == 403
    assert client.get("/api/v1/recruiter/jobs").status_code == 403


def test_gemini_privacy_pii_and_region_fail_closed(monkeypatch):
    from app.intelligence import gemini_client

    db = mongomock.MongoClient().db
    app = create_app("testing", db_override=db)
    monkeypatch.setenv("GEMINI_API_KEY", "dummy-key-never-called")

    called = []
    monkeypatch.setattr(
        gemini_client.urllib.request,
        "urlopen",
        lambda *a, **kw: called.append(True),
    )

    with app.test_request_context("/api/v1/assistant/chat"):
        # Disabled by default server-side even when GEMINI_API_KEY is present
        p_off, m_off = gemini_client.plan_with_gemini(
            db, "job_seeker", "/seeker", "What jobs match my skills?", [], [],
            {"verified_18_plus": True, "verified_region_code": "IN"},
        )
        assert p_off is None and m_off == "external_ai_disabled"

        monkeypatch.setenv("GEMINI_EXTERNAL_ENABLED", "true")

        # Unknown age/region eligibility must fail closed even without restricted IP headers
        plan0, mode0 = gemini_client.plan_with_gemini(db, "job_seeker", "/seeker", "What jobs match my skills?", [], [], {})
        assert plan0 is None and mode0 == "eligibility_unverified_fallback"

        # Restricted region (EEA/UK/CH) must fail closed even with verified_18_plus=True
        plan, mode = gemini_client.plan_with_gemini(
            db, "job_seeker", "/seeker", "What jobs match my skills?", [], [],
            {"verified_18_plus": True, "verified_region_code": "DE"},
        )
        assert plan is None and mode == "region_restricted_fallback"

        # PII / confidential input must fail closed even when age and region are verified
        plan_pii, mode_pii = gemini_client.plan_with_gemini(
            db, "job_seeker", "/seeker", "My email is alice@example.com", [], [],
            {"verified_18_plus": True, "verified_region_code": "IN"},
        )
        assert plan_pii is None and mode_pii == "pii_fail_closed"

        plan2, mode2 = gemini_client.plan_with_gemini(
            db, "job_seeker", "/seeker", "Here is my aadhaar 1234 5678 9012", [], [],
            {"verified_18_plus": True, "verified_region_code": "IN"},
        )
        assert plan2 is None and mode2 == "pii_fail_closed"

    assert len(called) == 0


def test_job_alerts_external_updated_at_expiry_missing_and_dedupe(monkeypatch):
    db = mongomock.MongoClient().db
    app = create_app("testing", db_override=db)
    app.config["CRON_DISPATCH_SECRET"] = "cron-secret-7c"
    client = app.test_client()

    now = datetime.now(timezone.utc)
    uid = db.users.insert_one({
        "name": "ExtAlert Seeker",
        "email": "ext_alert@example.com",
        "email_normalized": "ext_alert@example.com",
        "role": "job_seeker",
        "status": "active",
        "created_at": now,
    }).inserted_id
    db.job_seeker_profiles.insert_one({
        "user_id": uid,
        "skills": ["Python", "Flask", "SQL"],
        "target_roles": ["Backend Engineer"],
        "preferred_locations": ["Bengaluru"],
    })
    get_or_create_preferences(db, uid)
    db.notification_preferences.update_one(
        {"user_id": uid},
        {"$set": {"job_alerts_email": True, "job_alert_frequency": "daily", "min_match_score": 10}},
    )

    db.jobs.insert_many([
        # 1. Recent Jooble-style external job: posted_at=None, updated_at=2 days ago, valid expires_at
        {
            "_id": ObjectId(),
            "source": "jooble_india",
            "external_id": "ext-recent-1",
            "title": "Recent Python Flask Developer",
            "company_name": "Recent Corp",
            "location": "Bengaluru",
            "required_skills": ["Python", "Flask", "SQL"],
            "status": "active",
            "posted_at": None,
            "updated_at": now - timedelta(days=2),
            "expires_at": now + timedelta(days=10),
        },
        # 2. Stale external job: posted_at=None, updated_at=45 days ago
        {
            "_id": ObjectId(),
            "source": "jooble_india",
            "external_id": "ext-stale-1",
            "title": "Stale Python Developer",
            "company_name": "Stale Corp",
            "location": "Bengaluru",
            "required_skills": ["Python", "SQL"],
            "status": "active",
            "posted_at": None,
            "updated_at": now - timedelta(days=45),
            "expires_at": now + timedelta(days=5),
        },
        # 3. Expired external job: recent updated_at, but expires_at in the past
        {
            "_id": ObjectId(),
            "source": "jooble_india",
            "external_id": "ext-expired-1",
            "title": "Expired Python Developer",
            "company_name": "Expired Corp",
            "location": "Bengaluru",
            "required_skills": ["Python", "SQL"],
            "status": "active",
            "posted_at": None,
            "updated_at": now - timedelta(days=1),
            "expires_at": now - timedelta(hours=1),
        },
        # 4. Missing both posted_at and updated_at
        {
            "_id": ObjectId(),
            "source": "jooble_india",
            "external_id": "ext-missing-1",
            "title": "Missing Dates Python Developer",
            "company_name": "Missing Corp",
            "location": "Bengaluru",
            "required_skills": ["Python", "SQL"],
            "status": "active",
            "posted_at": None,
            "updated_at": None,
            "expires_at": now + timedelta(days=10),
        },
    ])

    brevo_calls = []
    monkeypatch.setattr(
        "app.services.notifications_service.send_transactional_email",
        lambda *a, **kw: brevo_calls.append(a) or (True, "msg-ext", ""),
    )

    # Dry-run cron matches ONLY the 1 eligible recent external job (no DB writes, no emails)
    r_dry = client.post(
        "/api/v1/notifications/cron/dispatch",
        headers={"X-Cron-Secret": "cron-secret-7c"},
        json={"dry_run": True},
    )
    assert r_dry.status_code == 200
    d = r_dry.get_json()["data"]
    assert d["dry_run"] is True and d["total_matched"] == 1
    assert db.notifications.count_documents({"recipient_id": uid}) == 0
    assert db.email_outbox.count_documents({"recipient_id": uid}) == 0
    assert len(brevo_calls) == 0

    # Live run creates 1 alert & sends 1 email; 2nd run same day reports already_notified_today
    with app.app_context():
        user_doc = db.users.find_one({"_id": uid})
        res1 = generate_job_alerts_for_user(db, user_doc, force=True)
        assert res1["matched"] == 1 and res1["deduplicated"] is False and res1["reason"] == "matched"
        res2 = generate_job_alerts_for_user(db, user_doc, force=True)
        assert res2["matched"] == 1 and res2["deduplicated"] is True and res2["reason"] == "already_notified_today"
    assert len(brevo_calls) == 1


def test_job_alert_email_links_external_internal_and_missing_html(monkeypatch):
    db = mongomock.MongoClient().db
    app = create_app("testing", db_override=db)
    app.config["APP_PUBLIC_URL"] = "https://skillbridge-kohl-six.vercel.app"

    now = datetime.now(timezone.utc)
    uid = db.users.insert_one({
        "name": "EmailLinks Seeker",
        "email": "email_links@example.com",
        "email_normalized": "email_links@example.com",
        "role": "job_seeker",
        "status": "active",
        "created_at": now,
    }).inserted_id
    db.job_seeker_profiles.insert_one({
        "user_id": uid,
        "skills": ["Python", "Flask", "SQL"],
        "target_roles": ["Backend Engineer"],
        "preferred_locations": ["Bengaluru"],
    })
    get_or_create_preferences(db, uid)
    db.notification_preferences.update_one(
        {"user_id": uid},
        {"$set": {"job_alerts_email": True, "job_alert_frequency": "daily", "min_match_score": 10}},
    )

    internal_id = ObjectId()
    db.jobs.insert_many([
        {
            "_id": ObjectId(),
            "source": "jooble_india",
            "external_id": "ext-link-1",
            "title": "External Python Engineer",
            "company_name": "ExtCo",
            "location": "Bengaluru",
            "required_skills": ["Python", "Flask", "SQL"],
            "source_url": "https://in.jooble.org/desc/98765",
            "status": "active",
            "posted_at": None,
            "updated_at": now - timedelta(days=1),
            "expires_at": now + timedelta(days=10),
        },
        {
            "_id": internal_id,
            "source": "internal",
            "external_id": f"int-{internal_id}",
            "title": "Internal Flask Engineer",
            "company_name": "IntCo",
            "location": "Bengaluru",
            "required_skills": ["Python", "Flask", "SQL"],
            "status": "active",
            "posted_at": now - timedelta(days=1),
        },
        {
            "_id": ObjectId(),
            "source": "jooble_india",
            "external_id": "ext-bad-1",
            "title": "Unsafe <script>Python</script> Role",
            "company_name": "BadCo",
            "location": "Bengaluru",
            "required_skills": ["Python", "SQL"],
            "source_url": "http://insecure.example.com/job",
            "status": "active",
            "posted_at": None,
            "updated_at": now - timedelta(days=1),
            "expires_at": now + timedelta(days=10),
        },
    ])

    captured_html = []
    monkeypatch.setattr(
        "app.services.notifications_service.send_transactional_email",
        lambda to_email, to_name, subject, html_content, **kw: captured_html.append(html_content) or (True, "msg-links", ""),
    )

    with app.app_context():
        user_doc = db.users.find_one({"_id": uid})
        res = generate_job_alerts_for_user(db, user_doc, force=True)

    assert res["matched"] == 3 and len(captured_html) == 1
    body = captured_html[0]
    assert 'href="https://in.jooble.org/desc/98765"' in body
    assert ">Apply Now</a>" in body
    assert f'href="https://skillbridge-kohl-six.vercel.app/seeker/jobs?job_id={internal_id}"' in body
    assert ">View &amp; Apply Now</a>" in body
    assert "http://insecure.example.com/job" not in body
    assert "Direct application link unavailable or expired." in body
    assert "<script>" not in body
    assert "&lt;script&gt;Python&lt;/script&gt;" in body
    assert "/api/v1/notifications/unsubscribe?token=" in body


def test_google_oauth_next_path_validation():
    from app.api.auth import _sanitize_next_path

    assert _sanitize_next_path("/seeker/jobs?job_id=6789abcd", "job_seeker") == "/seeker/jobs?job_id=6789abcd"
    assert _sanitize_next_path("/recruiter/jobs", "recruiter") == "/recruiter/jobs"
    assert _sanitize_next_path("/admin/users", "admin") == "/admin/users"
    # Reject cross-origin, protocol-relative, backslash, auth loops, and cross-role paths
    assert _sanitize_next_path("https://evil.com/phish", "job_seeker") == ""
    assert _sanitize_next_path("//evil.com/phish", "job_seeker") == ""
    assert _sanitize_next_path("/\\evil.com", "job_seeker") == ""
    assert _sanitize_next_path("/auth?mode=login", "job_seeker") == ""
    assert _sanitize_next_path("/admin/users", "job_seeker") == ""
    assert _sanitize_next_path("/seeker/jobs", "recruiter") == ""

