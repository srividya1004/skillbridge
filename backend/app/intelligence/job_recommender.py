"""Hybrid Weighted Job Recommendation Engine (SRD §5.2 & §5.5).
Locked weights: 40 TF-IDF cosine + 40 required skill coverage + 10 experience + 10 education.
Normalizes over applicable weights when a job leaves a criterion unspecified (N/A),
marks missing candidate data as 'unknown' (no unsupported credit), and never uses protected attributes.
"""
import re
from datetime import datetime, timezone

RECOMMENDER_VERSION = "1.0.0"

DEGREE_KEYWORDS = {
    "b.tech", "btech", "b.e", "be", "b.sc", "bsc", "b.com", "bcom", "bba", "mba",
    "m.tech", "mtech", "m.sc", "msc", "mca", "bca", "bachelor", "master", "phd", "diploma",
}


def build_candidate_feature_text(profile: dict, analysis_doc: dict | None = None) -> tuple[str, set[str], list[str], list[str]]:
    """Build job-relevant candidate text & skill set without personal/protected attributes."""
    confirmed = (analysis_doc or {}).get("confirmed_snapshot") or (analysis_doc or {}).get("draft") or {}
    profile_skills = profile.get("skills") or []
    resume_skills = confirmed.get("skills") or []
    all_skills = list(dict.fromkeys([s.strip() for s in (profile_skills + resume_skills) if isinstance(s, str) and s.strip()]))
    skills_lower = {s.lower() for s in all_skills}

    education = confirmed.get("education") or profile.get("education") or []
    experience = confirmed.get("experience") or profile.get("experience") or []
    projects = confirmed.get("projects") or profile.get("projects") or []
    roles = [r for r in (profile.get("target_roles") or []) if r != "Other"]
    if profile.get("other_role"):
        roles.append(profile["other_role"])

    parts = [
        " ".join(roles),
        " ".join(all_skills),
        " ".join(education),
        " ".join(experience),
        " ".join(projects),
    ]
    text = " ".join(p for p in parts if p).strip()
    return text, skills_lower, education, experience + projects


def _job_corpus_text(job: dict) -> str:
    req = " ".join(job.get("required_skills") or [])
    pref = " ".join(job.get("preferred_skills") or [])
    return f"{job.get('title', '')} {job.get('industry', '')} {req} {pref} {job.get('description', '')}".strip()


def deduplicate_jobs(jobs: list[dict]) -> list[dict]:
    seen = set()
    result = []
    # Prefer internal over external if duplicate title+company+location
    ordered = sorted(jobs, key=lambda j: (0 if j.get("source") == "internal" else 1))
    for job in ordered:
        key = (
            (job.get("title") or "").strip().lower(),
            (job.get("company_name") or "").strip().lower(),
            (job.get("location") or "").strip().lower(),
        )
        if key in seen:
            continue
        seen.add(key)
        result.append(job)
    return result


def rank_jobs_for_candidate(jobs: list[dict], profile: dict, analysis_doc: dict | None = None) -> list[dict]:
    if not jobs:
        return []

    deduped = deduplicate_jobs(jobs)
    cand_text, cand_skills_lower, cand_edu, cand_work = build_candidate_feature_text(profile, analysis_doc)

    # Fit TfidfVectorizer once on the shared corpus of active eligible jobs
    corpus = [_job_corpus_text(j) for j in deduped]
    cos_scores = [0.0] * len(deduped)
    if cand_text and any(c.strip() for c in corpus):
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity
            vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=3000)
            job_mat = vec.fit_transform(corpus)
            cand_vec = vec.transform([cand_text])
            if cand_vec.nnz > 0:
                sims = cosine_similarity(cand_vec, job_mat)[0]
                cos_scores = [float(max(0.0, min(1.0, s))) for s in sims]
        except ValueError:
            cos_scores = [0.0] * len(deduped)

    pref_modes = {m.lower() for m in (profile.get("work_modes") or [])}
    pref_loc = (profile.get("location") or "").strip().lower()
    pref_roles = [r.lower() for r in (profile.get("target_roles") or []) if r != "Other"]
    if profile.get("other_role"):
        pref_roles.append(profile["other_role"].lower())

    career_stage = profile.get("career_stage") or "fresher"
    cand_edu_text = " ".join(cand_edu).lower()
    cand_has_deg = any(k in cand_edu_text for k in DEGREE_KEYWORDS)

    ranked = []
    for idx, job in enumerate(deduped):
        cos_frac = cos_scores[idx]
        req_skills = job.get("required_skills") or []
        unknown_criteria = []
        reason_codes = []

        applicable_weights = 40.0  # TF-IDF cosine always applies (40)
        weighted_sum = 40.0 * cos_frac

        # Required Skill Coverage (40)
        if req_skills:
            matched_skills = [s for s in req_skills if s.lower() in cand_skills_lower]
            missing_skills = [s for s in req_skills if s.lower() not in cand_skills_lower]
            skill_frac = len(matched_skills) / len(req_skills)
            applicable_weights += 40.0
            weighted_sum += 40.0 * skill_frac
            if skill_frac >= 0.6:
                reason_codes.append("HIGH_SKILL_MATCH")
        else:
            matched_skills, missing_skills = [], []
            skill_frac = None  # N/A

        # Experience Alignment (10)
        exp_req = (job.get("experience_level") or "").strip().lower()
        min_years = job.get("min_years")
        if exp_req or min_years is not None:
            applicable_weights += 10.0
            if not cand_work:
                unknown_criteria.append("experience")
                exp_frac = 0.0
            elif min_years is not None and min_years >= 3 and career_stage in ("student", "fresher"):
                exp_frac = 0.35
            else:
                exp_frac = 1.0 if len(cand_work) >= 2 else 0.6
            weighted_sum += 10.0 * exp_frac
        else:
            exp_frac = None  # N/A

        # Education Alignment (10)
        edu_req = (job.get("education_requirement") or "").strip().lower()
        if edu_req:
            applicable_weights += 10.0
            if not cand_edu:
                unknown_criteria.append("education")
                edu_frac = 0.0
            elif cand_has_deg:
                edu_frac = 1.0
            else:
                edu_frac = 0.5
            weighted_sum += 10.0 * edu_frac
        else:
            edu_frac = None  # N/A

        total_score = round((weighted_sum / applicable_weights) * 100.0, 2) if applicable_weights > 0 else 0.0

        # Preference & role reasons (informational, not fabricated score)
        if pref_modes and (job.get("work_mode") or "").lower() in pref_modes:
            reason_codes.append("WORK_MODE_MATCH")
        if pref_loc and pref_loc in (job.get("location") or "").lower():
            reason_codes.append("LOCATION_MATCH")
        title_lower = (job.get("title") or "").lower()
        if any(r in title_lower for r in pref_roles):
            reason_codes.append("TARGET_ROLE_MATCH")
        if cos_frac >= 0.25:
            reason_codes.append("TEXT_RELEVANCE")
        if job.get("is_partial_snippet"):
            reason_codes.append("PARTIAL_SNIPPET")

        posted_at = job.get("posted_at")
        posted_ts = posted_at.timestamp() if isinstance(posted_at, datetime) else 0.0

        ranked.append({
            **job,
            "match_score": total_score,
            "rubric_version": RECOMMENDER_VERSION,
            "score_breakdown": {
                "tfidf_cosine": round(cos_frac, 4),
                "required_skill_coverage": round(skill_frac, 4) if skill_frac is not None else None,
                "experience_alignment": round(exp_frac, 4) if exp_frac is not None else None,
                "education_alignment": round(edu_frac, 4) if edu_frac is not None else None,
                "applicable_weight": applicable_weights,
            },
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "unknown_criteria": unknown_criteria,
            "reason_codes": reason_codes,
            "_sort_key": (-total_score, -posted_ts, str(job.get("id", ""))),
        })

    ranked.sort(key=lambda x: x["_sort_key"])
    for item in ranked:
        item.pop("_sort_key", None)
    return ranked
