def test_public_admin_registration_rejected(client):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Evil Admin",
            "email": "evil@example.com",
            "password": "Password123",
            "role": "admin",
        },
    )
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "FORBIDDEN_ROLE"


def test_register_login_csrf_and_logout_flow(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Asha Seeker",
            "email": "asha@example.com",
            "password": "Password123",
            "role": "job_seeker",
        },
    )
    assert reg.status_code == 201
    data = reg.get_json()["data"]
    assert data["user"]["role"] == "job_seeker"
    assert data["user"]["profile"]["visibility"] is False
    csrf = data["csrf_token"]

    # Duplicate email returns 409
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Asha Two",
            "email": "ASHA@example.com",
            "password": "Password123",
            "role": "job_seeker",
        },
    )
    assert dup.status_code == 409

    # Logout without CSRF fails
    bad_logout = client.post("/api/v1/auth/logout")
    assert bad_logout.status_code == 403
    assert bad_logout.get_json()["error"]["code"] == "CSRF_MISSING"

    # Logout with CSRF succeeds and revokes session
    good_logout = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
    assert good_logout.status_code == 200

    me_after = client.get("/api/v1/auth/me")
    assert me_after.status_code == 401


def test_generic_login_error_and_nosql_rejection(client):
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "Password123"},
    )
    assert bad_login.status_code == 401
    assert bad_login.get_json()["error"]["code"] == "INVALID_CREDENTIALS"

    inj = client.post(
        "/api/v1/auth/login",
        json={"email": {"$ne": ""}, "password": "Password123"},
    )
    assert inj.status_code == 400


def test_pending_recruiter_restricted_from_jobs(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Ravi Recruiter",
            "email": "ravi@company.com",
            "password": "Password123",
            "role": "recruiter",
            "company_name": "Acme Tech",
        },
    )
    assert reg.status_code == 201
    assert reg.get_json()["data"]["user"]["profile"]["verification_status"] == "pending"

    company = client.get("/api/v1/recruiter/company")
    assert company.status_code == 200

    jobs = client.get("/api/v1/recruiter/jobs")
    assert jobs.status_code == 403
    assert jobs.get_json()["error"]["code"] == "RECRUITER_NOT_APPROVED"


def test_unconfigured_oauth_and_email_report_honestly(client):
    g_resp = client.get("/api/v1/auth/google/start")
    assert g_resp.status_code == 503
    assert g_resp.get_json()["error"]["code"] == "INTEGRATION_UNCONFIGURED"

    e_resp = client.post("/api/v1/auth/forgot-password", json={"email": "a@b.com"})
    assert e_resp.status_code == 503
    assert e_resp.get_json()["error"]["code"] == "INTEGRATION_UNCONFIGURED"
