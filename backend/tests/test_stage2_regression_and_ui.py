"""Regression tests for distinct resume scoring, cross-resume comparability, negation, and multi-domain JDs."""
import io
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from app.intelligence.resume_parser import extract_skills_with_evidence, parse_resume_intelligence


def _make_pdf(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in lines:
        c.drawString(40, y, line)
        y -= 14
    c.save()
    return buf.getvalue()


def test_negated_ambiguous_and_varied_formatting_extraction():
    text = (
        "Priya Menon\npriya@example.com | +91 9876543210\n"
        "Professional Summary: Aspiring backend engineer.\n"
        "Technical Skills & Tools: JavaScript, React.js, RESTful APIs, Python\n"
        "Professional Experience\n"
        "• Built a web dashboard in React.js. No experience with Docker or Kubernetes.\n"
        "▪ Not familiar with Java; focused on JavaScript and Python.\n"
    )
    skills = {s["label"] for s in extract_skills_with_evidence(text)}
    assert "JavaScript" in skills
    assert "React" in skills
    assert "REST API" in skills
    assert "Python" in skills
    # Negated & substring-ambiguous skills must NOT be extracted
    assert "Docker" not in skills
    assert "Kubernetes" not in skills
    assert "Java" not in skills

    parsed = parse_resume_intelligence(_make_pdf(text.splitlines()), "pdf")
    assert "experience" in parsed["sections_detected"]
    assert "skills" in parsed["sections_detected"]


def test_distinct_resumes_produce_distinct_scores_and_cross_resume_comparability(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Reg User", "email": "reg_diff@example.com", "password": "Password123", "role": "job_seeker"},
    )
    csrf = reg.get_json()["data"]["csrf_token"]

    weak_pdf = _make_pdf([
        "Rohan Kumar",
        "rohan@example.com",
        "Skills: Python",
        "Worked on a small college website project last semester using basic templates.",
    ])
    strong_pdf = _make_pdf([
        "Rohan Kumar",
        "rohan@example.com | +91 9876543210 | https://github.com/rohan",
        "Professional Experience",
        "Built a Python and Flask REST API serving 500 requests with 35% lower latency.",
        "Automated SQL and Docker deployments reducing release time by 40%.",
        "Developed a React dashboard and MongoDB analytics store for 120 users.",
        "Implemented CI/CD checks with Git and automated tests.",
        "Technical Skills",
        "Python, Flask, React, SQL, MongoDB, Docker, Git, REST API",
        "Education",
        "B.Tech in Computer Science, VTU, 2026",
    ])

    r_weak = client.post(
        "/api/v1/resumes",
        headers={"X-CSRF-Token": csrf},
        data={"file": (io.BytesIO(weak_pdf), "rohan_weak.pdf")},
        content_type="multipart/form-data",
    )
    r_strong = client.post(
        "/api/v1/resumes",
        headers={"X-CSRF-Token": csrf},
        data={"file": (io.BytesIO(strong_pdf), "rohan_strong.pdf")},
        content_type="multipart/form-data",
    )
    id_weak = r_weak.get_json()["data"]["resume"]["id"]
    id_strong = r_strong.get_json()["data"]["resume"]["id"]

    # Evaluate weak resume
    ev_weak = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"resume_id": id_weak, "mode": "general", "target_role": "Backend Developer"},
    ).get_json()["data"]

    # Repeated evaluation of weak resume produces identical score
    ev_weak_2 = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"resume_id": id_weak, "mode": "general", "target_role": "Backend Developer"},
    ).get_json()["data"]
    assert ev_weak["total_score"] == ev_weak_2["total_score"]
    assert ev_weak_2["comparable"] is True
    assert ev_weak_2["score_delta"] == 0.0

    # Evaluate strong revised resume (different resume_id, same mode/target_role/rubric)
    ev_strong = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"resume_id": id_strong, "mode": "general", "target_role": "Backend Developer"},
    ).get_json()["data"]

    assert ev_strong["resume_id"] == id_strong
    assert ev_strong["total_score"] > ev_weak["total_score"] + 40
    assert ev_strong["comparable"] is True
    assert ev_strong["previous_score"] == ev_weak["total_score"]
    assert ev_strong["score_delta"] > 40

    # PDF report corresponds to selected resume
    pdf_weak = client.get(f"/api/v1/ats/{ev_weak['id']}/report")
    pdf_strong = client.get(f"/api/v1/ats/{ev_strong['id']}/report")
    assert pdf_weak.status_code == 200 and pdf_strong.status_code == 200
    assert pdf_weak.data != pdf_strong.data


def test_software_vs_digital_marketing_respective_and_unrelated_jds(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Domain User", "email": "domain@example.com", "password": "Password123", "role": "job_seeker"},
    )
    csrf = reg.get_json()["data"]["csrf_token"]

    sw_pdf = _make_pdf([
        "Ananya", "ananya@example.com | 9876543210 | https://github.com/ananya",
        "Professional Experience",
        "Built Python and Flask REST APIs with MongoDB and Docker reducing latency by 40%.",
        "Technical Skills", "Python, Flask, MongoDB, SQL, Docker, Git, REST API",
        "Education", "B.Tech Computer Science, 2025",
    ])
    mkt_pdf = _make_pdf([
        "Vikram", "vikram@example.com | 9888877777 | https://linkedin.com/in/vikram",
        "Experience",
        "Led Digital Marketing and SEO campaigns increasing organic traffic by 65%.",
        "Analyzed Google Analytics and CRM funnels improving lead generation by 28%.",
        "Core Competencies", "Digital Marketing, SEO, Google Analytics, CRM, Market Research",
        "Education", "MBA Marketing, 2024",
    ])

    id_sw = client.post("/api/v1/resumes", headers={"X-CSRF-Token": csrf}, data={"file": (io.BytesIO(sw_pdf), "sw.pdf")}, content_type="multipart/form-data").get_json()["data"]["resume"]["id"]
    id_mkt = client.post("/api/v1/resumes", headers={"X-CSRF-Token": csrf}, data={"file": (io.BytesIO(mkt_pdf), "mkt.pdf")}, content_type="multipart/form-data").get_json()["data"]["resume"]["id"]

    sw_jd = "Seeking Backend Developer with Python, Flask, MongoDB, SQL, Docker, and REST API."
    mkt_jd = "Seeking Growth Specialist with Digital Marketing, SEO, Google Analytics, CRM, and Market Research."

    sw_on_sw = client.post("/api/v1/ats/evaluate", headers={"X-CSRF-Token": csrf}, json={"resume_id": id_sw, "mode": "job_specific", "job_description": sw_jd}).get_json()["data"]["total_score"]
    sw_on_mkt = client.post("/api/v1/ats/evaluate", headers={"X-CSRF-Token": csrf}, json={"resume_id": id_sw, "mode": "job_specific", "job_description": mkt_jd}).get_json()["data"]["total_score"]
    mkt_on_mkt = client.post("/api/v1/ats/evaluate", headers={"X-CSRF-Token": csrf}, json={"resume_id": id_mkt, "mode": "job_specific", "job_description": mkt_jd}).get_json()["data"]["total_score"]
    mkt_on_sw = client.post("/api/v1/ats/evaluate", headers={"X-CSRF-Token": csrf}, json={"resume_id": id_mkt, "mode": "job_specific", "job_description": sw_jd}).get_json()["data"]["total_score"]

    assert sw_on_sw > 60 and sw_on_mkt < 25
    assert mkt_on_mkt > 60 and mkt_on_sw < 25
