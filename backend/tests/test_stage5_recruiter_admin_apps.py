from datetime import datetime, timezone
from app.security.passwords import hash_password


def _provision_admin(mock_db, email="admin_s5@example.com"):
    now = datetime.now(timezone.utc)
    res = mock_db.users.insert_one({
        "name": "Stage5 Admin",
        "email": email,
        "email_normalized": email,
        "password_hash": hash_password("AdminPass123!"),
        "role": "admin",
        "status": "active",
        "email_verified": True,
        "created_at": now,
        "updated_at": now,
    })
    return res.inserted_id


def _login(client, email, password):
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.get_json()["data"]["csrf_token"]


def _register(client, name, email, role="job_seeker", company_name="Acme Corp"):
    payload = {"name": name, "email": email, "password": "Password123", "role": role}
    if role == "recruiter":
        payload["company_name"] = company_name
    res = client.post("/api/v1/auth/register", json=payload)
    assert res.status_code == 201
    return res.get_json()["data"]["csrf_token"], res.get_json()["data"]["user"]["id"]


def test_recruiter_verification_workflow_and_rbac(app, client, mock_db):
    _provision_admin(mock_db)
    csrf_rec, rec_uid = _register(client, "Rec One", "rec1@example.com", role="recruiter", company_name="TechNova")

    # Pending recruiter blocked from posting jobs
    blocked = client.post("/api/v1/recruiter/jobs", headers={"X-CSRF-Token": csrf_rec}, json={"title": "Py Dev", "description": "Build APIs"})
    assert blocked.status_code == 403

    # Seeker/Recruiter blocked from admin endpoints
    assert client.get("/api/v1/admin/overview").status_code == 403
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_rec})

    # Admin requests correction -> recruiter updates -> admin approves
    csrf_adm = _login(client, "admin_s5@example.com", "AdminPass123!")
    req_corr = client.patch(
        f"/api/v1/admin/recruiters/{rec_uid}/verification",
        headers={"X-CSRF-Token": csrf_adm},
        json={"verification_status": "correction_requested", "correction_reason": "Add website"},
    )
    assert req_corr.status_code == 200
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_adm})

    csrf_rec = _login(client, "rec1@example.com", "Password123")
    upd = client.patch(
        "/api/v1/recruiter/company",
        headers={"X-CSRF-Token": csrf_rec},
        json={"company_name": "TechNova", "company_website": "https://technova.example.com"},
    )
    assert upd.status_code == 200 and upd.get_json()["data"]["verification_status"] == "pending"
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_rec})

    csrf_adm = _login(client, "admin_s5@example.com", "AdminPass123!")
    app_res = client.patch(
        f"/api/v1/admin/recruiters/{rec_uid}/verification",
        headers={"X-CSRF-Token": csrf_adm},
        json={"verification_status": "approved"},
    )
    assert app_res.status_code == 200
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_adm})

    # Approved recruiter can now publish job & it appears in Job Explorer
    csrf_rec = _login(client, "rec1@example.com", "Password123")
    job_res = client.post(
        "/api/v1/recruiter/jobs",
        headers={"X-CSRF-Token": csrf_rec},
        json={"title": "Senior Python Engineer", "location": "Bengaluru", "required_skills": ["Python", "SQL"], "description": "Build Flask microservices."},
    )
    assert job_res.status_code == 201
    jid = job_res.get_json()["data"]["id"]

    exp = client.get("/api/v1/jobs?q=Senior+Python+Engineer").get_json()["data"]["items"]
    assert any(j["id"] == jid and j["source"] == "internal" for j in exp)


def test_consent_candidate_discovery_applications_and_isolation(app, client, mock_db):
    _provision_admin(mock_db, "admin_s5b@example.com")
    csrf_r1, r1_uid = _register(client, "Rec A", "reca@example.com", role="recruiter", company_name="Alpha")
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_r1})
    csrf_r2, r2_uid = _register(client, "Rec B", "recb@example.com", role="recruiter", company_name="Beta")
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_r2})

    csrf_adm = _login(client, "admin_s5b@example.com", "AdminPass123!")
    client.patch(f"/api/v1/admin/recruiters/{r1_uid}/verification", headers={"X-CSRF-Token": csrf_adm}, json={"verification_status": "approved"})
    client.patch(f"/api/v1/admin/recruiters/{r2_uid}/verification", headers={"X-CSRF-Token": csrf_adm}, json={"verification_status": "approved"})
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_adm})

    # Seeker 1: private (visibility=False); Seeker 2: opted-in (visibility=True) with Python & SQL
    csrf_s1, _ = _register(client, "Private Seeker", "priv@example.com")
    client.patch("/api/v1/users/me/profile", headers={"X-CSRF-Token": csrf_s1}, json={"skills": ["Python", "SQL"], "visibility": False})
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_s1})

    csrf_s2, _ = _register(client, "Opted Seeker", "opt@example.com")
    client.patch("/api/v1/users/me/profile", headers={"X-CSRF-Token": csrf_s2}, json={"skills": ["Python", "SQL"], "visibility": True})
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_s2})

    # Recruiter A posts job -> discovers ONLY Opted Seeker (never Private Seeker)
    csrf_r1 = _login(client, "reca@example.com", "Password123")
    jid = client.post(
        "/api/v1/recruiter/jobs",
        headers={"X-CSRF-Token": csrf_r1},
        json={"title": "Python Backend Dev", "required_skills": ["Python", "SQL"], "description": "Python and SQL services."},
    ).get_json()["data"]["id"]

    cands = client.get(f"/api/v1/recruiter/jobs/{jid}/candidates").get_json()["data"]["items"]
    names = [c["display_name"] for c in cands]
    assert "Opted Seeker" in names and "Private Seeker" not in names
    assert cands[0]["match_score"] > 0
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_r1})

    # External job apply rejected; internal job apply succeeds once, duplicate returns 409
    ext_id = str(mock_db.jobs.insert_one({"source": "jooble", "external_id": "ext-1", "title": "Ext Job", "status": "active"}).inserted_id)
    csrf_s2 = _login(client, "opt@example.com", "Password123")
    assert client.post("/api/v1/applications", headers={"X-CSRF-Token": csrf_s2}, json={"job_id": ext_id}).status_code == 400
    app_res = client.post("/api/v1/applications", headers={"X-CSRF-Token": csrf_s2}, json={"job_id": jid, "cover_note": "Excited to apply"})
    assert app_res.status_code == 201
    app_id = app_res.get_json()["data"]["id"]
    assert client.post("/api/v1/applications", headers={"X-CSRF-Token": csrf_s2}, json={"job_id": jid}).status_code == 409
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_s2})

    # Cross-recruiter isolation: Recruiter B cannot view/update Recruiter A's job or application
    csrf_r2 = _login(client, "recb@example.com", "Password123")
    assert client.get(f"/api/v1/recruiter/jobs/{jid}/applications").status_code == 404
    assert client.patch(f"/api/v1/applications/{app_id}/status", headers={"X-CSRF-Token": csrf_r2}, json={"status": "shortlisted"}).status_code == 404
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_r2})

    # Recruiter A updates application to interview -> Seeker gets notification
    csrf_r1 = _login(client, "reca@example.com", "Password123")
    st_upd = client.patch(
        f"/api/v1/applications/{app_id}/status",
        headers={"X-CSRF-Token": csrf_r1},
        json={"status": "interview", "interview_details": "2 Jan 2027, 11:00 AM IST"},
    )
    assert st_upd.status_code == 200
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_r1})

    csrf_s2 = _login(client, "opt@example.com", "Password123")
    notifs = client.get("/api/v1/notifications").get_json()["data"]["items"]
    assert any("2 Jan 2027" in n["message"] for n in notifs)


def test_admin_catalog_and_user_moderation(app, client, mock_db):
    _provision_admin(mock_db, "admin_s5c@example.com")
    csrf_u, uid = _register(client, "Mod User", "moduser@example.com")
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_u})

    csrf_adm = _login(client, "admin_s5c@example.com", "AdminPass123!")
    # Add role & question via Admin API -> immediately available in Stage 4 catalog
    assert client.post("/api/v1/admin/catalog/roles", headers={"X-CSRF-Token": csrf_adm}, json={"role_name": "Go Developer", "industry": "Software & IT", "required_skills": ["Go", "SQL"]}).status_code == 201
    assert client.post("/api/v1/admin/catalog/questions", headers={"X-CSRF-Token": csrf_adm}, json={"skill": "Go", "difficulty": "medium", "question": "What keyword starts a goroutine?", "options": ["async", "go", "spawn", "thread"], "correct_index": 1, "explanation": "`go fn()` launches a goroutine."}).status_code == 201

    cat = client.get("/api/v1/skills/catalog").get_json()["data"]
    assert "Go Developer" in cat["roles"] and "Go" in cat["assessment_supported_skills"]

    # Suspend user -> audit logged & cannot suspend self
    assert client.patch(f"/api/v1/admin/users/{uid}/status", headers={"X-CSRF-Token": csrf_adm}, json={"status": "suspended"}).status_code == 200
    assert len(client.get("/api/v1/admin/audit").get_json()["data"]["items"]) >= 3

    # Admin overview analytics aggregations
    ov = client.get("/api/v1/admin/overview?days=7").get_json()["data"]
    assert ov["days"] == "7"
    assert len(ov["registration_trend"]) >= 1
    assert "applied" in ov["applications_by_status"]
    assert isinstance(ov["jobs_by_industry"], list)
