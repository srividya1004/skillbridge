import io
import docx
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def _make_pdf_bytes(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in lines:
        c.drawString(40, y, line)
        y -= 16
    c.save()
    return buf.getvalue()


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = docx.Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _register_seeker(client, email: str):
    resp = client.post(
        "/api/v1/auth/register",
        json={"name": "Test Seeker", "email": email, "password": "Password123", "role": "job_seeker"},
    )
    assert resp.status_code == 201
    return resp.get_json()["data"]["csrf_token"]


def test_pdf_docx_upload_validation_and_scanned_detection(client):
    csrf = _register_seeker(client, "resume1@example.com")

    # 1. Invalid magic bytes
    bad_pdf = client.post(
        "/api/v1/resumes",
        headers={"X-CSRF-Token": csrf},
        data={"file": (io.BytesIO(b"not a real pdf"), "fake.pdf")},
        content_type="multipart/form-data",
    )
    assert bad_pdf.status_code == 400

    # 2. Scanned / empty PDF flagged honestly
    empty_pdf_bytes = _make_pdf_bytes([])
    scanned = client.post(
        "/api/v1/resumes",
        headers={"X-CSRF-Token": csrf},
        data={"file": (io.BytesIO(empty_pdf_bytes), "scanned.pdf")},
        content_type="multipart/form-data",
    )
    assert scanned.status_code == 201
    s_data = scanned.get_json()["data"]
    assert s_data["analysis"]["parse_status"] == "unreadable_scanned"
    assert s_data["analysis"]["draft"]["skills"] == []

    # ATS refuses unreadable resume
    ats_bad = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"mode": "general"},
    )
    assert ats_bad.status_code == 400
    assert ats_bad.get_json()["error"]["code"] == "UNREADABLE_RESUME"

    # 3. Valid Finance DOCX upload (multi-industry test)
    docx_bytes = _make_docx_bytes([
        "Asha Rao",
        "asha.rao@example.com | +91 9876543210 | https://linkedin.com/in/asharao",
        "Education",
        "B.Com in Accounting and Finance, University of Mysore, 2025",
        "Skills",
        "Financial Modeling, Microsoft Excel, Tally, GST & Taxation, Auditing, IFRS",
        "Projects",
        "Built a GST reconciliation workbook in Microsoft Excel reducing manual audit errors by 30%.",
        "Analyzed quarterly financial statements for 4 retail firms.",
    ])
    up_docx = client.post(
        "/api/v1/resumes",
        headers={"X-CSRF-Token": csrf},
        data={"file": (io.BytesIO(docx_bytes), "asha_finance.docx")},
        content_type="multipart/form-data",
    )
    assert up_docx.status_code == 201
    d_data = up_docx.get_json()["data"]
    assert d_data["analysis"]["parse_status"] == "parsed"
    extracted = d_data["analysis"]["draft"]["skills"]
    assert "Financial Modeling" in extracted
    assert "Tally" in extracted
    assert "Auditing" in extracted


def test_version_limit_activation_confirm_ats_rewrites_and_pdf_report(client):
    csrf = _register_seeker(client, "resume2@example.com")

    pdf_bytes = _make_pdf_bytes([
        "Kiran Kumar",
        "kiran@example.com | 9876543210 | https://github.com/kiran",
        "Education",
        "B.Tech in Computer Science, VTU, 2026",
        "Skills",
        "Python, Flask, React, MongoDB, SQL, Git, Docker",
        "Projects",
        "Built a career intelligence API with Flask and MongoDB serving 500 requests.",
        "Developed a responsive React dashboard with Tailwind CSS.",
        "Certifications",
        "AWS Cloud Practitioner",
    ])

    # Upload 3 versions (max allowed)
    ids = []
    for i in range(3):
        r = client.post(
            "/api/v1/resumes",
            headers={"X-CSRF-Token": csrf},
            data={"file": (io.BytesIO(pdf_bytes), f"resume_v{i+1}.pdf")},
            content_type="multipart/form-data",
        )
        assert r.status_code == 201
        ids.append(r.get_json()["data"]["resume"]["id"])

    # 4th upload blocked
    r4 = client.post(
        "/api/v1/resumes",
        headers={"X-CSRF-Token": csrf},
        data={"file": (io.BytesIO(pdf_bytes), "resume_v4.pdf")},
        content_type="multipart/form-data",
    )
    assert r4.status_code == 409

    # Activate v1
    act = client.post(f"/api/v1/resumes/{ids[0]}/activate", headers={"X-CSRF-Token": csrf})
    assert act.status_code == 200
    assert act.get_json()["data"]["resume"]["is_active"] is True

    # Confirm user-reviewed extraction
    conf = client.post(
        f"/api/v1/resumes/{ids[0]}/confirm",
        headers={"X-CSRF-Token": csrf},
        json={
            "name": "Kiran Kumar",
            "email": "kiran@example.com",
            "phone": "9876543210",
            "links": ["https://github.com/kiran"],
            "skills": ["Python", "Flask", "React", "MongoDB", "SQL", "Git"],
            "education": ["B.Tech in Computer Science, VTU, 2026"],
            "experience": [],
            "projects": ["Built a career intelligence API with Flask and MongoDB serving 500 requests."],
            "certifications": ["AWS Cloud Practitioner"],
        },
    )
    assert conf.status_code == 200

    # General ATS evaluation
    gen = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"mode": "general"},
    )
    assert gen.status_code == 201
    gen_data = gen.get_json()["data"]
    assert gen_data["total_score"] > 60
    assert len(gen_data["breakdown"]) == 7

    # Job-specific ATS evaluation
    jd = "Looking for a Backend Developer with Python, Flask, MongoDB, SQL, Docker, and Kubernetes. Preferred: AWS."
    js_ats = client.post(
        "/api/v1/ats/evaluate",
        headers={"X-CSRF-Token": csrf},
        json={"mode": "job_specific", "job_description": jd},
    )
    assert js_ats.status_code == 201
    js_data = js_ats.get_json()["data"]
    assert "Python" in js_data["matched_skills"]
    assert "Kubernetes" in js_data["missing_skills"]

    # Rewrite suggestions
    rw = client.post(
        f"/api/v1/ats/{js_data['id']}/rewrite-suggestions",
        headers={"X-CSRF-Token": csrf},
    )
    assert rw.status_code == 200
    assert len(rw.get_json()["data"]["suggestions"]) >= 1

    # PDF Report download
    pdf_rep = client.get(f"/api/v1/ats/{js_data['id']}/report")
    assert pdf_rep.status_code == 200
    assert pdf_rep.mimetype == "application/pdf"
    assert pdf_rep.data.startswith(b"%PDF-")


def test_resume_and_ats_ownership_isolation(client):
    csrf_a = _register_seeker(client, "owner_a@example.com")
    pdf_bytes = _make_pdf_bytes([
        "Owner A",
        "ownera@example.com | 9876543210",
        "Education",
        "B.Sc Computer Science",
        "Skills",
        "Python, SQL, Git",
        "Projects",
        "Built a data analysis pipeline with Python and SQL.",
    ])
    up = client.post(
        "/api/v1/resumes",
        headers={"X-CSRF-Token": csrf_a},
        data={"file": (io.BytesIO(pdf_bytes), "a.pdf")},
        content_type="multipart/form-data",
    )
    rid = up.get_json()["data"]["resume"]["id"]
    ev = client.post("/api/v1/ats/evaluate", headers={"X-CSRF-Token": csrf_a}, json={"mode": "general"})
    eid = ev.get_json()["data"]["id"]

    # Switch to User B
    client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_a})
    csrf_b = _register_seeker(client, "owner_b@example.com")

    assert client.get(f"/api/v1/resumes/{rid}").status_code == 404
    assert client.delete(f"/api/v1/resumes/{rid}", headers={"X-CSRF-Token": csrf_b}).status_code == 404
    assert client.get(f"/api/v1/ats/{eid}/report").status_code == 404
