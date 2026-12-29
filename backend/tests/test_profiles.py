def test_seeker_onboarding_and_privacy_isolation(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Priya Nair",
            "email": "priya@example.com",
            "password": "Password123",
            "role": "job_seeker",
        },
    )
    csrf = reg.get_json()["data"]["csrf_token"]

    # Default is private
    prof = client.get("/api/v1/users/me/profile")
    assert prof.status_code == 200
    assert prof.get_json()["data"]["visibility"] is False

    # Update onboarding with CSRF
    upd = client.patch(
        "/api/v1/users/me/profile",
        headers={"X-CSRF-Token": csrf},
        json={
            "career_stage": "fresher",
            "target_roles": ["Backend Developer", "Other"],
            "other_role": "Platform Engineer",
            "work_modes": ["remote", "hybrid"],
            "skills": ["Python", "Flask", "MongoDB"],
            "availability_date": "2027-01-15",
            "onboarding_completed": True,
        },
    )
    assert upd.status_code == 200
    pdata = upd.get_json()["data"]
    assert pdata["career_stage"] == "fresher"
    assert pdata["onboarding_completed"] is True
    assert pdata["other_role"] == "Platform Engineer"

    # Opt in to recruiter discovery
    priv = client.patch(
        "/api/v1/users/me/privacy",
        headers={"X-CSRF-Token": csrf},
        json={"visibility": True},
    )
    assert priv.status_code == 200
    assert priv.get_json()["data"]["visibility"] is True

    # Seeker cannot access recruiter endpoint
    rec_check = client.get("/api/v1/recruiter/company")
    assert rec_check.status_code == 403
