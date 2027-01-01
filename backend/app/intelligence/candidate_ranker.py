"""Explainable hybrid candidate ranking for consented job seekers (SRD §5.5: 40/40/10/10)."""

DEGREE_KEYWORDS = ("b.tech", "b.e", "bachelor", "bsc", "bca", "m.tech", "mca", "mba", "msc", "master", "phd", "degree")


def _job_text(job: dict) -> str:
    return " ".join([
        job.get("title") or "",
        job.get("industry") or "",
        job.get("description") or "",
        " ".join(job.get("required_skills") or []),
        " ".join(job.get("preferred_skills") or []),
    ]).strip()


def _candidate_text(candidate: dict) -> str:
    parts = [
        " ".join(candidate.get("skills") or []),
        " ".join(candidate.get("target_roles") or []),
        " ".join(candidate.get("education_lines") or []),
        " ".join(candidate.get("experience_lines") or []),
    ]
    return " ".join(p for p in parts if p).strip()


def rank_candidates_for_job(job: dict, candidates: list[dict]) -> list[dict]:
    """
    Rank consented candidates strictly on job-relevant qualifications (no personal/demographic attributes).
    Weights (SRD §5.5): 40 TF-IDF cosine + 40 required skill coverage + 10 experience + 10 education,
    normalized over applicable criteria.
    """
    if not candidates:
        return []

    job_corpus = _job_text(job)
    cand_texts = [_candidate_text(c) for c in candidates]
    cos_scores = [0.0] * len(candidates)

    if job_corpus and any(t for t in cand_texts):
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics.pairwise import cosine_similarity
            vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=2000)
            mat = vec.fit_transform([job_corpus] + cand_texts)
            sims = cosine_similarity(mat[0:1], mat[1:])[0]
            cos_scores = [float(max(0.0, min(1.0, s))) for s in sims]
        except ValueError:
            cos_scores = [0.0] * len(candidates)

    req_skills = [s for s in (job.get("required_skills") or []) if s]
    exp_req = (job.get("experience_level") or "").strip().lower()
    min_years = job.get("min_years")
    edu_req = (job.get("education_requirement") or "").strip().lower()

    ranked = []
    for idx, cand in enumerate(candidates):
        cand_skills = cand.get("skills") or []
        cand_lower = {s.lower() for s in cand_skills}
        assessed = cand.get("assessed_skills") or {}

        app_weights = 40.0
        weighted_sum = 40.0 * cos_scores[idx]
        unknown_criteria = []
        reason_codes = []

        if req_skills:
            matched_skills = [s for s in req_skills if s.lower() in cand_lower]
            missing_skills = [s for s in req_skills if s.lower() not in cand_lower]
            skill_frac = len(matched_skills) / len(req_skills)
            app_weights += 40.0
            weighted_sum += 40.0 * skill_frac
            if skill_frac >= 0.6:
                reason_codes.append("HIGH_SKILL_MATCH")
        else:
            matched_skills, missing_skills = [], []

        if exp_req or min_years is not None:
            app_weights += 10.0
            exp_lines = cand.get("experience_lines") or []
            stage = (cand.get("career_stage") or "fresher").lower()
            if not exp_lines:
                unknown_criteria.append("experience")
                exp_frac = 0.0
            elif min_years is not None and min_years >= 3 and stage in ("student", "fresher"):
                exp_frac = 0.35
            else:
                exp_frac = 1.0 if len(exp_lines) >= 2 else 0.6
            weighted_sum += 10.0 * exp_frac

        if edu_req:
            app_weights += 10.0
            edu_text = " ".join(cand.get("education_lines") or []).lower()
            if not edu_text:
                unknown_criteria.append("education")
                edu_frac = 0.0
            elif any(k in edu_text for k in DEGREE_KEYWORDS):
                edu_frac = 1.0
            else:
                edu_frac = 0.5
            weighted_sum += 10.0 * edu_frac

        score = round((weighted_sum / app_weights) * 100.0, 2) if app_weights > 0 else 0.0

        verified_matches = [s for s in matched_skills if s in assessed]
        self_reported_matches = [s for s in matched_skills if s not in assessed]
        if verified_matches:
            reason_codes.append("ASSESSMENT_VERIFIED")

        ranked.append({
            **cand,
            "match_score": score,
            "matched_skills": matched_skills,
            "verified_matched_skills": verified_matches,
            "self_reported_matched_skills": self_reported_matches,
            "missing_skills": missing_skills,
            "unknown_criteria": unknown_criteria,
            "reason_codes": reason_codes,
        })

    ranked.sort(key=lambda c: (-c["match_score"], -len(c["verified_matched_skills"]), c.get("user_id", "")))
    return ranked
