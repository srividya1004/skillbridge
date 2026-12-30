from datetime import datetime, timezone


def _register_seeker(client, name, email):
    res = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "Password123", "role": "job_seeker"},
    )
    assert res.status_code == 201
    return res.get_json()["data"]["csrf_token"]


def test_skill_gaps_multi_industry_without_resume_and_partial_job(app, client, mock_db):
    csrf = _register_seeker(client, "Seeker Gap", "gap@example.com")
    client.patch(
        "/api/v1/users/me/profile",
        headers={"X-CSRF-Token": csrf},
        json={"skills": ["Python", "SQL", "Microsoft Excel"], "target_roles": ["Backend Python Developer"]},
    )

    # 1. Software role without resume -> matches Python & SQL, misses Flask/REST API/Git
    g1 = client.post("/api/v1/skills/gaps", headers={"X-CSRF-Token": csrf}, json={"target_role": "Backend Python Developer"})
    assert g1.status_code == 201
    d1 = g1.get_json()["data"]
    assert d1["readiness_score"] is not None and d1["readiness_score"] > 0
    assert any(m["skill"] == "Python" for m in d1["matching_skills"])
    assert any(m["skill"] == "Flask" for m in d1["missing_required"])
    assert any("No resume analyzed yet" in lim for lim in d1["limitations"])

    # 2. Digital Marketing role with same profile -> 0% readiness
    g2 = client.post("/api/v1/skills/gaps", headers={"X-CSRF-Token": csrf}, json={"target_role": "Digital Marketing Specialist"})
    assert g2.status_code == 201
    d2 = g2.get_json()["data"]
    assert d2["readiness_score"] == 0.0

    # 3. Partial external job snippet without explicit skills -> honest None readiness + limitation
    jid = mock_db.jobs.insert_one({
        "source": "jooble",
        "external_id": "partial-99",
        "title": "Marketing Coordinator",
        "company_name": "Acme",
        "location": "Bengaluru",
        "industry": "Marketing & Business",
        "is_partial_snippet": True,
        "required_skills": [],
        "preferred_skills": [],
        "status": "active",
        "posted_at": None,
        "updated_at": datetime.now(timezone.utc),
    }).inserted_id

    g3 = client.post("/api/v1/skills/gaps", headers={"X-CSRF-Token": csrf}, json={"job_id": str(jid)})
    assert g3.status_code == 201
    d3 = g3.get_json()["data"]
    assert d3["readiness_score"] is None
    assert any("partial summary" in lim.lower() for lim in d3["limitations"])


def test_roadmap_prerequisites_and_progress_persistence(app, client):
    csrf = _register_seeker(client, "Roadmap User", "road@example.com")
    # Profile has Git, missing Python, Flask, Docker, Kubernetes -> Python must come before Flask; Docker before Kubernetes
    client.patch(
        "/api/v1/users/me/profile",
        headers={"X-CSRF-Token": csrf},
        json={"skills": ["Git", "SQL"]},
    )

    rm1 = client.post("/api/v1/roadmaps", headers={"X-CSRF-Token": csrf}, json={"target_role": "Backend Python Developer"})
    assert rm1.status_code == 201
    milestones = rm1.get_json()["data"]["milestones"]
    skills_order = [m["skill"] for m in milestones]
    assert "Python" in skills_order and "Flask" in skills_order
    assert skills_order.index("Python") < skills_order.index("Flask")

    # Mark Python completed
    py_key = next(m["milestone_key"] for m in milestones if m["skill"] == "Python")
    upd = client.patch(f"/api/v1/learning/progress/{py_key}", headers={"X-CSRF-Token": csrf}, json={"status": "completed"})
    assert upd.status_code == 200

    # Regenerate roadmap -> Python stays completed
    rm2 = client.post("/api/v1/roadmaps", headers={"X-CSRF-Token": csrf}, json={"target_role": "Backend Python Developer"})
    assert rm2.status_code == 201
    m2 = next(m for m in rm2.get_json()["data"]["milestones"] if m["skill"] == "Python")
    assert m2["status"] == "completed"


def test_learning_hub_free_priority_and_progress(app, client):
    csrf = _register_seeker(client, "Learner", "learn@example.com")
    res = client.get("/api/v1/learning/resources?skill=Python&free_only=1")
    assert res.status_code == 200
    items = res.get_json()["data"]["items"]
    assert len(items) >= 1
    assert all(i["is_free"] and i["link_verified"] for i in items)

    key = items[0]["item_key"]
    assert client.patch(f"/api/v1/learning/progress/{key}", headers={"X-CSRF-Token": csrf}, json={"status": "in_progress"}).status_code == 200
    prog = client.get("/api/v1/learning/progress").get_json()["data"]["items"]
    assert any(p["item_key"] == key and p["status"] == "in_progress" for p in prog)


def test_adaptive_assessment_no_answer_leak_scoring_and_isolation(app, client):
    from app.api.career_dev import _proficiency_label
    from app.intelligence.career_dev import QUESTION_BANK, get_supported_assessment_skills

    # Verify expanded 12-question bank per supported skill & minimum evidence rule
    for sk in get_supported_assessment_skills():
        assert len([q for q in QUESTION_BANK if q["skill"] == sk]) >= 12
    assert _proficiency_label(100.0, 1) == "Insufficient Evidence"

    csrf_a = _register_seeker(client, "Assess A", "assess_a@example.com")

    # Unsupported skill -> honest 404
    bad = client.post("/api/v1/assessments/start", headers={"X-CSRF-Token": csrf_a}, json={"skill": "Underwater Basket Weaving"})
    assert bad.status_code == 404

    # Start Python assessment -> 10 questions, starts medium, no correct_index leaked
    st = client.post("/api/v1/assessments/start", headers={"X-CSRF-Token": csrf_a}, json={"skill": "Python"})
    assert st.status_code == 201
    start_data = st.get_json()["data"]
    aid = start_data["attempt_id"]
    assert start_data["total_questions"] == 10
    assert start_data["current_difficulty"] == "medium"
    assert "correct_index" not in start_data["question"]
    assert "explanation" not in start_data["question"]

    # Answer all questions using server-side ground truth in test only, verifying difficulty rises on correct
    cur_q = start_data["question"]
    completed = False
    seen_qids = {cur_q["id"]}
    for step in range(start_data["total_questions"]):
        truth = next(q for q in QUESTION_BANK if q["id"] == cur_q["id"])
        ans = client.post(
            f"/api/v1/assessments/{aid}/answer",
            headers={"X-CSRF-Token": csrf_a},
            json={"selected_index": truth["correct_index"]},
        )
        assert ans.status_code == 200
        ad = ans.get_json()["data"]
        assert ad["last_feedback"]["is_correct"] is True
        if ad["completed"]:
            completed = True
            assert ad["score_pct"] == 100.0
            assert ad["proficiency_label"] == "Strong"
            break
        cur_q = ad["question"]
        assert cur_q["id"] not in seen_qids
        seen_qids.add(cur_q["id"])
        if step == 0:
            assert ad["current_difficulty"] == "hard"

    assert completed is True

    # Gap analyzer now distinguishes Python as assessment_verified
    gap = client.post("/api/v1/skills/gaps", headers={"X-CSRF-Token": csrf_a}, json={"target_role": "Backend Python Developer"}).get_json()["data"]
    py_match = next(m for m in gap["matching_skills"] if m["skill"] == "Python")
    assert py_match["evidence_type"] == "assessment_verified" and py_match["assessment_score"] == 100.0

    # Cross-user isolation: User B cannot view User A's assessment result
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_a})
    _register_seeker(client, "Assess B", "assess_b@example.com")
    assert client.get(f"/api/v1/assessments/{aid}/result").status_code == 404


def test_company_and_industry_insights_sample_and_limitations(app, client, mock_db):
    _register_seeker(client, "Insights User", "insights@example.com")
    now = datetime.now(timezone.utc)
    mock_db.jobs.insert_many([
        {
            "source": "internal",
            "external_id": "ins-1",
            "title": "Python Engineer",
            "company_name": "AlphaCorp",
            "industry": "Software & IT",
            "work_mode": "remote",
            "required_skills": ["Python", "SQL"],
            "education_requirement": "B.Tech / B.E.",
            "status": "active",
            "posted_at": now,
        },
        {
            "source": "jooble",
            "external_id": "ins-2",
            "title": "Backend Developer",
            "company_name": "AlphaCorp",
            "industry": "Software & IT",
            "work_mode": "",
            "required_skills": ["Python", "Docker"],
            "status": "active",
            "posted_at": None,
            "updated_at": now,
        },
    ])

    res = client.get("/api/v1/skills/insights?industry=Software+%26+IT&company=AlphaCorp")
    assert res.status_code == 200
    d = res.get_json()["data"]
    assert d["sample_size"] == 2
    assert d["top_skills"][0]["skill"] == "Python" and d["top_skills"][0]["count"] == 2
    assert any("Small sample size (2 listings)" in lim for lim in d["limitations"])


def test_multi_role_roadmaps_and_suggested_paths(app, client):
    csrf = _register_seeker(client, "Multi Role", "multirole@example.com")
    client.patch(
        "/api/v1/users/me/profile",
        headers={"X-CSRF-Token": csrf},
        json={"skills": ["Python", "SQL"], "target_roles": ["Backend Python Developer"]},
    )

    r1 = client.post("/api/v1/roadmaps", headers={"X-CSRF-Token": csrf}, json={"target_role": "Backend Python Developer"})
    r2 = client.post("/api/v1/roadmaps", headers={"X-CSRF-Token": csrf}, json={"target_role": "Digital Marketing Specialist"})
    assert r1.status_code == 201 and r2.status_code == 201

    skills1 = {m["skill"] for m in r1.get_json()["data"]["milestones"]}
    skills2 = {m["skill"] for m in r2.get_json()["data"]["milestones"]}
    assert skills1 != skills2
    assert "Digital Marketing" in skills2 and "Digital Marketing" not in skills1

    listed = client.get("/api/v1/roadmaps").get_json()["data"]
    assert len(listed["history"]) == 2
    assert listed["suggested_roles"][0]["role"] == "Backend Python Developer"

    # Delete one roadmap -> other remains
    rm_id = r2.get_json()["data"]["id"]
    assert client.delete(f"/api/v1/roadmaps/{rm_id}", headers={"X-CSRF-Token": csrf}).status_code == 200
    assert len(client.get("/api/v1/roadmaps").get_json()["data"]["history"]) == 1


def test_consecutive_assessments_prioritize_unseen_questions_and_revision_mode(app, client):
    from app.intelligence.career_dev import QUESTION_BANK

    csrf = _register_seeker(client, "Repeat Guard", "repeat@example.com")

    def _run_attempt():
        st = client.post("/api/v1/assessments/start", headers={"X-CSRF-Token": csrf}, json={"skill": "Python"}).get_json()["data"]
        aid = st["attempt_id"]
        q = st["question"]
        qids = [q["id"]]
        rev_flags = [st.get("revision_mode", False)]
        for _ in range(st["total_questions"]):
            truth = next(x for x in QUESTION_BANK if x["id"] == q["id"])
            ans = client.post(f"/api/v1/assessments/{aid}/answer", headers={"X-CSRF-Token": csrf}, json={"selected_index": truth["correct_index"]}).get_json()["data"]
            if ans["completed"]:
                break
            q = ans["question"]
            qids.append(q["id"])
            rev_flags.append(ans.get("revision_mode", False))
        return qids, rev_flags

    qids_1, rev_1 = _run_attempt()
    assert len(qids_1) == 10 and len(set(qids_1)) == 10
    assert not any(rev_1)

    qids_2, rev_2 = _run_attempt()
    assert len(qids_2) == 10 and len(set(qids_2)) == 10
    # 18 questions in bank -> first 8 of attempt 2 must be completely unseen from attempt 1
    assert set(qids_2[:8]).isdisjoint(set(qids_1))
    # Once the remaining 8 unseen questions are used, questions 9-10 enter honest revision_mode
    assert rev_2[-1] is True


def test_learning_hub_multilang_access_filters_and_report(app, client):
    csrf = _register_seeker(client, "Hub User", "hub@example.com")

    hi = client.get("/api/v1/learning/resources?language=Hindi").get_json()["data"]["items"]
    kn = client.get("/api/v1/learning/resources?language=Kannada").get_json()["data"]["items"]
    cert = client.get("/api/v1/learning/resources?access_type=free_audit_paid_cert").get_json()["data"]["items"]
    assert len(hi) >= 1 and all(r["language"] == "Hindi" and r["verified_at"] for r in hi)
    assert len(kn) >= 1 and all(r["language"] == "Kannada" for r in kn)
    assert len(cert) >= 1 and all(r["access_type"] == "free_audit_paid_cert" for r in cert)

    rep = client.post(f"/api/v1/learning/resources/{hi[0]['id']}/report", headers={"X-CSRF-Token": csrf}, json={"reason": "Test report"})
    assert rep.status_code == 200 and rep.get_json()["data"]["reported"] is True


def test_java_assessment_and_coursera_resources(app, client):
    csrf = _register_seeker(client, "Java Dev", "javadev@example.com")
    st = client.post("/api/v1/assessments/start", headers={"X-CSRF-Token": csrf}, json={"skill": "Java"})
    assert st.status_code == 201
    assert st.get_json()["data"]["total_questions"] == 10

    java_res = client.get("/api/v1/learning/resources?skill=Java").get_json()["data"]["items"]
    assert any(r["provider"].startswith("Coursera") and r["access_type"] == "free_audit_paid_cert" for r in java_res)
    assert any(r["language"] == "Hindi" for r in java_res)


def test_db_driven_scalability_without_code_change(app, client, mock_db):
    csrf = _register_seeker(client, "Scale Tester", "scale@example.com")
    # Insert a brand-new skill question and a brand-new role directly into MongoDB
    mock_db.questions.insert_one({
        "id": "q-dc-m1",
        "skill": "Docker Compose",
        "skill_normalized": "docker compose",
        "industry": "Software & IT",
        "difficulty": "medium",
        "format": "conceptual",
        "question": "Which file defines multi-container services for Docker Compose?",
        "options": ["Dockerfile", "compose.yaml", "package.json", "Makefile"],
        "correct_index": 1,
        "explanation": "Docker Compose reads compose.yaml / docker-compose.yml.",
        "reviewed": True,
        "active": True,
    })
    mock_db.role_requirements.insert_one({
        "role_key": "cloud devops specialist",
        "role_name": "Cloud DevOps Specialist",
        "industry": "Software & IT",
        "required_skills": ["Docker", "Docker Compose"],
        "preferred_skills": ["Kubernetes"],
        "active": True,
    })

    cat = client.get("/api/v1/skills/catalog").get_json()["data"]
    assert "Docker Compose" in cat["assessment_supported_skills"]
    assert "Cloud DevOps Specialist" in cat["roles"]

    st = client.post("/api/v1/assessments/start", headers={"X-CSRF-Token": csrf}, json={"skill": "Docker Compose"})
    assert st.status_code == 201 and st.get_json()["data"]["skill"] == "Docker Compose"

    gap = client.post("/api/v1/skills/gaps", headers={"X-CSRF-Token": csrf}, json={"target_role": "Cloud DevOps Specialist"})
    assert gap.status_code == 201
    assert any(m["skill"] == "Docker Compose" for m in gap.get_json()["data"]["missing_required"])


def test_seeker_dashboard_synchronization_and_isolation(app, client):
    csrf_a = _register_seeker(client, "Dash A", "dash_a@example.com")
    client.post("/api/v1/skills/gaps", headers={"X-CSRF-Token": csrf_a}, json={"target_role": "Java Backend Developer"})
    client.post("/api/v1/roadmaps", headers={"X-CSRF-Token": csrf_a}, json={"target_role": "Java Backend Developer"})

    dash_a = client.get("/api/v1/users/me/dashboard").get_json()["data"]
    assert dash_a["gap_summary"]["target_label"] == "Java Backend Developer"
    assert dash_a["active_roadmap"]["target_role"] == "Java Backend Developer"
    assert len(dash_a["recent_activity"]) >= 2

    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_a})
    _register_seeker(client, "Dash B", "dash_b@example.com")
    dash_b = client.get("/api/v1/users/me/dashboard").get_json()["data"]
    assert dash_b["gap_summary"] is None and dash_b["active_roadmap"] is None and dash_b["recent_activity"] == []
