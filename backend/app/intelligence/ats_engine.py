"""Weighted ATS Evaluation Engine (General & Job-Specific) + Non-Fabricating Rewriter.
Rubric v1.1.0: Audits content depth, achievement impact, and keyword stuffing while preserving locked weights.
"""
import re
from collections import Counter
from app.intelligence.resume_parser import extract_skills_with_evidence

RUBRIC_VERSION = "1.1.0"

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "created", "analyzed", "led",
    "managed", "improved", "optimized", "automated", "tested", "deployed", "researched",
    "coordinated", "delivered", "reduced", "increased", "engineered", "prepared", "audited",
    "launched", "architected", "streamlined", "resolved", "mentored", "validated",
}

DEGREE_KEYWORDS = {
    "b.tech", "btech", "b.e", "be", "b.sc", "bsc", "b.com", "bcom", "bba", "mba",
    "m.tech", "mtech", "m.sc", "msc", "mca", "bca", "bachelor", "master", "phd", "diploma",
}

# Target-role reference skills (canonical labels) for General ATS role-alignment hints
ROLE_SKILL_HINTS = {
    "software engineer": ["Python", "JavaScript", "SQL", "Git", "REST API", "Docker"],
    "backend developer": ["Python", "Flask", "SQL", "MongoDB", "REST API", "Docker", "Git"],
    "frontend developer": ["JavaScript", "React", "Tailwind CSS", "TypeScript", "Git"],
    "data analyst": ["Python", "SQL", "Data Analysis", "Microsoft Excel"],
    "ml engineer": ["Python", "Machine Learning", "Data Analysis", "SQL", "Docker"],
    "product analyst": ["Data Analysis", "SQL", "Microsoft Excel", "Project Management"],
}

# Metric pattern that excludes standalone years (19xx / 20xx) and long phone-like numbers
IMPACT_METRIC_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?%|\b\d+(?:\.\d+)?x\b|[$₹€£]\s?\d+(?:,\d+)*(?:\.\d+)?[kKmMbB]?|\b(?:[1-9]\d{0,3})\s*(?:\+|users|clients|requests|ms|hrs|hours|days|projects|firms|patients|tests)\b)",
    re.IGNORECASE,
)


def _detect_keyword_stuffing(raw_text: str):
    words = re.findall(r"[a-z]{3,}", raw_text.lower())
    if len(words) < 30:
        return False, 0.0, []
    counts = Counter(words)
    stop = {"and", "the", "for", "with", "from", "that", "this", "using", "into", "your"}
    filtered = [(w, c) for w, c in counts.most_common(12) if w not in stop]
    repeated = [w for w, c in filtered if c >= 6 and (c / len(words)) > 0.045]
    max_ratio = max((c / len(words) for _, c in filtered), default=0.0)
    return bool(repeated), round(max_ratio, 3), repeated


def _analyze_work_bullets(work_lines: list[str]):
    substantive = 0
    action_starts = 0
    impact_bullets = 0
    sample_metrics = []
    for line in work_lines:
        clean = line.strip("•-* \t")
        words = re.findall(r"\S+", clean)
        if len(words) >= 6:
            substantive += 1
        first_word = re.sub(r"[^a-z]", "", words[0].lower()) if words else ""
        if first_word in ACTION_VERBS:
            action_starts += 1
        hits = IMPACT_METRIC_RE.findall(clean)
        if hits:
            impact_bullets += 1
            sample_metrics.extend(hits[:2])
    return {
        "total_work_bullets": len(work_lines),
        "substantive_bullets": substantive,
        "action_verb_bullets": action_starts,
        "impact_bullets_count": impact_bullets,
        "sample_metrics": list(dict.fromkeys(sample_metrics))[:5],
    }


def evaluate_general_ats(analysis_doc: dict, career_stage: str = "fresher", target_role: str = ""):
    """Compute General ATS score (max 100) using locked SRD weights and strict content-quality subrules."""
    draft = analysis_doc.get("confirmed_snapshot") or analysis_doc.get("draft") or {}
    raw_text = analysis_doc.get("raw_text", "")
    sections = analysis_doc.get("sections_detected", [])
    parse_status = analysis_doc.get("parse_status", "parsed")

    if parse_status != "parsed" or not raw_text.strip():
        return {
            "mode": "general",
            "rubric_version": RUBRIC_VERSION,
            "total_score": 0.0,
            "breakdown": [],
            "issues": [{"severity": "high", "section": "Parsing", "message": "No selectable text found.", "evidence": "Document appears scanned or empty."}],
            "suggestions": ["Upload a selectable-text PDF or DOCX, or build your profile manually."],
            "achievement_analysis": {"total_work_bullets": 0, "substantive_bullets": 0, "action_verb_bullets": 0, "impact_bullets_count": 0, "sample_metrics": []},
            "readability_notes": ["Text extraction failed; visual layout cannot be inspected."],
            "summary": "Resume could not be parsed for ATS evaluation.",
            "matched_skills": [],
            "missing_skills": [],
        }

    issues = []
    stuffed, max_ratio, repeated_words = _detect_keyword_stuffing(raw_text)
    if stuffed:
        issues.append({
            "severity": "high",
            "section": "Skills & Keywords",
            "message": "Possible keyword stuffing detected.",
            "evidence": f"Repeated terms ({', '.join(repeated_words[:4])}) exceed normal frequency ({max_ratio:.1%}).",
        })

    # 1. Formatting & Readability (25)
    word_count = len(re.findall(r"\S+", raw_text))
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    avg_line_words = (word_count / len(lines)) if lines else 0
    length_score = 1.0 if 180 <= word_count <= 950 else (0.65 if 100 <= word_count < 180 or 950 < word_count <= 1300 else 0.3)
    sec_score = min(1.0, len(sections) / 4.0)
    line_structure_score = 1.0 if 4 <= avg_line_words <= 18 else 0.6
    fmt_frac = round(0.40 * length_score + 0.35 * sec_score + 0.25 * line_structure_score, 4)
    if stuffed:
        fmt_frac = round(fmt_frac * 0.75, 4)

    # 2. Essential Sections (20) - career stage appropriate + minimum content check
    edu_lines = draft.get("education", [])
    skills = draft.get("skills", [])
    exp_lines = draft.get("experience", [])
    proj_lines = draft.get("projects", [])
    certs = draft.get("certifications", [])

    has_edu = len(edu_lines) >= 1 and len(" ".join(edu_lines)) >= 12
    has_skills = len(skills) >= 3
    has_work_or_proj = (len(exp_lines) >= 1 or len(proj_lines) >= 1) if career_stage in ("student", "fresher") else (len(exp_lines) >= 2)
    if career_stage in ("student", "fresher"):
        essentials = [has_edu, has_skills, has_work_or_proj]
    else:
        essentials = [has_edu, has_skills, len(exp_lines) >= 2, (len(proj_lines) >= 1 or len(certs) >= 1)]
    ess_frac = round(sum(1 for x in essentials if x) / len(essentials), 4)

    # 3. Contact Completeness (10)
    has_email = bool(draft.get("email"))
    has_phone = bool(draft.get("phone"))
    has_link = bool(draft.get("links"))
    contact_frac = round((0.45 if has_email else 0) + (0.35 if has_phone else 0) + (0.20 if has_link else 0), 4)
    if not has_email or not has_phone:
        issues.append({
            "severity": "high",
            "section": "Contact",
            "message": "Incomplete contact details.",
            "evidence": f"Email present: {has_email}, Phone present: {has_phone}.",
        })
    elif not has_link:
        issues.append({
            "severity": "low",
            "section": "Contact",
            "message": "No LinkedIn, GitHub, or portfolio link detected.",
            "evidence": "Adding a verified profile URL strengthens recruiter verification.",
        })

    # 4. Skills Presentation (15) - rewards dedicated section + breadth, penalizes stuffing
    dedicated_skills = "skills" in sections
    breadth_score = min(1.0, len(skills) / 7.0)
    sec_bonus = 1.0 if dedicated_skills else 0.65
    skills_frac = round(breadth_score * sec_bonus * (0.6 if stuffed else 1.0), 4)
    if len(skills) < 5:
        issues.append({
            "severity": "medium",
            "section": "Skills",
            "message": "Limited canonical skills detected.",
            "evidence": f"Only {len(skills)} recognized taxonomy skills found.",
        })

    # 5. Experience OR Project Descriptions (15) - evaluates bullet depth, never penalizes freshers for no work history
    combined_work = (exp_lines + proj_lines) if career_stage in ("student", "fresher") else exp_lines
    ach = _analyze_work_bullets(combined_work)
    depth_frac = min(1.0, ach["substantive_bullets"] / 4.0)
    verb_frac = (ach["action_verb_bullets"] / ach["total_work_bullets"]) if ach["total_work_bullets"] else 0.0
    exp_frac = round(0.70 * depth_frac + 0.30 * min(1.0, verb_frac * 1.25), 4)
    if ach["total_work_bullets"] < 2:
        issues.append({
            "severity": "high",
            "section": "Experience / Projects",
            "message": "Insufficient experience or project descriptions.",
            "evidence": f"Found {ach['total_work_bullets']} lines; aim for 3–5 descriptive bullets.",
        })

    # 6. Education (10)
    edu_text = " ".join(edu_lines).lower()
    has_degree = any(k in edu_text for k in DEGREE_KEYWORDS)
    has_year = bool(re.search(r"\b(?:19|20)\d{2}\b", edu_text))
    edu_frac = round((0.55 if has_edu else 0.0) + (0.25 if has_degree else 0.0) + (0.20 if has_year else 0.0), 4)
    if not has_edu:
        issues.append({
            "severity": "high",
            "section": "Education",
            "message": "Education section is missing or too brief.",
            "evidence": "Include degree, institution, and graduation year.",
        })

    # 7. Language & Achievement Impact (5) - excludes years/phones!
    lower_words = set(re.findall(r"[a-z]+", raw_text.lower()))
    verb_hits = len(ACTION_VERBS.intersection(lower_words))
    impact_ratio = min(1.0, ach["impact_bullets_count"] / 2.0)
    lang_frac = round(min(1.0, (min(verb_hits, 5) / 5.0) * 0.50 + impact_ratio * 0.50), 4)
    if ach["impact_bullets_count"] == 0:
        issues.append({
            "severity": "medium",
            "section": "Achievement Impact",
            "message": "No quantified project or work outcomes detected.",
            "evidence": "Metrics (e.g., %, latency, users, or scale) help demonstrate measurable impact.",
        })

    criteria = [
        ("formatting_readability", "Formatting & Readability", 25, fmt_frac, f"{word_count} words, {len(sections)} sections, avg {avg_line_words:.1f} words/line"),
        ("essential_sections", "Essential Sections", 20, ess_frac, f"Career stage: {career_stage}"),
        ("contact_completeness", "Contact Completeness", 10, contact_frac, f"Email: {has_email}, Phone: {has_phone}, Links: {has_link}"),
        ("skills_presentation", "Skills Presentation", 15, skills_frac, f"{len(skills)} canonical skills; dedicated section: {dedicated_skills}"),
        ("experience_projects", "Experience / Projects", 15, exp_frac, f"{ach['substantive_bullets']} substantive bullets, {ach['action_verb_bullets']} action-verb starts"),
        ("education", "Education", 10, edu_frac, f"Section: {has_edu}, Degree: {has_degree}, Year: {has_year}"),
        ("language_quality", "Language & Achievement Impact", 5, lang_frac, f"{verb_hits} action verbs, {ach['impact_bullets_count']} quantified impact bullets"),
    ]

    breakdown = []
    total = 0.0
    for key, label, weight, frac, evidence in criteria:
        pts = round(weight * frac, 2)
        total += pts
        breakdown.append({
            "criterion": key,
            "label": label,
            "weight": weight,
            "fraction": frac,
            "points": pts,
            "evidence": evidence,
        })

    # Optional target-role keyword hints for General ATS
    matched_skills = list(skills)
    missing_skills = []
    role_key = (target_role or "").strip().lower()
    if role_key in ROLE_SKILL_HINTS:
        role_req = ROLE_SKILL_HINTS[role_key]
        res_lower = {s.lower() for s in skills}
        matched_skills = [s for s in role_req if s.lower() in res_lower]
        missing_skills = [s for s in role_req if s.lower() not in res_lower]

    suggestions = []
    for iss in sorted(issues, key=lambda x: {"high": 0, "medium": 1, "low": 2}[x["severity"]]):
        suggestions.append(f"[{iss['severity'].upper()}] {iss['section']}: {iss['message']} {iss['evidence']}")

    readability_notes = [
        f"Extracted {word_count} words across {len(sections)} detected sections.",
        "Limitation: Text extraction cannot inspect visual PDF layout (multi-column tables, margins, font sizes, or graphics).",
    ]

    summary = (
        f"General ATS score is {round(total, 2)}/100 ({career_stage} rubric). "
        f"Detected {len(skills)} canonical skills and {ach['impact_bullets_count']} quantified impact bullets."
    )

    return {
        "mode": "general",
        "rubric_version": RUBRIC_VERSION,
        "total_score": round(total, 2),
        "breakdown": breakdown,
        "issues": issues,
        "suggestions": suggestions,
        "achievement_analysis": ach,
        "readability_notes": readability_notes,
        "summary": summary,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
    }


def _split_jd_skills(jd_text: str):
    lower = jd_text.lower()
    pref_idx = -1
    for marker in ("preferred", "nice to have", "good to have", "bonus", "optional"):
        idx = lower.find(marker)
        if idx != -1 and (pref_idx == -1 or idx < pref_idx):
            pref_idx = idx

    if pref_idx != -1:
        req_text = jd_text[:pref_idx]
        pref_text = jd_text[pref_idx:]
    else:
        req_text = jd_text
        pref_text = ""

    req_skills = extract_skills_with_evidence(req_text)
    pref_skills = extract_skills_with_evidence(pref_text) if pref_text else []
    req_slugs = {s["slug"] for s in req_skills}
    pref_skills = [s for s in pref_skills if s["slug"] not in req_slugs]
    return req_skills, pref_skills


def evaluate_job_specific_ats(analysis_doc: dict, jd_text: str, career_stage: str = "fresher"):
    """Compute Job-Specific ATS score (max 100) using locked SRD §5.4 weights."""
    draft = analysis_doc.get("confirmed_snapshot") or analysis_doc.get("draft") or {}
    raw_text = analysis_doc.get("raw_text", "")
    if not raw_text.strip() or not (jd_text or "").strip():
        return {
            "mode": "job_specific",
            "rubric_version": RUBRIC_VERSION,
            "total_score": 0.0,
            "breakdown": [],
            "issues": [{"severity": "high", "section": "Input", "message": "Resume or Job Description missing.", "evidence": ""}],
            "suggestions": ["Both a parsed resume and a job description are required."],
            "achievement_analysis": {"total_work_bullets": 0, "substantive_bullets": 0, "action_verb_bullets": 0, "impact_bullets_count": 0, "sample_metrics": []},
            "readability_notes": [],
            "summary": "Unable to evaluate job-specific ATS.",
            "matched_skills": [],
            "missing_skills": [],
        }

    issues = []
    stuffed, max_ratio, repeated_words = _detect_keyword_stuffing(raw_text)
    if stuffed:
        issues.append({
            "severity": "high",
            "section": "Skills & Keywords",
            "message": "Possible keyword stuffing detected.",
            "evidence": f"Repeated terms ({', '.join(repeated_words[:4])}) exceed normal frequency ({max_ratio:.1%}).",
        })

    resume_skills = {s.lower(): s for s in draft.get("skills", [])}
    req_skills, pref_skills = _split_jd_skills(jd_text)

    # 1. Required Skill Coverage (40)
    if req_skills:
        matched_req = [s["label"] for s in req_skills if s["label"].lower() in resume_skills]
        missing_req = [s["label"] for s in req_skills if s["label"].lower() not in resume_skills]
        req_frac = round(len(matched_req) / len(req_skills), 4)
        req_evidence = f"{len(matched_req)}/{len(req_skills)} required taxonomy skills matched"
    else:
        matched_req, missing_req = [], []
        req_frac = 0.0
        req_evidence = "No canonical taxonomy skills detected in JD required section"
        issues.append({
            "severity": "low",
            "section": "Job Description",
            "message": "No taxonomy skills detected in the pasted JD.",
            "evidence": "Score relies more heavily on TF-IDF text similarity.",
        })

    if missing_req:
        issues.append({
            "severity": "high" if req_frac < 0.5 else "medium",
            "section": "Required Skills",
            "message": f"{len(missing_req)} required JD skill(s) not evidenced in resume.",
            "evidence": f"Missing evidence for: {', '.join(missing_req[:6])}.",
        })

    # 2. Cosine Text Relevance (25)
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=2500)
    try:
        mat = vec.fit_transform([jd_text, raw_text])
        cos = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
    except ValueError:
        cos = 0.0
    cos_frac = round(max(0.0, min(1.0, cos)), 4)
    if stuffed:
        cos_frac = round(cos_frac * 0.7, 4)

    # 3. Experience & Project Relevance (15) - gated by domain/skill relevance
    exp_lines = draft.get("experience", [])
    proj_lines = draft.get("projects", [])
    work_lines = (exp_lines + proj_lines) if career_stage in ("student", "fresher") else exp_lines
    ach = _analyze_work_bullets(work_lines)
    raw_exp = 0.7 * min(1.0, ach["substantive_bullets"] / 4.0) + 0.3 * min(1.0, ach["impact_bullets_count"] / 2.0)
    relevance_gate = min(1.0, 0.2 + 0.8 * max(req_frac, min(1.0, cos_frac * 2.5))) if req_skills else 1.0
    exp_frac = round(raw_exp * relevance_gate, 4)
    exp_evidence = f"{ach['substantive_bullets']} substantive bullets, {ach['impact_bullets_count']} quantified outcomes (domain gate: {relevance_gate:.2f})"

    # 4. Education Alignment (10)
    edu_text = " ".join(draft.get("education", [])).lower()
    jd_deg = any(k in jd_text.lower() for k in DEGREE_KEYWORDS)
    res_deg = any(k in edu_text for k in DEGREE_KEYWORDS)
    if not jd_deg:
        edu_frac = 1.0 if res_deg else 0.7
    else:
        edu_frac = 1.0 if res_deg else 0.0

    # 5. Preferred Skill / Certification Relevance (10)
    certs = draft.get("certifications", [])
    if pref_skills:
        matched_pref = [s["label"] for s in pref_skills if s["label"].lower() in resume_skills]
        pref_frac = round(len(matched_pref) / len(pref_skills), 4)
    else:
        matched_pref = []
        pref_frac = 0.7 if (certs and (not req_skills or req_frac > 0)) else (0.3 if certs else 0.3)

    criteria = [
        ("required_skill_coverage", "Required Skill Coverage", 40, req_frac, req_evidence),
        ("cosine_text_relevance", "TF-IDF Cosine Text Relevance", 25, cos_frac, f"Cosine similarity: {cos_frac:.3f}"),
        ("experience_relevance", "Experience & Project Relevance", 15, exp_frac, exp_evidence),
        ("education_alignment", "Education Alignment", 10, edu_frac, "Degree alignment checked against JD"),
        ("preferred_cert_relevance", "Preferred Skills & Certifications", 10, pref_frac, f"{len(matched_pref)} preferred skills, {len(certs)} certifications"),
    ]

    breakdown = []
    total = 0.0
    for key, label, weight, frac, evidence in criteria:
        pts = round(weight * frac, 2)
        total += pts
        breakdown.append({
            "criterion": key,
            "label": label,
            "weight": weight,
            "fraction": frac,
            "points": pts,
            "evidence": evidence,
        })

    suggestions = [f"[{i['severity'].upper()}] {i['section']}: {i['message']} {i['evidence']}" for i in issues]
    if cos_frac < 0.25:
        suggestions.append("[MEDIUM] Relevance: Align your project/experience phrasing with the job's domain terminology where accurate.")

    readability_notes = [
        f"Compared against {len(req_skills)} required and {len(pref_skills)} preferred taxonomy skills in JD.",
        "Limitation: Relevance score measures textual & skill alignment, not interview readiness or hiring probability.",
    ]

    summary = (
        f"Job-Specific ATS score is {round(total, 2)}/100. "
        f"Matched {len(matched_req)} of {len(req_skills)} required skills with {cos_frac:.2f} TF-IDF relevance."
    )

    return {
        "mode": "job_specific",
        "rubric_version": RUBRIC_VERSION,
        "total_score": round(total, 2),
        "breakdown": breakdown,
        "issues": issues,
        "suggestions": suggestions,
        "achievement_analysis": ach,
        "readability_notes": readability_notes,
        "summary": summary,
        "matched_skills": matched_req,
        "missing_skills": missing_req,
    }


def generate_rewrite_suggestions(analysis_doc: dict, ats_doc: dict):
    """Generate non-fabricating, user-approved rewrite suggestions grounded in actual resume lines."""
    draft = analysis_doc.get("confirmed_snapshot") or analysis_doc.get("draft") or {}
    suggestions = []

    work_lines = draft.get("experience", []) + draft.get("projects", [])
    for idx, line in enumerate(work_lines[:5]):
        stripped = line.strip("•-* \t")
        first_word = re.sub(r"[^a-z]", "", stripped.split(" ", 1)[0].lower()) if stripped else ""
        has_impact = bool(IMPACT_METRIC_RE.search(stripped))
        if first_word not in ACTION_VERBS and len(stripped) > 12:
            suggestions.append({
                "id": f"rw_verb_{idx}",
                "section": "Experience / Projects",
                "original": stripped,
                "proposed": f"Developed and delivered: {stripped[0].lower() + stripped[1:] if len(stripped) > 1 else stripped}",
                "reason": "Starts the bullet with an action verb for clearer ATS & recruiter readability.",
            })
        elif not has_impact and len(stripped) > 18:
            suggestions.append({
                "id": f"rw_metric_{idx}",
                "section": "Experience / Projects",
                "original": stripped,
                "proposed": f"{stripped} (add verified metric, e.g., % improvement, users, or scale if applicable)",
                "reason": "Prompts you to add an authentic measurable outcome without inventing numbers.",
            })

    if not draft.get("links"):
        suggestions.append({
            "id": "rw_links",
            "section": "Contact",
            "original": "No portfolio or LinkedIn/GitHub link detected",
            "proposed": "Add your verified LinkedIn, GitHub, or portfolio URL to your header.",
            "reason": "Completes the contact section (10% General ATS weight).",
        })

    missing = ats_doc.get("missing_skills", [])
    if missing:
        suggestions.append({
            "id": "rw_missing_skills",
            "section": "Skills",
            "original": f"Current skills: {', '.join(draft.get('skills', [])[:6]) or 'None listed'}",
            "proposed": f"Review whether you have verifiable experience in: {', '.join(missing[:5])}. Add only skills you actually possess.",
            "reason": "Improves skill alignment without fabricating qualifications.",
        })

    return suggestions
