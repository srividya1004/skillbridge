"""Stage 3 Job Recommendation Engine, Jooble Adapter, Deduplication & Isolation Tests."""
import concurrent.futures
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
import requests
from app.intelligence.job_recommender import deduplicate_jobs, rank_jobs_for_candidate
from app.services.job_providers import _CACHE, _MEM_QUOTA, fetch_jooble_india_jobs, get_jooble_status


def test_ranking_correctness_relevant_partial_unrelated_and_missing_data():
    profile = {
        "career_stage": "fresher",
        "target_roles": ["Backend Developer"],
        "work_modes": ["remote"],
        "location": "Bengaluru",
        "skills": ["Python", "Flask", "SQL", "Docker", "Git"],
        "education": ["B.Tech Computer Science, 2026"],
        "projects": ["Built REST APIs in Python and Flask with Docker."],
    }

    jobs = [
        {
            "id": "job_unrelated",
            "source": "internal",
            "title": "Clinical Research Associate",
            "company_name": "MedLife",
            "location": "Mumbai",
            "work_mode": "onsite",
            "industry": "Healthcare & Life Sciences",
            "description": "Manage clinical trials, HIPAA compliance, and pharmacology documentation.",
            "required_skills": ["Clinical Research", "HIPAA Compliance", "Pharmacology"],
            "education_requirement": "B.Sc Life Sciences",
            "posted_at": datetime(2026, 12, 29, tzinfo=timezone.utc),
        },
        {
            "id": "job_match",
            "source": "internal",
            "title": "Backend Developer",
            "company_name": "CloudCraft",
            "location": "Bengaluru",
            "work_mode": "remote",
            "industry": "Software & IT",
            "description": "Build Python Flask REST APIs with SQL and Docker containers.",
            "required_skills": ["Python", "Flask", "SQL", "Docker"],
            "education_requirement": "B.Tech",
            "posted_at": datetime(2026, 12, 28, tzinfo=timezone.utc),
        },
        {
            "id": "job_partial",
            "source": "jooble",
            "title": "Full Stack Engineer",
            "company_name": "WebWorks",
            "location": "Hyderabad",
            "work_mode": "hybrid",
            "industry": "Software & IT",
            "description": "Build Python and React web apps with Kubernetes.",
            "required_skills": ["Python", "React", "Kubernetes", "AWS"],
            "is_partial_snippet": True,
            "posted_at": datetime(2026, 12, 27, tzinfo=timezone.utc),
        },
    ]

    ranked = rank_jobs_for_candidate(jobs, profile)
    assert [r["id"] for r in ranked] == ["job_match", "job_partial", "job_unrelated"]
    top = ranked[0]
    assert top["match_score"] > 70
    assert set(top["matched_skills"]) == {"Python", "Flask", "SQL", "Docker"}
    assert "WORK_MODE_MATCH" in top["reason_codes"]
    assert "LOCATION_MATCH" in top["reason_codes"]
    assert ranked[2]["match_score"] < 25

    # Missing candidate education -> marked 'unknown', no unsupported credit
    no_edu_profile = {**profile, "education": []}
    ranked_no_edu = rank_jobs_for_candidate([jobs[1]], no_edu_profile)
    assert "education" in ranked_no_edu[0]["unknown_criteria"]
    assert ranked_no_edu[0]["score_breakdown"]["education_alignment"] == 0.0

    # Job with no education requirement -> N/A (None) and normalized over applicable weight (80 instead of 90)
    ranked_na = rank_jobs_for_candidate([jobs[2]], profile)
    assert ranked_na[0]["score_breakdown"]["education_alignment"] is None


def test_deduplication_prefers_internal_over_external():
    jobs = [
        {"id": "ext1", "source": "jooble", "title": "Data Analyst", "company_name": "Acme", "location": "India"},
        {"id": "int1", "source": "internal", "title": "Data Analyst", "company_name": "Acme", "location": "India"},
    ]
    deduped = deduplicate_jobs(jobs)
    assert len(deduped) == 1
    assert deduped[0]["id"] == "int1"


def test_jooble_unconfigured_failure_and_quota_handling(app):
    _CACHE.clear()
    _MEM_QUOTA.update({"day": "", "count": 0})

    with app.app_context():
        assert app.config["JOOBLE_DAILY_LIMIT"] == 100
        # 1. Unconfigured
        app.config["JOOBLE_API_KEY"] = ""
        items, meta = fetch_jooble_india_jobs("python", "India")
        assert items == []
        assert meta["status"] == "unconfigured"

        # 2. Provider timeout fallback
        app.config["JOOBLE_API_KEY"] = "dummy-test-key"
        app.config["JOOBLE_DAILY_LIMIT"] = 2
        with patch("app.services.job_providers.requests.post", side_effect=requests.Timeout("timed out")):
            items, meta = fetch_jooble_india_jobs("python", "India")
            assert items == []
            assert meta["status"] == "provider_unreachable"

        # 3. Quota exhaustion after limit reached
        with patch("app.services.job_providers.requests.post", side_effect=requests.Timeout("timed out")):
            fetch_jooble_india_jobs("java", "India")  # uses 2nd quota slot
            items_q, meta_q = fetch_jooble_india_jobs("react", "India")
            assert items_q == []
            assert meta_q["status"] == "quota_exhausted"


def test_persistent_cache_survives_restart_and_concurrent_quota_cap(app):
    _CACHE.clear()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "jobs": [{"id": "j1", "title": "Python Engineer", "company": "TestCo", "location": "India", "link": "https://in.jooble.org/j1", "snippet": "Python Flask"}]
    }

    with app.app_context():
        app.config["JOOBLE_API_KEY"] = "persist-test-key"
        app.config["JOOBLE_DAILY_LIMIT"] = 2
        with patch("app.services.job_providers.requests.post", return_value=mock_resp) as mpost:
            items1, meta1 = fetch_jooble_india_jobs("python", "India")
            assert len(items1) == 1 and meta1["status"] == "live"
            assert get_jooble_status()["daily_used"] == 1

            # Simulate server restart by clearing in-memory _CACHE
            _CACHE.clear()
            items2, meta2 = fetch_jooble_india_jobs("python", "India")
            assert len(items2) == 1 and meta2["status"] == "cached"
            assert mpost.call_count == 1  # No extra API call!
            assert get_jooble_status()["daily_used"] == 1

        # Concurrent race on remaining 1 quota slot (limit=2, used=1)
        def _race(q):
            with app.app_context():
                return fetch_jooble_india_jobs(q, "India")[1]["status"]

        with patch("app.services.job_providers.requests.post", return_value=mock_resp):
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
                statuses = list(ex.map(_race, ["go", "rust", "scala"]))
        assert statuses.count("live") == 1
        assert statuses.count("quota_exhausted") == 2


def test_jobs_api_search_recommendations_save_and_isolation(client, mock_db):
    now = datetime.now(timezone.utc)
    mock_db.jobs.insert_many([
        {
            "source": "internal",
            "external_id": "int-101",
            "title": "Python Backend Developer",
            "company_name": "FinTech Labs",
            "location": "Bengaluru",
            "work_mode": "remote",
            "job_type": "full_time",
            "industry": "Software & IT",
            "description": "Develop Flask APIs with MongoDB and Docker.",
            "required_skills": ["Python", "Flask", "MongoDB"],
            "status": "active",
            "posted_at": now,
        },
        {
            "source": "jooble",
            "external_id": "jbl-202",
            "source_url": "https://jooble.org/desc/202",
            "title": "Digital Marketing Specialist",
            "company_name": "BrandCo",
            "location": "Delhi",
            "work_mode": "onsite",
            "job_type": "full_time",
            "industry": "Marketing & Business",
            "description": "Manage SEO and Google Analytics.",
            "is_partial_snippet": True,
            "required_skills": ["SEO", "Google Analytics"],
            "status": "active",
            "posted_at": now,
        },
    ])

    regA = client.post("/api/v1/auth/register", json={"name": "User A", "email": "ja@example.com", "password": "Password123", "role": "job_seeker"})
    csrfA = regA.get_json()["data"]["csrf_token"]
    client.patch("/api/v1/users/me/profile", headers={"X-CSRF-Token": csrfA}, json={"skills": ["Python", "Flask", "MongoDB"], "work_modes": ["remote"]})

    # Public search + filter
    res_list = client.get("/api/v1/jobs?work_mode=remote")
    assert res_list.status_code == 200
    items = res_list.get_json()["data"]["items"]
    assert len(items) == 1
    jid = items[0]["id"]

    # Personalized recommendations
    recs = client.get("/api/v1/jobs/recommendations")
    assert recs.status_code == 200
    rec_items = recs.get_json()["data"]["items"]
    assert rec_items[0]["id"] == jid
    assert rec_items[0]["match_score"] > rec_items[1]["match_score"]

    # Save job & user isolation
    assert client.post(f"/api/v1/jobs/{jid}/save", headers={"X-CSRF-Token": csrfA}).status_code == 200
    assert len(client.get("/api/v1/jobs/saved").get_json()["data"]["items"]) == 1

    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrfA})
    client.post("/api/v1/auth/register", json={"name": "User B", "email": "jb@example.com", "password": "Password123", "role": "job_seeker"})
    assert len(client.get("/api/v1/jobs/saved").get_json()["data"]["items"]) == 0


def test_jooble_html_entity_cleaning_and_hr_taxonomy():
    from app.services.job_providers import _clean_html, _normalize_jooble_item

    cleaned = _clean_html("<p>Lead&nbsp;Talent Acquisition &amp; HR&nbsp;Operations &ndash; Payroll</p>")
    assert "&nbsp;" not in cleaned and "&amp;" not in cleaned and "&ndash;" not in cleaned
    assert "Talent Acquisition" in cleaned

    norm = _normalize_jooble_item({
        "id": "hr-1",
        "title": "HR Executive - Talent Acquisition",
        "company": "PeopleFirst",
        "location": "Bengaluru",
        "link": "https://in.jooble.org/desc/hr1",
        "snippet": "Manage&nbsp;recruitment, HRIS, and&nbsp;payroll.",
        "updated": "2026-12-30T10:00:00",
    })
    assert norm["industry"] == "Human Resources"
    assert "Talent Acquisition" in norm["required_skills"]
    assert norm["posted_at"] is None and norm["updated_at"] is not None
    assert "&nbsp;" not in norm["description"]


def test_strict_role_matching_alternatives_and_empty_state(app, client, mock_db):
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    mock_db.jobs.insert_many([
        {
            "source": "internal",
            "external_id": "dm-exact",
            "title": "Digital Marketing Manager",
            "company_name": "GrowthHub",
            "location": "Bengaluru, Karnataka",
            "work_mode": "remote",
            "job_type": "full_time",
            "industry": "Marketing & Business",
            "description": "Lead SEO, SEM and social media campaigns.",
            "required_skills": ["SEO", "Google Analytics"],
            "status": "active",
            "posted_at": now,
        },
        {
            "source": "internal",
            "external_id": "dm-loc-mismatch",
            "title": "Digital Marketing Executive",
            "company_name": "AdWave",
            "location": "Mumbai, Maharashtra",
            "work_mode": "remote",
            "job_type": "full_time",
            "industry": "Marketing & Business",
            "description": "Run paid search and SEO.",
            "required_skills": ["SEO"],
            "status": "active",
            "posted_at": now,
        },
        {
            "source": "internal",
            "external_id": "dm-mode-mismatch",
            "title": "Performance Marketing Specialist",
            "company_name": "ClickScale",
            "location": "Bangalore",
            "work_mode": "onsite",
            "job_type": "full_time",
            "industry": "Marketing & Business",
            "description": "Manage digital marketing campaigns and Meta Ads.",
            "required_skills": ["Google Ads"],
            "status": "active",
            "posted_at": now,
        },
        {
            "source": "internal",
            "external_id": "dm-mode-unspec-type-mismatch",
            "title": "Digital Marketing Intern",
            "company_name": "StartUpX",
            "location": "Bengaluru",
            "work_mode": "",
            "job_type": "part_time",
            "industry": "Marketing & Business",
            "description": "Assist digital marketing team.",
            "required_skills": ["SEO"],
            "status": "active",
            "posted_at": now,
        },
        {
            "source": "internal",
            "external_id": "py-unrelated",
            "title": "Digital Python Developer",
            "company_name": "CodeWorks",
            "location": "Bengaluru",
            "work_mode": "remote",
            "job_type": "full_time",
            "industry": "Software & IT",
            "description": "Build digital backend services in Python and Django.",
            "required_skills": ["Python", "Django"],
            "status": "active",
            "posted_at": now,
        },
    ])

    # 1. Search Digital Marketing in Bengaluru with remote + full_time:
    # Only dm-exact in items; dm-loc-mismatch, dm-mode-mismatch, dm-mode-unspec-type-mismatch in alternatives; py-unrelated excluded!
    res = client.get("/api/v1/jobs?q=Digital+Marketing&location=Bengaluru&work_mode=remote&job_type=full_time")
    assert res.status_code == 200
    data = res.get_json()["data"]
    exact_titles = [j["title"] for j in data["items"]]
    alt_items = data["alternatives"]
    alt_titles = [j["title"] for j in alt_items]

    assert exact_titles == ["Digital Marketing Manager"]
    assert "Digital Python Developer" not in exact_titles
    assert "Digital Python Developer" not in alt_titles
    assert len(alt_items) == 3

    # Check mismatch reasons and sorting by fewest mismatches
    by_title = {j["title"]: j["mismatch_reasons"] for j in alt_items}
    assert any("Different location" in r for r in by_title["Digital Marketing Executive"])
    assert any("Onsite instead of remote" in r for r in by_title["Performance Marketing Specialist"])
    assert any("Work mode not specified" in r for r in by_title["Digital Marketing Intern"])
    assert any("Part-time instead of full-time" in r for r in by_title["Digital Marketing Intern"])
    assert len(alt_items[0]["mismatch_reasons"]) <= len(alt_items[-1]["mismatch_reasons"])

    # 2. No-result scenario returns empty items and empty alternatives
    empty_res = client.get("/api/v1/jobs?q=Quantum+Blockchain+Astronaut&location=Bengaluru")
    assert empty_res.status_code == 200
    empty_data = empty_res.get_json()["data"]
    assert empty_data["items"] == []
    assert empty_data["alternatives"] == []


def test_default_browse_all_jobs_diverse_and_resume_independent(app, client, mock_db):
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    docs = []
    # 5 newer Software & IT jobs
    for i in range(5):
        docs.append({
            "source": "jooble",
            "external_id": f"py-{i}",
            "title": f"Python Developer {i}",
            "company_name": f"TechCo {i}",
            "location": "Bengaluru",
            "industry": "Software & IT",
            "description": "Python backend role.",
            "required_skills": ["Python"],
            "status": "active",
            "posted_at": None,
            "updated_at": now - timedelta(minutes=i),
        })
    # 3 slightly older jobs from other industries
    for idx, (ind, title) in enumerate([
        ("Marketing & Business", "Digital Marketing Manager"),
        ("Finance & Accounting", "Senior Financial Analyst"),
        ("Human Resources", "Talent Acquisition Specialist"),
    ]):
        docs.append({
            "source": "jooble",
            "external_id": f"other-{idx}",
            "title": title,
            "company_name": f"Corp {idx}",
            "location": "Mumbai",
            "industry": ind,
            "description": f"{ind} role.",
            "required_skills": [],
            "status": "active",
            "posted_at": None,
            "updated_at": now - timedelta(minutes=10 + idx),
        })
    mock_db.jobs.insert_many(docs)

    res = client.get("/api/v1/jobs?limit=4")
    assert res.status_code == 200
    items = res.get_json()["data"]["items"]
    assert len(items) == 4
    industries = {j["industry"] for j in items}
    assert industries == {"Software & IT", "Marketing & Business", "Finance & Accounting", "Human Resources"}
