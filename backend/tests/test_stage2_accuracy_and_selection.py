"""Stage 2 Accuracy, Subrule Audit & Selection Validation Tests."""
import io
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from app.intelligence.ats_engine import evaluate_general_ats, evaluate_job_specific_ats
from app.intelligence.resume_parser import extract_skills_with_evidence


def _make_pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in lines:
        c.drawString(40, y, line)
        y -= 16
    c.save()
    return buf.getvalue()


def test_skill_extraction_precision_recall_f1_multi_industry():
    """Measure precision, recall, and F1 on 5 manually labelled synthetic resumes across industries."""
    labelled_samples = [
        {
            "name": "Software Fresher",
            "text": "Skills: Python, Flask, React, SQL, MongoDB, Git, Docker. Built a REST API with Flask.",
            "expected": {"Python", "Flask", "React", "SQL", "MongoDB", "Git", "Docker", "REST API"},
        },
        {
            "name": "Finance Analyst",
            "text": "Skills: Financial Modeling, Microsoft Excel, Tally, GST & Taxation, Auditing, IFRS.",
            "expected": {"Financial Modeling", "Microsoft Excel", "Tally", "GST & Taxation", "Auditing", "IFRS"},
        },
        {
            "name": "Healthcare Clinical",
            "text": "Experience in Clinical Research, Electronic Health Records, HIPAA Compliance, and Biostatistics.",
            "expected": {"Clinical Research", "Electronic Health Records", "HIPAA Compliance", "Biostatistics"},
        },
        {
            "name": "Marketing Lead",
            "text": "Led Digital Marketing, SEO, Google Analytics, CRM, and Project Management campaigns.",
            "expected": {"Digital Marketing", "SEO", "Google Analytics", "CRM", "Project Management"},
        },
        {
            "name": "Core Engineering",
            "text": "Proficient in AutoCAD, SolidWorks, MATLAB, PLC Programming, and Six Sigma quality.",
            "expected": {"AutoCAD", "SolidWorks", "MATLAB", "PLC Programming", "Six Sigma"},
        },
    ]

    tp = fp = fn = 0
    for sample in labelled_samples:
        predicted = {s["label"] for s in extract_skills_with_evidence(sample["text"])}
        exp = sample["expected"]
        tp += len(predicted & exp)
        fp += len(predicted - exp)
        fn += len(exp - predicted)

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    print(f"\nEXTRACTION_METRICS: samples={len(labelled_samples)} tp={tp} fp={fp} fn={fn} P={precision:.3f} R={recall:.3f} F1={f1:.3f}")
    assert precision >= 0.90
    assert recall >= 0.90
    assert f1 >= 0.90


def test_scoring_audit_strong_vs_incomplete_vs_stuffed_vs_unrelated():
    # 1. Strong fresher resume (with quantified impact, links, dedicated skills, projects)
    strong_doc = {
        "parse_status": "parsed",
        "sections_detected": ["education", "skills", "projects", "certifications"],
        "raw_text": (
            "Asha Rao\nasha@example.com | 9876543210 | https://github.com/asha\n"
            "Education\nB.Tech Computer Science, VTU, 2026\n"
            "Skills\nPython, Flask, React, MongoDB, SQL, Docker, Git, REST API\n"
            "Projects\n"
            "Built a distributed REST API in Flask handling 500 requests per minute with 35% lower latency.\n"
            "Developed a React and Tailwind CSS analytics dashboard used by 120 students.\n"
            "Designed automated SQL migration scripts reducing setup time by 40%.\n"
            "Implemented CI/CD checks with Git and Docker for reliable deployments.\n"
            "Certifications\nAWS Cloud Practitioner\n"
        ) * 2,
        "draft": {
            "email": "asha@example.com",
            "phone": "9876543210",
            "links": ["https://github.com/asha"],
            "skills": ["Python", "Flask", "React", "MongoDB", "SQL", "Docker", "Git", "REST API"],
            "education": ["B.Tech Computer Science, VTU, 2026"],
            "experience": [],
            "projects": [
                "Built a distributed REST API in Flask handling 500 requests per minute with 35% lower latency.",
                "Developed a React and Tailwind CSS analytics dashboard used by 120 students.",
                "Designed automated SQL migration scripts reducing setup time by 40%.",
                "Implemented CI/CD checks with Git and Docker for reliable deployments.",
            ],
            "certifications": ["AWS Cloud Practitioner"],
        },
    }
    strong_res = evaluate_general_ats(strong_doc, career_stage="fresher", target_role="Backend Developer")
    assert 80 <= strong_res["total_score"] <= 100

    # 2. Incomplete resume (missing contact phone/links, no metrics, sparse bullets)
    incomplete_doc = {
        "parse_status": "parsed",
        "sections_detected": ["skills"],
        "raw_text": "Rahul\nrahul@example.com\nSkills\nPython, SQL\nWorked on some code in 2026.",
        "draft": {
            "email": "rahul@example.com",
            "phone": "",
            "links": [],
            "skills": ["Python", "SQL"],
            "education": [],
            "experience": ["Worked on some code in 2026."],
            "projects": [],
            "certifications": [],
        },
    }
    inc_res = evaluate_general_ats(incomplete_doc, career_stage="fresher")
    assert inc_res["total_score"] < 45
    assert inc_res["achievement_analysis"]["impact_bullets_count"] == 0  # 2026 is NOT a metric!

    # 3. Keyword-stuffed resume must be flagged and penalized
    stuffed_text = "Skills\n" + ("python flask docker react sql mongodb " * 15) + "\nEducation\nB.Tech 2026"
    stuffed_doc = {
        "parse_status": "parsed",
        "sections_detected": ["skills", "education"],
        "raw_text": stuffed_text,
        "draft": {
            "email": "",
            "phone": "",
            "links": [],
            "skills": ["Python", "Flask", "Docker", "React", "SQL", "MongoDB"],
            "education": ["B.Tech 2026"],
            "experience": [],
            "projects": [],
            "certifications": [],
        },
    }
    stf_res = evaluate_general_ats(stuffed_doc, career_stage="fresher")
    assert any("stuffing" in i["message"].lower() for i in stf_res["issues"])
    assert stf_res["total_score"] < 65

    # 4. Unrelated Job Description scores low on Job-Specific ATS
    unrelated_jd = "Seeking Healthcare Clinical Research specialist with HIPAA Compliance, EHR, Pharmacology, and Biostatistics."
    unrel_res = evaluate_job_specific_ats(strong_doc, unrelated_jd, career_stage="fresher")
    assert unrel_res["total_score"] < 35
    assert "Clinical Research" in unrel_res["missing_skills"]


def test_explicit_resume_selection_and_comparability(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Selector User", "email": "sel@example.com", "password": "Password123", "role": "job_seeker"},
    )
    csrf = reg.get_json()["data"]["csrf_token"]

    pdf1 = _make_pdf([
        "Selector User", "sel@example.com | 9876543210",
        "Education", "B.Tech Computer Science, 2026",
        "Skills", "Python, Flask, SQL",
        "Projects", "Built a Flask API serving 100 users.",
    ])
    pdf2 = _make_pdf([
        "Selector User", "sel@example.com | 9876543210 | https://github.com/sel",
        "Education", "B.Tech Computer Science, 2026",
        "Skills", "Python, Flask, SQL, Docker, MongoDB, React, Git",
        "Projects", "Built a Flask API with MongoDB reducing latency by 30%.",
    ])

    r1 = client.post("/api/v1/resumes", headers={"X-CSRF-Token": csrf}, data={"file": (io.BytesIO(pdf1), "v1.pdf")}, content_type="multipart/form-data")
    r2 = client.post("/api/v1/resumes", headers={"X-CSRF-Token": csrf}, data={"file": (io.BytesIO(pdf2), "v2.pdf")}, content_type="multipart/form-data")
    id1 = r1.get_json()["data"]["resume"]["id"]
    id2 = r2.get_json()["data"]["resume"]["id"]  # v2 is now active

    # Evaluate v1 explicitly WITHOUT changing active resume
    ev1 = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"resume_id": id1, "mode": "general", "target_role": "Backend Developer"},
    )
    assert ev1.status_code == 201
    assert ev1.get_json()["data"]["resume_id"] == id1
    assert ev1.get_json()["data"]["comparable"] is False

    # Verify v2 is STILL active
    resumes = client.get("/api/v1/resumes").get_json()["data"]["items"]
    active = [r for r in resumes if r["is_active"]]
    assert len(active) == 1 and active[0]["id"] == id2

    # Second identical evaluation on v1 IS comparable
    ev1_again = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"resume_id": id1, "mode": "general", "target_role": "Backend Developer"},
    )
    assert ev1_again.status_code == 201
    assert ev1_again.get_json()["data"]["comparable"] is True
    assert ev1_again.get_json()["data"]["score_delta"] == 0.0

    # Job-specific with different JD is NOT comparable to General
    ev_jd = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"resume_id": id1, "mode": "job_specific", "target_role": "Backend Developer", "job_description": "Seeking Backend Developer with Python, Flask, MongoDB, Docker."},
    )
    assert ev_jd.status_code == 201
    assert ev_jd.get_json()["data"]["comparable"] is False
