import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from bson.errors import InvalidId

from app.intelligence.candidate_ranker import rank_candidates_for_job
from app.intelligence.gemini_client import plan_with_gemini
from app.intelligence.job_recommender import rank_jobs_for_candidate


# Structured Tool Registry: semantic descriptions used by both Gemini & local TF-IDF planner.
TOOL_REGISTRY = [
    {
        "id": "get_greeting_help",
        "roles": ["job_seeker", "recruiter", "admin"],
        "description": "Greet the user when they say hi/hello or ask what SkillBridge AI can do.",
        "keywords": ["hello", "hi", "hey", "good morning", "good evening", "what can you do"],
        "samples": ["hi hello hey good morning", "what can you help me with"],
    },
    {
        "id": "get_platform_guidance",
        "roles": ["job_seeker", "recruiter", "admin"],
        "description": "Explain how SkillBridge pages, modules, navigation, and features work.",
        "keywords": ["how does", "where do i", "this page", "navigate", "how to use", "upload resume", "how do i"],
        "samples": ["how does this page work and where do i go", "how do i upload a resume or use skillbridge"],
    },
    # --- Job Seeker Tools ---
    {
        "id": "get_profile_resume_status",
        "roles": ["job_seeker"],
        "description": "Retrieve the user's confirmed profile skills, target roles, and active uploaded resume.",
        "keywords": ["my profile", "confirmed skills", "active resume", "uploaded resume", "which resume"],
        "samples": ["what skills are saved on my profile", "which resume is currently active", "do i have an uploaded resume"],
    },
    {
        "id": "get_ats_summary",
        "roles": ["job_seeker"],
        "description": "Retrieve and explain the user's latest ATS resume score, section breakdown, missing keywords, and improvement tips.",
        "keywords": ["ats", "resume score", "score", "improve resume", "resume feedback", "keywords", "formatting", "rubric"],
        "samples": [
            "what is my latest ats score and resume feedback",
            "why did my resume get this ats score",
            "how can i improve my resume formatting and keywords",
        ],
    },
    {
        "id": "get_skill_gap_summary",
        "roles": ["job_seeker"],
        "description": "Retrieve the user's skill gap analysis, career readiness percentage, matched skills, and missing required skills.",
        "keywords": ["skill gap", "gaps", "missing skill", "readiness", "career readiness", "target role"],
        "samples": [
            "what are my skill gaps for my target role",
            "how ready am i for my target career",
            "which skills am i missing for my goal",
        ],
    },
    {
        "id": "get_job_recommendations",
        "roles": ["job_seeker"],
        "description": "Run SkillBridge job recommendation ranking to retrieve actual job listings matching the user's skills and preferences.",
        "keywords": [
            "jobs matching",
            "jobs for my skills",
            "recommend job",
            "jobs for me",
            "matching jobs",
            "job matches",
            "find jobs",
            "opportunities",
            "openings",
            "roles fit",
        ],
        "samples": [
            "find jobs matching my skills",
            "recommend jobs that match my skills",
            "show me job openings that fit my profile",
        ],
    },
    {
        "id": "get_saved_jobs",
        "roles": ["job_seeker"],
        "description": "List jobs the user has saved/bookmarked.",
        "keywords": ["saved job", "bookmarked", "saved list"],
        "samples": ["show my saved jobs", "what jobs have i bookmarked"],
    },
    {
        "id": "get_learning_roadmap",
        "roles": ["job_seeker"],
        "description": "Retrieve the user's career roadmap milestones, completed progress, and verified Learning Hub resources.",
        "keywords": ["roadmap", "learning", "course", "resources", "study", "milestone", "learn next", "free course"],
        "samples": ["what should i learn next on my roadmap", "recommend free learning resources for my gaps"],
    },
    {
        "id": "get_assessment_status",
        "roles": ["job_seeker"],
        "description": "Retrieve completed skill assessment scores and available validated assessment skills.",
        "keywords": ["assessment", "quiz", "test score", "skill test", "proficiency"],
        "samples": ["how did i do on my skill assessments", "which skill tests can i take"],
    },
    {
        "id": "get_application_status",
        "roles": ["job_seeker"],
        "description": "Retrieve the status of the user's internal SkillBridge job applications.",
        "keywords": ["application", "applied", "interview", "shortlisted", "application status"],
        "samples": ["what is the status of my job applications", "have i been shortlisted"],
    },
    # --- Recruiter Tools ---
    {
        "id": "get_recruiter_jobs",
        "roles": ["recruiter"],
        "description": "Summarize the recruiter's verification status and active/closed job postings.",
        "keywords": ["my jobs", "job postings", "active jobs", "posted jobs", "open roles", "verification status"],
        "samples": ["summarize my active job postings", "what is my recruiter verification status"],
    },
    {
        "id": "get_recruiter_applications",
        "roles": ["recruiter"],
        "description": "Summarize applications received across the recruiter's owned job postings.",
        "keywords": ["applications", "applicants", "candidates applied", "pipeline", "shortlist"],
        "samples": ["summarize recent applications for my jobs", "how many applicants are under review"],
    },
    {
        "id": "get_consented_candidate_matches",
        "roles": ["recruiter"],
        "description": "Rank consented candidates against the recruiter's active job using SkillBridge's explainable ranking.",
        "keywords": ["match candidate", "discover talent", "top candidates", "candidate ranking", "best fit"],
        "samples": ["find consented candidates matching my job", "explain why top candidates match my role"],
    },
    {
        "id": "get_jd_guidance",
        "roles": ["recruiter"],
        "description": "Provide guidance on structuring clear, fair job descriptions.",
        "keywords": ["job description", "write jd", "draft jd", "improve jd"],
        "samples": ["help me structure a clear job description"],
    },
    # --- Admin Tools ---
    {
        "id": "get_admin_overview",
        "roles": ["admin"],
        "description": "Retrieve live platform counts (users, pending recruiters, active jobs, applications).",
        "keywords": ["platform summary", "overview", "stats", "users", "jobs count", "analytics"],
        "samples": ["give me a platform overview summary", "how many users and active jobs are on skillbridge"],
    },
    {
        "id": "get_admin_recruiter_queue",
        "roles": ["admin"],
        "description": "List pending or correction-requested recruiters awaiting admin verification.",
        "keywords": ["pending recruiter", "recruiter verification", "approve recruiter", "verification queue"],
        "samples": ["which recruiters are waiting for verification", "show pending recruiter approval requests"],
    },
    {
        "id": "get_admin_guidance",
        "roles": ["admin"],
        "description": "Explain admin moderation, recruiter approval, and catalog management workflows.",
        "keywords": ["moderation", "catalog", "audit", "suspend", "taxonomy"],
        "samples": ["how do i manage catalog items and moderation"],
    },
]

ACTION_REGISTRY = {
    "job_seeker": ["save_job", "unsave_job", "update_learning_progress"],
    "recruiter": ["update_application_status"],
    "admin": ["verify_recruiter"],
}

ACTION_PHRASES = {
    "save_job": ["save this job", "save that job", "bookmark job", "bookmark it", "save job"],
    "unsave_job": ["unsave job", "remove saved job", "remove bookmark"],
    "update_learning_progress": ["mark complete", "mark as completed", "finish milestone", "mark milestone"],
    "update_application_status": ["shortlist", "move to interview", "mark under review", "update application status", "reject application"],
    "verify_recruiter": ["approve recruiter", "approve the pending recruiter", "request correction", "verify recruiter"],
}

FOLLOW_UP_MARKERS = ("more", "details", "explain", "why", "what about", "which", "improve", "fix", "that", "this", "it", "next", "how", "breakdown")
EXACT_GREETINGS = {"hi", "hello", "hey", "hii", "helo", "good morning", "good afternoon", "good evening", "help"}


def _oid(val):
    try:
        return ObjectId(val)
    except (InvalidId, TypeError):
        return None


def _extract_ats_score(doc: dict | None):
    if not doc:
        return None
    val = doc.get("total_score")
    if val is None:
        val = doc.get("overall_score")
    return round(float(val), 2) if isinstance(val, (int, float)) else None


_VEC_CACHE = {}


def _local_plan_tools(text: str, role: str, context_meta: dict | None) -> tuple[list[str], str | None, bool]:
    cleaned = re.sub(r"[^\w\s]", " ", (text or "").strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned or cleaned in EXACT_GREETINGS:
        return ["get_greeting_help"], None, False

    # Check explicit action request first
    for act_name in ACTION_REGISTRY.get(role, []):
        if any(p in cleaned for p in ACTION_PHRASES.get(act_name, [])):
            return [], act_name, False

    if role not in _VEC_CACHE:
        role_tools = [t for t in TOOL_REGISTRY if role in t["roles"]]
        corpus = [" ".join(t["samples"] + t["keywords"] + [t["description"]]) for t in role_tools]
        from sklearn.feature_extraction.text import TfidfVectorizer
        vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        mat = vec.fit_transform(corpus)
        _VEC_CACHE[role] = (role_tools, vec, mat)

    from sklearn.metrics.pairwise import cosine_similarity
    role_tools, vec, mat = _VEC_CACHE[role]
    q_vec = vec.transform([cleaned])
    sims = cosine_similarity(q_vec, mat).flatten()

    scored = []
    for idx, tool in enumerate(role_tools):
        kw_hits = sum(1 for kw in tool["keywords"] if kw in cleaned)
        weight = 0.10 if tool["id"] == "get_greeting_help" else 0.28
        sc = float(sims[idx]) + min(0.6, kw_hits * weight)
        scored.append((sc, tool["id"]))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_tools = [tid for sc, tid in scored if sc >= 0.22 and tid != "get_greeting_help"][:2]

    is_followup = any(m in cleaned for m in FOLLOW_UP_MARKERS) and len(cleaned.split()) <= 10
    if not top_tools and is_followup and context_meta and context_meta.get("last_tools"):
        valid_ids = {t["id"] for t in role_tools}
        prev = [t for t in context_meta["last_tools"] if t in valid_ids and t != "get_greeting_help"]
        if prev:
            return prev, None, True

    if not top_tools:
        if scored and scored[0][0] >= 0.16:
            return [scored[0][1]], None, is_followup
        return [], None, False

    return top_tools, None, is_followup


def get_role_suggestions(role: str) -> list[str]:
    if role == "recruiter":
        return [
            "Summarize my active job postings",
            "Find consented candidates matching my job",
            "Summarize recent applications for my jobs",
            "Help me structure a clear job description",
        ]
    if role == "admin":
        return [
            "Give me a platform overview summary",
            "Which recruiters are waiting for verification?",
            "How do I manage catalog items and moderation?",
        ]
    return [
        "Explain my latest ATS score and resume feedback",
        "Find jobs matching my skills",
        "What are my skill gaps for my target role?",
        "What should I learn next on my roadmap?",
        "What is the status of my job applications?",
    ]


def _create_action_proposal(db, owner_id, conversation_id, action_name: str, args: dict, preview_summary: str):
    nonce = secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=10)
    db.ai_action_confirmations.insert_one({
        "nonce": nonce,
        "owner_id": owner_id,
        "conversation_id": conversation_id,
        "action_name": action_name,
        "args": args,
        "preview_summary": preview_summary,
        "status": "pending",
        "created_at": now,
        "expires_at": expires_at,
    })
    return {
        "nonce": nonce,
        "action_name": action_name,
        "preview_summary": preview_summary,
        "status": "pending",
        "expires_at": expires_at.isoformat(),
    }


def _page_guidance_reply(role: str, current_page: str) -> str:
    p = (current_page or "").lower()
    if role == "recruiter":
        if "/jobs" in p:
            return "On **Manage Jobs**, you can create, edit, publish, or close internal job listings once your company verification is approved."
        if "/talent" in p:
            return "On **Discover Talent**, you can rank candidates who explicitly opted into recruiter discovery against your active job requirements."
        if "/company" in p:
            return "On **Company Profile**, keep your company details up to date. Updating a rejected or correction-requested profile resubmits it for admin review."
        return (
            "Your recruiter workspace includes:\n"
            "- **Dashboard** (`/recruiter`): View verification status, active jobs, and pipeline counts.\n"
            "- **Manage Jobs** (`/recruiter/jobs`): Publish and manage openings.\n"
            "- **Discover Talent** (`/recruiter/talent`): Review consented candidate matches.\n"
            "- **Company Profile** (`/recruiter/company`): Update verification details."
        )
    if role == "admin":
        if "/recruiters" in p:
            return "On **Recruiter Approvals**, review pending company profiles and approve them or request corrections with a clear reason."
        if "/taxonomy" in p:
            return "On **Catalog & Audit**, you can add skills, career roles, learning resources, and assessment questions without code changes, and inspect audit logs."
        return (
            "Your admin workspace includes:\n"
            "- **Overview** (`/admin`): Platform analytics with date-range filtering.\n"
            "- **Recruiter Approvals** (`/admin/recruiters`): Verify company accounts.\n"
            "- **Users & Jobs** (`/admin/users`): Moderate accounts and job listings.\n"
            "- **Catalog & Audit** (`/admin/taxonomy`): Expand SkillBridge's MongoDB catalogs."
        )
    if "/resume" in p:
        return "On **Resume Analyzer**, upload a PDF or DOCX resume (or build a manual profile), review extracted skills and sections, and confirm your active resume."
    if "/ats" in p:
        return "On **ATS Checker**, select any uploaded resume, run a **General** or **Job-Specific** evaluation, inspect section scores, apply approved rewrites, or download a PDF report."
    if "/jobs" in p:
        return "On **Job Explorer**, search across industries, switch between **Recommended for You** and **Browse All Jobs**, save roles, or apply to internal openings."
    if "/gaps" in p:
        return "On **Skill Gap**, compare your confirmed skills against a target role or job to see matched skills, missing skills, and readiness."
    if "/roadmap" in p:
        return "On **Roadmap**, explore your interactive skill tree for one or more target roles and click any node to view resources and assessments."
    return (
        "Here are the main tools in your SkillBridge workspace:\n"
        "- **Resume Analyzer** (`/seeker/resume`): Upload PDF/DOCX resumes and confirm extracted skills.\n"
        "- **ATS Checker** (`/seeker/ats`): Check General or Job-Specific ATS readiness.\n"
        "- **Job Explorer** (`/seeker/jobs`): Search jobs and view personalized matches.\n"
        "- **Skill Gap**, **Roadmap**, **Learning Hub**, and **Assessments**: Plan learning and verify skills."
    )


def _run_tool(db, user, tool_id: str, message: str, new_meta: dict, current_page: str, is_followup: bool) -> tuple[str, list[str]]:
    uid = user["_id"]
    role = user.get("role", "job_seeker")
    msg_l = (message or "").lower()

    if tool_id == "get_greeting_help":
        if role == "job_seeker":
            profile = db.job_seeker_profiles.find_one({"user_id": uid}) or {}
            skills = profile.get("skills") or []
            return (
                f"Hi {user.get('name') or 'there'}! Ask me anything about your resume, ATS score, skill gaps, job matches, roadmap, or applications.\n"
                f"Your profile currently lists **{len(skills)}** confirmed skill(s).",
                get_role_suggestions("job_seeker")[:3],
            )
        if role == "recruiter":
            rec = db.recruiter_profiles.find_one({"user_id": uid}) or {}
            return (
                f"Hi {user.get('name') or 'there'}! Your recruiter verification status is **{rec.get('verification_status', 'pending')}**. Ask me about your jobs, applications, or consented candidate matches.",
                get_role_suggestions("recruiter")[:3],
            )
        return (
            f"Hi {user.get('name') or 'Admin'}! I can summarize live platform metrics, check pending recruiter verifications, or guide you through moderation.",
            get_role_suggestions("admin"),
        )

    if tool_id == "get_platform_guidance":
        return _page_guidance_reply(role, current_page), get_role_suggestions(role)[:3]

    # --- Job Seeker Tools ---
    if role == "job_seeker":
        profile = db.job_seeker_profiles.find_one({"user_id": uid}) or {}

        if tool_id == "get_profile_resume_status":
            resumes = list(db.resumes.find({"owner_id": uid}).sort("created_at", -1).limit(5))
            active_id = profile.get("active_resume_id")
            active_doc = next((r for r in resumes if r["_id"] == active_id), resumes[0] if resumes else None)
            skills = profile.get("skills") or []
            roles = [r for r in (profile.get("target_roles") or []) if r != "Other"]
            return (
                "### Your Profile & Resume Status\n"
                f"- **Confirmed skills ({len(skills)})**: {', '.join(skills[:12]) if skills else 'None confirmed yet'}\n"
                f"- **Target roles**: {', '.join(roles) if roles else 'Not set yet'}\n"
                f"- **Uploaded resumes**: {len(resumes)}"
                + (f" (Active: **{active_doc.get('filename') or active_doc.get('original_filename') or 'Resume'}**)" if active_doc else ""),
                ["Explain my latest ATS score and resume feedback", "Find jobs matching my skills"],
            )

        if tool_id == "get_ats_summary":
            all_ats = list(db.ats_evaluations.find({"owner_id": uid}).sort("created_at", -1).limit(10))
            valid_ats = [d for d in all_ats if _extract_ats_score(d) is not None]
            if not valid_ats:
                return (
                    "You don't have a completed ATS evaluation yet. Open **ATS Checker** (`/seeker/ats`), select a resume, and run an evaluation.",
                    ["Find jobs matching my skills", "What are my skill gaps for my target role?"],
                )
            active_rid = profile.get("active_resume_id")
            latest_ats = next((d for d in valid_ats if active_rid and d.get("resume_id") == active_rid), valid_ats[0])
            score = _extract_ats_score(latest_ats)
            mode_label = "Job-Specific" if latest_ats.get("mode") == "job_specific" else "General"
            resume_label = latest_ats.get("resume_name") or "your selected resume"
            target_role = latest_ats.get("target_role")
            rubric_v = latest_ats.get("rubric_version", "1.1.0")
            created_at = latest_ats.get("created_at")
            date_str = created_at.strftime("%d %b %Y") if isinstance(created_at, datetime) else "recent"
            missing_kw = (latest_ats.get("missing_keywords") or [])[:6]
            suggestions = (latest_ats.get("suggestions") or [])[:4]
            criteria = latest_ats.get("criteria") or latest_ats.get("breakdown") or []

            if is_followup or any(w in msg_l for w in ("why", "breakdown", "section", "format", "improve", "detail")):
                lines = [
                    f"### ATS Breakdown for {resume_label} ({mode_label}, {score}/100)",
                    f"Evaluated on {date_str} (Rubric v{rubric_v})" + (f" for **{target_role}**" if target_role else "") + ".",
                ]
                if isinstance(criteria, list) and criteria:
                    for c in criteria[:6]:
                        if isinstance(c, dict):
                            cname = c.get("label") or c.get("name") or c.get("criterion")
                            cscore = c.get("weighted_score") if c.get("weighted_score") is not None else c.get("score")
                            cmax = c.get("weight") or c.get("max_score")
                            if cname and cscore is not None:
                                lines.append(f"- **{cname}**: {cscore}" + (f"/{cmax}" if cmax else ""))
                if suggestions:
                    lines.append("**Priority improvements:**")
                    for s in suggestions[:3]:
                        txt = s.get("text") or s.get("suggestion") or s.get("title") or str(s) if isinstance(s, dict) else str(s)
                        lines.append(f"- {txt}")
                if missing_kw:
                    lines.append(f"**Missing keywords (add only if genuinely true):** {', '.join(missing_kw)}")
                return "\n".join(lines), ["Find jobs matching my skills", "What are my skill gaps for my target role?"]

            top_tips = "; ".join(
                (s.get("text") or s.get("suggestion") or s.get("title") or str(s)) if isinstance(s, dict) else str(s)
                for s in suggestions[:2]
            )
            return (
                f"Your latest **{mode_label} ATS evaluation** for **{resume_label}** ({date_str}) scored **{score}/100**"
                + (f" for **{target_role}**" if target_role else "")
                + ".\n"
                + (f"- **Missing keywords** (only if genuine): {', '.join(missing_kw)}\n" if missing_kw else "")
                + (f"- **Top suggestions**: {top_tips}" if top_tips else "- Ask \"Show my ATS breakdown\" for section-by-section details."),
                ["Show my ATS breakdown", "What are my skill gaps for my target role?"],
            )

        if tool_id == "get_skill_gap_summary":
            latest_gap = db.skill_gap_reports.find_one({"owner_id": uid}, sort=[("created_at", -1)])
            if not latest_gap:
                return (
                    "I couldn't find a saved Skill Gap report yet. Open **Skill Gap** (`/seeker/gaps`) and choose a target role.",
                    ["Explain my latest ATS score and resume feedback", "What should I learn next on my roadmap?"],
                )
            role_title = latest_gap.get("target_role", "your target role")
            readiness = latest_gap.get("readiness_score")
            missing = (latest_gap.get("missing_required") or [])[:6]
            matched = (latest_gap.get("matched_required") or [])[:6]
            readiness_txt = f"{readiness}%" if readiness is not None else "Not fully calculated (partial job details)"
            if missing:
                new_meta["last_skill"] = missing[0]
            return (
                f"For **{role_title}**, your calculated skill readiness is **{readiness_txt}**.\n"
                f"- **Matched skills**: {', '.join(matched) if matched else 'None recorded yet'}\n"
                f"- **Missing required skills**: {', '.join(missing) if missing else 'None — all listed required skills are covered!'}",
                ["What should I learn next on my roadmap?", "Find jobs matching my skills"],
            )

        if tool_id == "get_job_recommendations":
            active_jobs = list(db.jobs.find({"status": "active"}).sort("posted_at", -1).limit(40))
            if not active_jobs:
                return (
                    "There are currently no active job listings stored in SkillBridge. Open **Job Explorer** (`/seeker/jobs`) and run a search to fetch fresh opportunities.",
                    ["What is the status of my job applications?"],
                )
            ranked_jobs = rank_jobs_for_candidate(active_jobs, profile)
            top = ranked_jobs[:3]
            lines = ["### Top Matching Jobs for Your Profile"]
            for idx, job in enumerate(top, 1):
                sc = job.get("match_score") or 0
                missing = (job.get("missing_skills") or [])[:3]
                ext_url = str(job.get("apply_url") or job.get("url") or "").strip()
                link_part = (
                    f" — [View listing]({ext_url})"
                    if ext_url.startswith("https://")
                    else " — [Open in Job Explorer](/seeker/jobs)"
                )
                lines.append(
                    f"{idx}. **{job.get('title')}** at {job.get('company_name') or 'Company'} ({job.get('location') or 'Location not specified'}) — Match: **{sc}%**"
                    + (f" | Missing: {', '.join(missing)}" if missing else "")
                    + link_part
                )
            first_job = top[0]
            new_meta["last_job_id"] = str(first_job["_id"])
            new_meta["last_job_title"] = first_job.get("title", "this job")
            lines.append("\nSay \"Save this job\" if you'd like me to bookmark the top match (I'll ask you to confirm first).")
            return "\n".join(lines), ["Save this job", "Show my saved jobs"]

        if tool_id == "get_saved_jobs":
            saved = list(db.saved_jobs.find({"user_id": uid}).sort("created_at", -1).limit(10))
            if not saved:
                return "You don't have any saved jobs yet. Browse **Job Explorer** (`/seeker/jobs`) or ask me to recommend jobs.", ["Find jobs matching my skills"]
            job_ids = [s["job_id"] for s in saved]
            jobs_map = {j["_id"]: j for j in db.jobs.find({"_id": {"$in": job_ids}})}
            titles = [f"- **{jobs_map[jid].get('title')}** ({jobs_map[jid].get('company_name') or 'Company'})" for jid in job_ids if jid in jobs_map]
            if job_ids and job_ids[0] in jobs_map:
                new_meta["last_job_id"] = str(job_ids[0])
                new_meta["last_job_title"] = jobs_map[job_ids[0]].get("title", "this job")
            return f"You have **{len(saved)}** saved job(s):\n" + "\n".join(titles[:5]), ["Find jobs matching my skills"]

        if tool_id == "get_learning_roadmap":
            roadmap = db.roadmaps.find_one({"owner_id": uid}, sort=[("updated_at", -1), ("created_at", -1)])
            if not roadmap:
                return "You don't have a personalized Career Roadmap yet. Open **Roadmap** (`/seeker/roadmap`) to generate your skill tree.", ["What are my skill gaps for my target role?"]
            nodes = roadmap.get("nodes") or roadmap.get("milestones") or []
            completed_docs = {d["item_key"]: d for d in db.learning_progress.find({"owner_id": uid, "status": "completed"})}
            pending_nodes = [n for n in nodes if (n.get("skill") or n.get("id")) not in completed_docs]
            next_skill = (pending_nodes[0].get("skill") or pending_nodes[0].get("title")) if pending_nodes else None
            if next_skill:
                new_meta["last_skill"] = next_skill
                res_list = list(db.learning_resources.find({"skill_normalized": next_skill.lower(), "active": True}).limit(2))
                res_lines = []
                for r in res_list:
                    r_url = str(r.get("url") or "").strip()
                    r_title = r.get("title") or "Resource"
                    r_meta = f"({r.get('provider')}, {r.get('access_type', 'free').replace('_', ' ')})"
                    if r_url.startswith("https://") and r.get("link_status") != "broken":
                        res_lines.append(f"- [{r_title}]({r_url}) {r_meta}")
                    else:
                        res_lines.append(f"- {r_title} {r_meta} — link unavailable/unverified")
                return (
                    f"Your roadmap for **{roadmap.get('target_role', 'your career goal')}** has **{len(completed_docs)}** completed milestone(s) and **{len(pending_nodes)}** remaining.\n"
                    f"Next recommended focus: **{next_skill}**."
                    + ("\nVerified Learning Hub resources:\n" + "\n".join(res_lines) if res_lines else ""),
                    [f"Mark {next_skill} as completed", "Show my assessment results"],
                )
            return f"All milestones on your **{roadmap.get('target_role', 'current')}** roadmap are completed!", ["Show my assessment results"]

        if tool_id == "get_assessment_status":
            attempts = list(db.assessment_attempts.find({"owner_id": uid, "status": "completed"}).sort("completed_at", -1).limit(5))
            avail_skills = sorted(db.questions.distinct("skill", {"reviewed": True, "active": True}))
            if not attempts:
                return f"You haven't completed any skill assessments yet. Validated assessments are available for: {', '.join(avail_skills[:8])}.", ["What should I learn next on my roadmap?"]
            lines = ["### Recent Skill Assessments"]
            for a in attempts[:3]:
                lines.append(f"- **{a.get('skill')}**: {a.get('score_pct')}% ({a.get('proficiency_label', 'Completed')})")
            return "\n".join(lines), ["What are my skill gaps for my target role?"]

        if tool_id == "get_application_status":
            apps = list(db.applications.find({"applicant_id": uid}).sort("submitted_at", -1).limit(10))
            if not apps:
                return "You haven't submitted any internal applications on SkillBridge yet. Browse internal jobs in **Job Explorer** (`/seeker/jobs`) to apply.", ["Find jobs matching my skills"]
            job_ids = [a["job_id"] for a in apps]
            jobs_map = {j["_id"]: j for j in db.jobs.find({"_id": {"$in": job_ids}})}
            lines = [f"You have **{len(apps)}** internal application(s):"]
            for a in apps[:5]:
                j = jobs_map.get(a["job_id"], {})
                lines.append(f"- **{j.get('title', 'Job')}** ({j.get('company_name', 'Company')}): **{a.get('status', 'applied').replace('_', ' ').title()}**")
            return "\n".join(lines), ["Find jobs matching my skills", "Show my saved jobs"]

    # --- Recruiter Tools ---
    if role == "recruiter":
        rec = db.recruiter_profiles.find_one({"user_id": uid}) or {}
        vstatus = rec.get("verification_status", "pending")
        if tool_id == "get_recruiter_jobs":
            jobs = list(db.jobs.find({"recruiter_id": uid}).sort("posted_at", -1).limit(20))
            if not jobs:
                return (
                    "You haven't posted any jobs yet."
                    + (f" Note: your recruiter account is currently **{vstatus}** and must be approved before publishing jobs." if vstatus != "approved" else " Use **Manage Jobs** (`/recruiter/jobs`) to publish your first opening."),
                    ["Help me structure a clear job description"],
                )
            active = [j for j in jobs if j.get("status") == "active"]
            new_meta["last_job_id"] = str(jobs[0]["_id"])
            new_meta["last_job_title"] = jobs[0].get("title", "Job")
            lines = [f"You have **{len(active)}** active and **{len(jobs) - len(active)}** closed job posting(s):"]
            for j in jobs[:5]:
                cnt = db.applications.count_documents({"job_id": j["_id"]})
                lines.append(f"- **{j.get('title')}** ({j.get('status')}): {cnt} application(s)")
            return "\n".join(lines), ["Summarize recent applications for my jobs", "Find consented candidates matching my job"]

        if tool_id == "get_recruiter_applications":
            jobs = list(db.jobs.find({"recruiter_id": uid}, {"_id": 1}))
            job_ids = [j["_id"] for j in jobs]
            if not job_ids:
                return "You don't have any job postings with applications yet.", ["Summarize my active job postings"]
            apps = list(db.applications.find({"job_id": {"$in": job_ids}}).sort("submitted_at", -1).limit(50))
            if not apps:
                return "None of your job postings have received applications yet.", ["Find consented candidates matching my job"]
            counts = {}
            for a in apps:
                st = a.get("status", "applied")
                counts[st] = counts.get(st, 0) + 1
            new_meta["last_application_id"] = str(apps[0]["_id"])
            summary = ", ".join(f"{k.replace('_', ' ').title()}: {v}" for k, v in counts.items())
            return f"Across your **{len(job_ids)}** job(s), you have **{len(apps)}** application(s) ({summary}). Hiring decisions always remain yours.", ["Shortlist the latest applicant"]

        if tool_id == "get_consented_candidate_matches":
            if vstatus != "approved":
                return f"Candidate discovery is available once your recruiter account is approved (current status: **{vstatus}**).", ["Summarize my active job postings"]
            job = db.jobs.find_one({"recruiter_id": uid, "status": "active"}, sort=[("posted_at", -1)])
            if not job:
                return "Publish an active job first so I can explain candidate skill matches against its requirements.", []
            profiles = list(db.job_seeker_profiles.find({"visibility": True}).limit(100))
            if not profiles:
                return "No consented candidates have opted into recruiter discovery yet.", []
            candidates = [
                {
                    "user_id": str(p["user_id"]),
                    "display_name": "Consented Candidate",
                    "skills": p.get("skills") or [],
                    "assessed_skills": {},
                    "career_stage": p.get("career_stage", "fresher"),
                    "education_lines": [],
                    "experience_lines": [],
                }
                for p in profiles
            ]
            ranked = rank_candidates_for_job(job, candidates)[:3]
            lines = [f"Top consented candidate matches for **{job.get('title')}** (final hiring decisions remain yours):"]
            for idx, c in enumerate(ranked, 1):
                lines.append(
                    f"{idx}. Match **{c.get('score')}%** — Matched: {', '.join(c.get('matched_skills') or ['None'])}; Missing: {', '.join(c.get('missing_skills') or ['None'])}"
                )
            return "\n".join(lines), ["Summarize recent applications for my jobs"]

        if tool_id == "get_jd_guidance":
            return (
                "To write a clear, fair job description on SkillBridge:\n"
                "1. Use a specific role title and industry.\n"
                "2. Separate **Required Skills** from **Nice-to-Have Skills**.\n"
                "3. Include location, work mode, and experience expectations honestly.",
                ["Summarize my active job postings"],
            )

    # --- Admin Tools ---
    if role == "admin":
        if tool_id == "get_admin_overview":
            return (
                "### Live Platform Summary\n"
                f"- **Users**: {db.users.count_documents({})}\n"
                f"- **Pending recruiter verifications**: {db.recruiter_profiles.count_documents({'verification_status': 'pending'})}\n"
                f"- **Active jobs**: {db.jobs.count_documents({'status': 'active'})}\n"
                f"- **Total internal applications**: {db.applications.count_documents({})}",
                ["Which recruiters are waiting for verification?"],
            )
        if tool_id == "get_admin_recruiter_queue":
            pending = list(db.recruiter_profiles.find({"verification_status": {"$in": ["pending", "correction_requested"]}}).limit(5))
            if not pending:
                return "There are no recruiters currently waiting in the verification queue.", ["Give me a platform overview summary"]
            new_meta["last_recruiter_user_id"] = str(pending[0]["user_id"])
            new_meta["last_recruiter_company"] = pending[0].get("company_name", "Company")
            lines = [f"There are **{len(pending)}** recruiter request(s) needing review:"]
            for r in pending:
                lines.append(f"- **{r.get('company_name') or 'Company'}** ({r.get('verification_status')})")
            return "\n".join(lines), ["Approve the pending recruiter request"]
        if tool_id == "get_admin_guidance":
            return _page_guidance_reply("admin", "/admin"), ["Which recruiters are waiting for verification?"]

    return "", []


def _propose_action(db, user, action_name: str, message: str, new_meta: dict, conversation_id):
    uid = user["_id"]
    role = user.get("role", "job_seeker")

    if action_name == "save_job" and role == "job_seeker":
        jid = new_meta.get("last_job_id")
        jtitle = new_meta.get("last_job_title")
        if not jid:
            j = db.jobs.find_one({"status": "active"}, sort=[("posted_at", -1)])
            if j:
                jid, jtitle = str(j["_id"]), j.get("title", "Job")
        if not jid:
            return "I couldn't find an active job to save. Ask me to recommend jobs first, then tell me to save one.", None
        prop = _create_action_proposal(db, uid, conversation_id, "save_job", {"job_id": jid}, f"Save \"{jtitle}\" to your Saved Jobs list.")
        return f"Please confirm if you want me to save **{jtitle}** to your Saved Jobs.", prop

    if action_name == "unsave_job" and role == "job_seeker":
        jid = new_meta.get("last_job_id")
        jtitle = new_meta.get("last_job_title") or "this job"
        if not jid:
            s = db.saved_jobs.find_one({"user_id": uid}, sort=[("created_at", -1)])
            if s:
                jid = str(s["job_id"])
                j = db.jobs.find_one({"_id": s["job_id"]})
                jtitle = j.get("title", "this job") if j else "this job"
        if not jid:
            return "You don't have any saved jobs to remove right now.", None
        prop = _create_action_proposal(db, uid, conversation_id, "unsave_job", {"job_id": jid}, f"Remove \"{jtitle}\" from your Saved Jobs list.")
        return f"Please confirm if you want me to remove **{jtitle}** from Saved Jobs.", prop

    if action_name == "update_learning_progress" and role == "job_seeker":
        skill = new_meta.get("last_skill")
        if not skill:
            rm = db.roadmaps.find_one({"owner_id": uid}, sort=[("updated_at", -1)])
            nodes = (rm or {}).get("nodes") or (rm or {}).get("milestones") or []
            if nodes:
                skill = nodes[0].get("skill") or nodes[0].get("title")
        if not skill:
            return "I couldn't identify a roadmap skill to update. Open your Career Roadmap first.", None
        prop = _create_action_proposal(db, uid, conversation_id, "update_learning_progress", {"item_key": skill, "status": "completed"}, f"Mark learning milestone \"{skill}\" as completed.")
        return f"Please confirm if you want me to mark **{skill}** as completed in your learning progress.", prop

    if action_name == "update_application_status" and role == "recruiter":
        rec = db.recruiter_profiles.find_one({"user_id": uid}) or {}
        if rec.get("verification_status") != "approved":
            return f"Only approved recruiters can update application statuses (current status: **{rec.get('verification_status', 'pending')}**).", None
        app_id = new_meta.get("last_application_id")
        if not app_id:
            jobs = list(db.jobs.find({"recruiter_id": uid}, {"_id": 1}))
            ad = db.applications.find_one({"job_id": {"$in": [j["_id"] for j in jobs]}}, sort=[("submitted_at", -1)])
            if ad:
                app_id = str(ad["_id"])
        if not app_id:
            return "I couldn't find an application on your jobs to update.", None
        msg_l = message.lower()
        next_st = "interview" if "interview" in msg_l else "shortlisted" if "shortlist" in msg_l else "rejected" if "reject" in msg_l else "under_review"
        prop = _create_action_proposal(db, uid, conversation_id, "update_application_status", {"application_id": app_id, "status": next_st}, f"Update application {app_id[-6:]} status to \"{next_st.replace('_', ' ').title()}\".")
        return f"Please confirm if you want me to update this application status to **{next_st.replace('_', ' ').title()}**.", prop

    if action_name == "verify_recruiter" and role == "admin":
        rec_uid = new_meta.get("last_recruiter_user_id")
        company = new_meta.get("last_recruiter_company")
        if not rec_uid:
            pd = db.recruiter_profiles.find_one({"verification_status": "pending"})
            if pd:
                rec_uid, company = str(pd["user_id"]), pd.get("company_name", "Company")
        if not rec_uid:
            return "There are no pending recruiter verification requests right now.", None
        act_val = "request_correction" if "correction" in message.lower() else "approve"
        prop = _create_action_proposal(db, uid, conversation_id, "verify_recruiter", {"recruiter_user_id": rec_uid, "action": act_val}, f"{'Approve' if act_val == 'approve' else 'Request corrections for'} recruiter \"{company}\".")
        return f"Please confirm if you want me to **{'approve' if act_val == 'approve' else 'request corrections for'}** recruiter **{company}**.", prop

    return "That action is not available for your account role.", None


def run_sie_turn(db, user: dict, message: str, conversation: dict, recent_messages: list, current_page: str = ""):
    role = user.get("role", "job_seeker")
    context_meta = conversation.get("context_meta") or {}
    new_meta = dict(context_meta)

    role_tools = [t for t in TOOL_REGISTRY if role in t["roles"]]
    valid_tool_ids = {t["id"] for t in role_tools}
    valid_actions = set(ACTION_REGISTRY.get(role, []))

    context_flags = {
        "last_tools": context_meta.get("last_tools") or [],
        "has_last_job": bool(context_meta.get("last_job_id")),
        "has_last_skill": bool(context_meta.get("last_skill")),
        "has_last_application": bool(context_meta.get("last_application_id")),
        "has_last_recruiter": bool(context_meta.get("last_recruiter_user_id")),
    }

    # 1. Try Gemini 3.5 Flash-Lite for non-PII semantic planning & career guidance
    gem_plan, gem_status = plan_with_gemini(
        db, role, current_page, message, role_tools, list(valid_actions), context_flags
    )

    tools_to_run = []
    action_to_propose = None
    clarification = None
    career_guidance = None
    is_followup = any(m in (message or "").lower() for m in FOLLOW_UP_MARKERS) and len((message or "").split()) <= 10
    provider_mode = "local_sie"

    if gem_plan:
        provider_mode = gem_status
        tools_to_run = [t for t in (gem_plan.get("tools") or []) if t in valid_tool_ids][:3]
        if gem_plan.get("action") in valid_actions:
            action_to_propose = gem_plan["action"]
        clarification = gem_plan.get("clarification")
        career_guidance = gem_plan.get("career_guidance")
    else:
        tools_to_run, action_to_propose, is_followup = _local_plan_tools(message, role, context_meta)

    # 2. Execute authorized backend tools & collect grounded replies
    parts = []
    suggestions = []
    proposal = None

    if action_to_propose:
        act_msg, proposal = _propose_action(db, user, action_to_propose, message, new_meta, conversation["_id"])
        parts.append(act_msg)

    for tid in tools_to_run:
        txt, sugs = _run_tool(db, user, tid, message, new_meta, current_page, is_followup)
        if txt:
            parts.append(txt)
        for s in sugs:
            if s not in suggestions:
                suggestions.append(s)

    if tools_to_run:
        new_meta["last_tools"] = tools_to_run
        new_meta["last_intent"] = tools_to_run[0]

    if career_guidance and not parts:
        safe_guidance = re.sub(r"https?://\S+", "[link removed]", str(career_guidance).strip())
        parts.append(safe_guidance)
        suggestions = get_role_suggestions(role)[:3]
    elif clarification and not parts:
        parts.append(str(clarification).strip())
        suggestions = get_role_suggestions(role)[:3]

    if not parts:
        reply = (
            "I don't have verified information to answer that directly. I can only answer using your authorized SkillBridge data or explain how SkillBridge features work."
        )
        intent_label = "unsupported_or_ambiguous"
        suggestions = get_role_suggestions(role)[:3]
    else:
        reply = "\n\n".join(parts)
        intent_label = action_to_propose or (tools_to_run[0] if tools_to_run else "career_guidance")

    return {
        "reply": reply,
        "intent": intent_label,
        "tools_used": tools_to_run,
        "provider_mode": provider_mode,
        "provider_note": "Gemini 3.5 Flash-Lite semantic routing + SkillBridge Intelligence Engine" if provider_mode.startswith("gemini:") else "SkillBridge Intelligence Engine (local)",
        "suggestions": suggestions[:4],
        "action_proposal": proposal,
        "context_meta": new_meta,
    }


def execute_confirmed_action(db, user: dict, nonce: str) -> tuple[bool, str, dict]:
    """Atomically claim, reauthorize, execute, and audit an allowlisted action."""
    uid = user["_id"]
    role = user.get("role")
    now = datetime.now(timezone.utc)

    action_doc = db.ai_action_confirmations.find_one_and_update(
        {"nonce": nonce, "owner_id": uid, "status": "pending", "expires_at": {"$gt": now}},
        {"$set": {"status": "executing", "executing_at": now}},
    )
    if not action_doc:
        existing = db.ai_action_confirmations.find_one({"nonce": nonce, "owner_id": uid})
        if not existing:
            return False, "Action confirmation not found.", {"code": "NOT_FOUND", "http": 404}
        if existing.get("status") in ("executed", "executing"):
            return False, "This action has already been executed.", {"code": "ALREADY_EXECUTED", "http": 409}
        if existing.get("status") == "cancelled":
            return False, "This action was cancelled.", {"code": "CANCELLED", "http": 409}
        return False, "This confirmation has expired. Please ask again.", {"code": "EXPIRED", "http": 410}

    act = action_doc.get("action_name")
    args = action_doc.get("args") or {}

    try:
        if act == "save_job":
            if role != "job_seeker":
                raise PermissionError("Only job seekers can save jobs.")
            jid = _oid(args.get("job_id"))
            job = db.jobs.find_one({"_id": jid, "status": "active"}) if jid else None
            if not job:
                raise ValueError("Selected job is no longer active.")
            db.saved_jobs.update_one(
                {"user_id": uid, "job_id": jid},
                {"$setOnInsert": {"user_id": uid, "job_id": jid, "created_at": now}},
                upsert=True,
            )
            result_msg = f"Saved \"{job.get('title')}\" to your Saved Jobs."

        elif act == "unsave_job":
            if role != "job_seeker":
                raise PermissionError("Only job seekers can remove saved jobs.")
            jid = _oid(args.get("job_id"))
            if not jid:
                raise ValueError("Invalid job reference.")
            db.saved_jobs.delete_one({"user_id": uid, "job_id": jid})
            result_msg = "Removed the job from your Saved Jobs."

        elif act == "update_learning_progress":
            if role != "job_seeker":
                raise PermissionError("Only job seekers can update learning progress.")
            item_key = str(args.get("item_key") or "").strip()[:120]
            status_val = args.get("status") if args.get("status") in ("completed", "in_progress") else "completed"
            if not item_key:
                raise ValueError("Learning item is required.")
            db.learning_progress.update_one(
                {"owner_id": uid, "item_key": item_key},
                {"$set": {"owner_id": uid, "item_key": item_key, "status": status_val, "updated_at": now}},
                upsert=True,
            )
            result_msg = f"Updated learning progress for \"{item_key}\" to {status_val}."

        elif act == "update_application_status":
            if role != "recruiter":
                raise PermissionError("Only recruiters can update application status.")
            rec = db.recruiter_profiles.find_one({"user_id": uid}) or {}
            if rec.get("verification_status") != "approved":
                raise PermissionError("Recruiter account must be approved first.")
            aid = _oid(args.get("application_id"))
            app_doc = db.applications.find_one({"_id": aid}) if aid else None
            if not app_doc:
                raise ValueError("Application not found.")
            job = db.jobs.find_one({"_id": app_doc["job_id"], "recruiter_id": uid})
            if not job:
                raise PermissionError("You do not own the job for this application.")
            next_st = args.get("status")
            if next_st not in ("under_review", "shortlisted", "interview", "selected", "rejected"):
                raise ValueError("Invalid application status.")
            db.applications.update_one(
                {"_id": aid},
                {
                    "$set": {"status": next_st, "updated_at": now},
                    "$push": {"history": {"status": next_st, "changed_at": now, "by": "recruiter_ai"}},
                },
            )
            db.notifications.insert_one({
                "recipient_id": app_doc["applicant_id"],
                "type": "application_status",
                "title": f"Application update: {job.get('title', 'Job')}",
                "message": f"Your application status is now {next_st.replace('_', ' ').title()}.",
                "read": False,
                "created_at": now,
            })
            result_msg = f"Updated application status to {next_st.replace('_', ' ').title()} and notified the applicant."

        elif act == "verify_recruiter":
            if role != "admin":
                raise PermissionError("Only administrators can verify recruiters.")
            rec_uid = _oid(args.get("recruiter_user_id"))
            rec = db.recruiter_profiles.find_one({"user_id": rec_uid}) if rec_uid else None
            if not rec:
                raise ValueError("Recruiter profile not found.")
            act_val = args.get("action")
            next_v = "approved" if act_val == "approve" else "correction_requested"
            db.recruiter_profiles.update_one(
                {"user_id": rec_uid},
                {"$set": {"verification_status": next_v, "reviewed_at": now, "reviewed_by": uid}},
            )
            result_msg = f"Recruiter \"{rec.get('company_name', 'Company')}\" status set to {next_v}."

        else:
            raise PermissionError("Unsupported action.")

        db.ai_action_confirmations.update_one(
            {"_id": action_doc["_id"]},
            {"$set": {"status": "executed", "executed_at": now, "result_message": result_msg}},
        )
        db.audit_logs.insert_one({
            "actor_id": uid,
            "role": role,
            "operation": f"ai_action.{act}",
            "target_id": str(action_doc["_id"]),
            "outcome": "success",
            "details": {"args": args},
            "created_at": now,
        })
        return True, result_msg, {"action_name": act, "conversation_id": str(action_doc["conversation_id"])}

    except PermissionError as exc:
        db.ai_action_confirmations.update_one(
            {"_id": action_doc["_id"]},
            {"$set": {"status": "failed", "error": str(exc)}},
        )
        return False, str(exc), {"code": "FORBIDDEN", "http": 403}
    except Exception as exc:
        db.ai_action_confirmations.update_one(
            {"_id": action_doc["_id"]},
            {"$set": {"status": "failed", "error": str(exc)}},
        )
        return False, str(exc), {"code": "ACTION_FAILED", "http": 400}
