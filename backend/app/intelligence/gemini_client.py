import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections import deque
from datetime import datetime, timezone

_RPM_BUCKETS = deque()


def sanitize_non_pii_prompt(text: str) -> str:
    """Redact emails, phone numbers, and long IDs before any external free-tier call."""
    cleaned = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[email]", text or "")
    cleaned = re.sub(r"\b(?:\+?\d[\d\s\-()]{7,}\d)\b", "[phone]", cleaned)
    cleaned = re.sub(r"\b[0-9a-fA-F]{24}\b", "[id]", cleaned)
    return cleaned.strip()[:600]


def _check_and_reserve_quota(db, api_key: str, daily_limit: int, rpm_limit: int) -> tuple[bool, str]:
    from flask import current_app, has_app_context
    is_testing = has_app_context() and bool(current_app.config.get("TESTING"))
    now_mono = time.monotonic()
    if not is_testing:
        while _RPM_BUCKETS and now_mono - _RPM_BUCKETS[0] > 60.0:
            _RPM_BUCKETS.popleft()
        if len(_RPM_BUCKETS) >= rpm_limit:
            return False, "rpm_limit"

    day_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fp = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:12]

    if db is not None:
        existing = db.provider_quotas.find_one({"provider": "gemini", "day": day_str, "key_fingerprint": fp})
        if existing and existing.get("count", 0) >= daily_limit:
            return False, "daily_quota_exhausted"
        res = db.provider_quotas.find_one_and_update(
            {"provider": "gemini", "day": day_str, "key_fingerprint": fp, "count": {"$lt": daily_limit}},
            {"$inc": {"count": 1}, "$set": {"updated_at": datetime.now(timezone.utc)}},
        )
        if not res:
            if not existing:
                try:
                    db.provider_quotas.insert_one({
                        "provider": "gemini",
                        "day": day_str,
                        "key_fingerprint": fp,
                        "count": 1,
                        "updated_at": datetime.now(timezone.utc),
                    })
                except Exception:
                    return False, "quota_race"
            else:
                return False, "daily_quota_exhausted"

    _RPM_BUCKETS.append(now_mono)
    return True, "ok"


def plan_with_gemini(
    db,
    role: str,
    current_page: str,
    message: str,
    tool_catalog: list[dict],
    action_catalog: list[str],
    context_flags: dict,
) -> tuple[dict | None, str]:
    """
    Use Gemini 3.5 Flash-Lite (free tier) ONLY for non-PII semantic tool planning
    and general non-sensitive career guidance. Never sends resumes, emails, or DB records.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "unconfigured"

    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    daily_limit = int(os.getenv("GEMINI_DAILY_LIMIT", "250"))
    rpm_limit = int(os.getenv("GEMINI_RPM_LIMIT", "12"))
    timeout_sec = float(os.getenv("GEMINI_TIMEOUT_SEC", "6.0"))

    ok_quota, reason = _check_and_reserve_quota(db, api_key, daily_limit, rpm_limit)
    if not ok_quota:
        return None, reason

    safe_question = sanitize_non_pii_prompt(message)
    catalog_lines = "\n".join(f"- {t['id']}: {t['description']}" for t in tool_catalog)

    system_instruction = (
        "You are the semantic router for SkillBridge, a career platform. "
        "Your job is to understand the user's intent and select which authorized SkillBridge backend tools to run. "
        "NEVER invent jobs, scores, skills, courses, or user data. "
        "Return ONLY valid JSON with keys: "
        '{"tools": string[], "action": string|null, "clarification": string|null, "career_guidance": string|null}. '
        f"User role: {role}. Current page: {current_page or '/'}. "
        f"Context flags (non-identifying): {json.dumps(context_flags)}. "
        f"Allowed tools for this role:\n{catalog_lines}\n"
        f"Allowed confirmation-gated actions for this role: {json.dumps(action_catalog)}. "
        "Rules:\n"
        "1. If the user asks for jobs matching their skills, select ['get_job_recommendations'] (NOT profile status).\n"
        "2. If the user asks multiple questions in one message, include all relevant tool IDs.\n"
        "3. If the user asks a follow-up (like 'why?', 'more details', 'how to improve'), select the tool matching last_tools.\n"
        "4. If the user asks to save/unsave a job, mark learning complete, update application status, or verify a recruiter, set 'action' to that action name.\n"
        "5. If the user asks a general non-personal career/interview question, provide concise helpful 'career_guidance' (no invented SkillBridge data and NEVER invent URLs or links).\n"
        "6. If the request is completely unrelated to careers or SkillBridge, return tools=[] and career_guidance=null."
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": [{"text": safe_question}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 300,
            "responseMimeType": "application/json",
        },
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8")
        parsed = json.loads(raw)
        text = (
            parsed.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        plan = json.loads(text)
        if not isinstance(plan, dict):
            return None, "invalid_json"
        return plan, f"gemini:{model}"
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, KeyError, IndexError):
        return None, "provider_error_fallback"
