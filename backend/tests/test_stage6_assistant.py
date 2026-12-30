from datetime import datetime, timedelta, timezone
from bson import ObjectId


def _csrf_headers(client):
    c = client.get_cookie("sb_csrf")
    return {"X-CSRF-Token": c.value if c else ""}


def _register_and_login(client, name, email, role, company_name=None):
    payload = {"name": name, "email": email, "password": "Password!2026", "role": role}
    if company_name:
        payload["company_name"] = company_name
    r = client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201, r.get_json()
    return r.get_json()["data"]["user"]


def test_stage6_seeker_personalization_followup_and_isolation(app, mock_db):
    db = mock_db
    c1 = app.test_client()
    c2 = app.test_client()

    u1 = _register_and_login(c1, "Seeker One", "s6.seeker1@example.com", "job_seeker")
    _register_and_login(c2, "Seeker Two", "s6.seeker2@example.com", "job_seeker")
    uid1 = ObjectId(u1["id"])

    now = datetime.now(timezone.utc)
    # Seed genuine ATS, skill gap, and active job for Seeker One
    db.job_seeker_profiles.update_one(
        {"user_id": uid1},
        {"$set": {"skills": ["Python", "SQL"], "target_roles": ["Data Analyst"]}},
    )
    db.ats_evaluations.insert_one({
        "owner_id": uid1,
        "mode": "general",
        "overall_score": 81.5,
        "missing_keywords": ["Tableau", "Statistics"],
        "suggestions": [{"text": "Add measurable outcomes to project bullets"}],
        "created_at": now,
    })
    job_id = db.jobs.insert_one({
        "source": "internal",
        "external_id": "s6-job-1",
        "title": "Junior Data Analyst",
        "company_name": "DataCraft",
        "location": "Bengaluru",
        "required_skills": ["Python", "SQL"],
        "status": "active",
        "posted_at": now,
    }).inserted_id

    # 1. Ask about ATS score
    r1 = c1.post("/api/v1/assistant/chat", json={"message": "Explain my latest ATS score"}, headers=_csrf_headers(c1))
    assert r1.status_code == 200
    d1 = r1.get_json()["data"]
    conv_id = d1["conversation"]["id"]
    assert "81.5/100" in d1["assistant_message"]["text"]
    assert d1["assistant_message"]["intent"] == "get_ats_summary"

    # 2. Ask for job recommendations
    r2 = c1.post(
        "/api/v1/assistant/chat",
        json={"conversation_id": conv_id, "message": "Recommend jobs that match my skills"},
        headers=_csrf_headers(c1),
    )
    assert r2.status_code == 200
    assert "Junior Data Analyst" in r2.get_json()["data"]["assistant_message"]["text"]

    # 3. Follow-up action proposal ("Save this job") -> requires confirmation, does NOT save immediately
    r3 = c1.post(
        "/api/v1/assistant/chat",
        json={"conversation_id": conv_id, "message": "Save this job"},
        headers=_csrf_headers(c1),
    )
    assert r3.status_code == 200
    proposal = r3.get_json()["data"]["assistant_message"]["action_proposal"]
    assert proposal is not None
    assert proposal["action_name"] == "save_job"
    assert proposal["status"] == "pending"
    assert db.saved_jobs.count_documents({"user_id": uid1, "job_id": job_id}) == 0

    # 4. Cross-user cannot confirm Seeker One's nonce or read/delete Seeker One's conversation
    r_cross_confirm = c2.post(
        "/api/v1/assistant/actions/confirm",
        json={"nonce": proposal["nonce"]},
        headers=_csrf_headers(c2),
    )
    assert r_cross_confirm.status_code == 404

    r_cross_conv = c2.get(f"/api/v1/assistant/conversations/{conv_id}")
    assert r_cross_conv.status_code == 404

    r_cross_del = c2.delete(f"/api/v1/assistant/conversations/{conv_id}", headers=_csrf_headers(c2))
    assert r_cross_del.status_code == 404

    # 5. Seeker One confirms -> executes once, replay returns 409
    r_ok = c1.post(
        "/api/v1/assistant/actions/confirm",
        json={"nonce": proposal["nonce"]},
        headers=_csrf_headers(c1),
    )
    assert r_ok.status_code == 200
    assert db.saved_jobs.count_documents({"user_id": uid1, "job_id": job_id}) == 1

    r_replay = c1.post(
        "/api/v1/assistant/actions/confirm",
        json={"nonce": proposal["nonce"]},
        headers=_csrf_headers(c1),
    )
    assert r_replay.status_code == 409

    # 6. Delete conversation cleans messages & confirmations
    r_del = c1.delete(f"/api/v1/assistant/conversations/{conv_id}", headers=_csrf_headers(c1))
    assert r_del.status_code == 200
    assert db.ai_messages.count_documents({"conversation_id": ObjectId(conv_id)}) == 0


def test_stage6_recruiter_and_admin_safety_and_honest_fallback(app, mock_db):
    db = mock_db
    c_rec = app.test_client()
    c_adm = app.test_client()

    u_rec = _register_and_login(c_rec, "Rec Six", "s6.rec@example.com", "recruiter", "Acme Six")
    rec_uid = ObjectId(u_rec["id"])

    # Create admin directly in DB (public registration forbidden)
    from app.security.passwords import hash_password
    adm_uid = db.users.insert_one({
        "name": "Admin Six",
        "email_normalized": "s6.admin@example.com",
        "password_hash": hash_password("Password!2026"),
        "role": "admin",
        "status": "active",
        "created_at": datetime.now(timezone.utc),
    }).inserted_id
    r_adm_login = c_adm.post("/api/v1/auth/login", json={"email": "s6.admin@example.com", "password": "Password!2026"})
    assert r_adm_login.status_code == 200

    # Pending recruiter cannot trigger candidate discovery
    r_cand = c_rec.post(
        "/api/v1/assistant/chat",
        json={"message": "Find consented candidates matching my job"},
        headers=_csrf_headers(c_rec),
    )
    assert r_cand.status_code == 200
    assert "approved" in r_cand.get_json()["data"]["assistant_message"]["text"].lower()

    # Unsupported question returns honest fallback
    r_unsup = c_rec.post(
        "/api/v1/assistant/chat",
        json={"message": "What is the weather on Mars tomorrow?"},
        headers=_csrf_headers(c_rec),
    )
    assert r_unsup.status_code == 200
    assert r_unsup.get_json()["data"]["assistant_message"]["intent"] == "unsupported_or_ambiguous"

    # Admin checks pending recruiter queue -> proposes verify_recruiter -> confirms
    r_q = c_adm.post(
        "/api/v1/assistant/chat",
        json={"message": "Which recruiters are waiting for verification?"},
        headers=_csrf_headers(c_adm),
    )
    assert r_q.status_code == 200
    conv_id = r_q.get_json()["data"]["conversation"]["id"]
    assert "Acme Six" in r_q.get_json()["data"]["assistant_message"]["text"]

    r_prop = c_adm.post(
        "/api/v1/assistant/chat",
        json={"conversation_id": conv_id, "message": "Approve the pending recruiter request"},
        headers=_csrf_headers(c_adm),
    )
    assert r_prop.status_code == 200
    prop = r_prop.get_json()["data"]["assistant_message"]["action_proposal"]
    assert prop["action_name"] == "verify_recruiter"

    r_exec = c_adm.post(
        "/api/v1/assistant/actions/confirm",
        json={"nonce": prop["nonce"]},
        headers=_csrf_headers(c_adm),
    )
    assert r_exec.status_code == 200
    rec_doc = db.recruiter_profiles.find_one({"user_id": rec_uid})
    assert rec_doc["verification_status"] == "approved"
    assert adm_uid is not None


def test_stage6_ats_sync_dashboard_and_natural_followups(app, mock_db):
    db = mock_db
    c = app.test_client()
    u = _register_and_login(c, "Sync Seeker", "s6.sync@example.com", "job_seeker")
    uid = ObjectId(u["id"])
    now = datetime.now(timezone.utc)

    # Exact ats.py schema uses total_score (not overall_score)
    db.ats_evaluations.insert_one({
        "owner_id": uid,
        "resume_name": "Resume_v2.pdf",
        "mode": "general",
        "target_role": "",
        "rubric_version": "1.1.0",
        "total_score": 76.4,
        "criteria": [
            {"label": "Formatting & Readability", "weighted_score": 21.0, "weight": 25},
            {"label": "Skills Presentation", "weighted_score": 12.0, "weight": 15},
        ],
        "missing_keywords": ["Docker"],
        "suggestions": [{"text": "Quantify project impact with numbers"}],
        "created_at": now,
    })

    # 1. Dashboard returns 76.4 (never null%)
    r_dash = c.get("/api/v1/users/me/dashboard")
    assert r_dash.status_code == 200
    dash = r_dash.get_json()["data"]
    assert dash["latest_ats"]["score"] == 76.4
    assert dash["ats_trend"][0]["score"] == 76.4

    # 2. Assistant returns 76.4/100 and Resume_v2.pdf (never None/100)
    r_chat = c.post(
        "/api/v1/assistant/chat",
        json={"message": "What is my resume ATS score right now?", "current_page": "/seeker"},
        headers=_csrf_headers(c),
    )
    assert r_chat.status_code == 200
    d_chat = r_chat.get_json()["data"]
    conv_id = d_chat["conversation"]["id"]
    assert "76.4/100" in d_chat["assistant_message"]["text"]
    assert "Resume_v2.pdf" in d_chat["assistant_message"]["text"]

    # 3. Natural follow-up resolves contextually to ATS breakdown (not greeting)
    r_follow = c.post(
        "/api/v1/assistant/chat",
        json={"conversation_id": conv_id, "message": "why?", "current_page": "/seeker"},
        headers=_csrf_headers(c),
    )
    assert r_follow.status_code == 200
    assert "Formatting & Readability" in r_follow.get_json()["data"]["assistant_message"]["text"]

    # 4. Page-aware guidance
    r_page = c.post(
        "/api/v1/assistant/chat",
        json={"conversation_id": conv_id, "message": "How does this page work?", "current_page": "/seeker/ats"},
        headers=_csrf_headers(c),
    )
    assert r_page.status_code == 200
    assert "ATS Checker" in r_page.get_json()["data"]["assistant_message"]["text"]

    # 5. Unfamiliar out-of-scope question does not repeat greeting
    r_unfam = c.post(
        "/api/v1/assistant/chat",
        json={"conversation_id": conv_id, "message": "Can you book a flight ticket to Mumbai?"},
        headers=_csrf_headers(c),
    )
    assert r_unfam.status_code == 200
    msg_unfam = r_unfam.get_json()["data"]["assistant_message"]
    assert msg_unfam["intent"] == "unsupported_or_ambiguous"
    assert "Hi Sync Seeker" not in msg_unfam["text"]


def test_stage6_jobs_matching_skills_multi_intent_and_gemini_privacy_quota(app, mock_db, monkeypatch):
    import json
    from app.intelligence import gemini_client
    from app.intelligence.gemini_client import sanitize_non_pii_prompt

    gemini_client._RPM_BUCKETS.clear()
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    db = mock_db
    c = app.test_client()
    u = _register_and_login(c, "Hybrid Seeker", "s6.hybrid@example.com", "job_seeker")
    uid = ObjectId(u["id"])
    now = datetime.now(timezone.utc)

    db.job_seeker_profiles.update_one(
        {"user_id": uid},
        {"$set": {"skills": ["Python", "SQL"], "target_roles": ["Backend Engineer"]}},
    )
    db.ats_evaluations.insert_one({
        "owner_id": uid,
        "resume_name": "Hybrid_CV.pdf",
        "mode": "general",
        "total_score": 84.2,
        "created_at": now,
    })
    db.jobs.insert_one({
        "source": "internal",
        "external_id": "s6-hyb-1",
        "title": "Python SQL Engineer",
        "company_name": "HybTech",
        "location": "Bengaluru",
        "required_skills": ["Python", "SQL"],
        "status": "active",
        "posted_at": now,
    })

    # 1. "jobs matching my skills" MUST return ranked jobs, NOT profile status
    r_jobs = c.post(
        "/api/v1/assistant/chat",
        json={"message": "What jobs are matching my skills?"},
        headers=_csrf_headers(c),
    )
    assert r_jobs.status_code == 200
    txt_jobs = r_jobs.get_json()["data"]["assistant_message"]["text"]
    assert "Python SQL Engineer" in txt_jobs
    assert "Your Profile & Resume Status" not in txt_jobs

    # 2. Multi-request in a single question ("ATS score AND jobs matching my skills")
    r_multi = c.post(
        "/api/v1/assistant/chat",
        json={"message": "What is my ATS score and find jobs matching my skills"},
        headers=_csrf_headers(c),
    )
    assert r_multi.status_code == 200
    txt_multi = r_multi.get_json()["data"]["assistant_message"]["text"]
    assert "84.2/100" in txt_multi
    assert "Python SQL Engineer" in txt_multi

    # 3. PII redaction check
    redacted = sanitize_non_pii_prompt("My email is alice@example.com and phone +91 9876543210")
    assert "alice@example.com" not in redacted
    assert "9876543210" not in redacted

    # 4. Gemini 3.5 Flash-Lite hybrid routing + quota tracking + fallback on exhaustion
    monkeypatch.setenv("GEMINI_EXTERNAL_ENABLED", "true")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key-not-real")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setenv("GEMINI_DAILY_LIMIT", "1")

    class _FakeResp:
        def __init__(self, payload):
            self._data = json.dumps(payload).encode("utf-8")
        def read(self):
            return self._data
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return False

    def _fake_urlopen(req, timeout=6.0):
        return _FakeResp({
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": json.dumps({
                            "tools": ["get_job_recommendations"],
                            "action": None,
                            "clarification": None,
                            "career_guidance": None,
                        })
                    }]
                }
            }]
        })

    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen)
    monkeypatch.setattr("app.intelligence.gemini_client._is_eligible_for_free_tier", lambda _flags=None: (True, "ok"))

    r_gem = c.post(
        "/api/v1/assistant/chat",
        json={"message": "Can you look for openings suited to me?"},
        headers=_csrf_headers(c),
    )
    assert r_gem.status_code == 200
    d_gem = r_gem.get_json()["data"]["assistant_message"]
    assert d_gem["provider_mode"] == "gemini:gemini-3.5-flash-lite"
    assert "Python SQL Engineer" in d_gem["text"]

    # 5. Next request hits daily limit=1 -> seamlessly falls back to local_sie
    r_fb = c.post(
        "/api/v1/assistant/chat",
        json={"message": "Find jobs matching my skills"},
        headers=_csrf_headers(c),
    )
    assert r_fb.status_code == 200
    d_fb = r_fb.get_json()["data"]["assistant_message"]
    assert d_fb["provider_mode"] == "local_sie"
    assert "Python SQL Engineer" in d_fb["text"]

