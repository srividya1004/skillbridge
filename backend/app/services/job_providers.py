"""Jooble India REST API adapter with atomic persistent MongoDB quota, 30-min cache, and graceful fallback."""
import hashlib
import html
import re
import threading
import time
from datetime import datetime, timedelta, timezone
import requests
from flask import current_app
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError
from app.intelligence.resume_parser import extract_skills_with_evidence

_LOCK = threading.Lock()
_CACHE = {}  # fast local cache: (kw, loc, page) -> (expires_monotonic, items)
_MEM_QUOTA = {"day": "", "count": 0}
CACHE_TTL_SEC = 1800  # 30 minutes


def _key_fingerprint(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:12] if api_key else "none"


def _utc_day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def get_jooble_status():
    api_key = current_app.config.get("JOOBLE_API_KEY", "")
    limit = int(current_app.config.get("JOOBLE_DAILY_LIMIT", 100))
    today = _utc_day()
    db = current_app.extensions.get("db")
    used = 0
    if api_key and db is not None:
        doc = db.provider_quotas.find_one(
            {"provider": "jooble_india", "day": today, "key_fingerprint": _key_fingerprint(api_key)}
        )
        used = int(doc.get("count", 0)) if doc else 0
    elif api_key:
        with _LOCK:
            used = _MEM_QUOTA["count"] if _MEM_QUOTA["day"] == today else 0

    return {
        "configured": bool(api_key),
        "provider": "jooble_india",
        "daily_limit": limit,
        "daily_used": used,
        "resets_at_utc": "00:00 UTC",
        "missing_config": [] if api_key else ["JOOBLE_API_KEY"],
    }


def _clean_html(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    txt = html.unescape(txt)
    txt = txt.replace("\xa0", " ")
    return re.sub(r"\s+", " ", txt).strip()


def _infer_work_mode(location: str, title: str, snippet: str) -> str:
    blob = f"{location} {title} {snippet}".lower()
    if "remote" in blob or "work from home" in blob or "wfh" in blob:
        return "remote"
    if "hybrid" in blob:
        return "hybrid"
    if "on-site" in blob or "onsite" in blob or "in-office" in blob or "work from office" in blob:
        return "onsite"
    return ""  # Do not assume work mode when provider does not state it


def _normalize_jooble_item(item: dict) -> dict | None:
    title = (item.get("title") or "").strip()
    link = (item.get("link") or "").strip()
    if not title or not link:
        return None

    company = (item.get("company") or "Company listed on Jooble").strip()
    location = (item.get("location") or "India").strip()
    snippet = _clean_html(item.get("snippet") or "")
    ext_id = str(item.get("id") or hashlib.sha256(link.encode("utf-8")).hexdigest()[:24])

    skills_found = extract_skills_with_evidence(f"{title}\n{snippet}")
    req_skills = [s["label"] for s in skills_found]

    updated_raw = item.get("updated")
    updated_at = None
    if updated_raw:
        try:
            updated_at = datetime.fromisoformat(str(updated_raw).replace("Z", "+00:00"))
        except Exception:
            updated_at = None

    raw_type = (item.get("type") or "").strip().lower().replace("-", "_").replace(" ", "_")

    return {
        "source": "jooble",
        "external_id": ext_id,
        "source_url": link,
        "title": title,
        "company_name": company,
        "location": location,
        "work_mode": _infer_work_mode(location, title, snippet),
        "job_type": raw_type,
        "industry": skills_found[0]["industry"] if skills_found else "General",
        "description": snippet,
        "is_partial_snippet": True,
        "required_skills": req_skills,
        "preferred_skills": [],
        "salary_text": (item.get("salary") or "").strip(),
        "status": "active",
        "posted_at": None,  # Jooble provides updated_at, not original posting date
        "updated_at": updated_at,
        "expires_at": datetime.now(timezone.utc) + timedelta(days=14),
    }


def _claim_quota_slot(db, api_key: str, limit: int) -> bool:
    """Atomically reserve one daily quota slot in MongoDB (resets at midnight UTC)."""
    today = _utc_day()
    if db is None:
        with _LOCK:
            if _MEM_QUOTA["day"] != today:
                _MEM_QUOTA["day"] = today
                _MEM_QUOTA["count"] = 0
            if _MEM_QUOTA["count"] >= limit:
                return False
            _MEM_QUOTA["count"] += 1
            return True

    fp = _key_fingerprint(api_key)
    now = datetime.now(timezone.utc)
    key_filter = {"provider": "jooble_india", "day": today, "key_fingerprint": fp}
    try:
        db.provider_quotas.update_one(
            key_filter,
            {"$setOnInsert": {"count": 0, "created_at": now}},
            upsert=True,
        )
    except DuplicateKeyError:
        pass

    updated = db.provider_quotas.find_one_and_update(
        {**key_filter, "count": {"$lt": limit}},
        {"$inc": {"count": 1}, "$set": {"updated_at": now}},
        return_document=ReturnDocument.AFTER,
    )
    return updated is not None


def fetch_jooble_india_jobs(keywords: str = "", location: str = "India", page: int = 1):
    """Fetch jobs from Jooble India REST API with persistent cache, atomic quota cap, and graceful failure."""
    api_key = current_app.config.get("JOOBLE_API_KEY", "")
    if not api_key:
        return [], {"status": "unconfigured", "message": "External job search is not configured; showing saved and internal listings."}

    kw_norm = (keywords or "software").strip().lower()
    loc_norm = (location or "India").strip().lower()
    cache_tuple = (kw_norm, loc_norm, page)
    cache_key = f"jooble:{kw_norm}:{loc_norm}:{page}"
    now_mono = time.monotonic()
    now_utc = datetime.now(timezone.utc)
    db = current_app.extensions.get("db")

    # 1. Check in-memory cache first
    with _LOCK:
        cached = _CACHE.get(cache_tuple)
        if cached and cached[0] > now_mono:
            return cached[1], {"status": "cached", "message": "Served from 30-minute cache."}

    # 2. Check persistent MongoDB cache (survives server restarts)
    if db is not None:
        db_cached = db.provider_cache.find_one({"cache_key": cache_key})
        if db_cached:
            exp = db_cached.get("expires_at")
            if exp and exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp and exp > now_utc:
                items = db_cached.get("items", [])
                with _LOCK:
                    _CACHE[cache_tuple] = (now_mono + CACHE_TTL_SEC, items)
                return items, {"status": "cached", "message": "Served from persistent 30-minute cache."}

    # 3. Atomically claim daily quota slot (default 100/day, resets 00:00 UTC)
    limit = int(current_app.config.get("JOOBLE_DAILY_LIMIT", 100))
    if not _claim_quota_slot(db, api_key, limit):
        return [], {"status": "quota_exhausted", "message": "Daily external job search quota reached (resets 00:00 UTC); showing internal and saved listings."}

    # 4. Call Jooble India REST API
    try:
        resp = requests.post(
            f"https://in.jooble.org/api/{api_key}",
            headers={"Content-Type": "application/json", "User-Agent": "SkillBridge/1.0"},
            json={"keywords": keywords or "software", "location": location or "India", "page": page},
            timeout=8,
        )
        if resp.status_code != 200:
            return [], {"status": "provider_error", "message": f"External provider returned HTTP {resp.status_code}."}
        raw_jobs = resp.json().get("jobs", [])
    except requests.RequestException:
        return [], {"status": "provider_unreachable", "message": "External provider unreachable or timed out; showing internal and saved listings."}

    normalized = []
    seen_dedupe = set()
    for item in raw_jobs:
        norm = _normalize_jooble_item(item)
        if not norm:
            continue
        dedupe_key = (norm["title"].lower(), norm["company_name"].lower(), norm["location"].lower())
        if dedupe_key in seen_dedupe:
            continue
        seen_dedupe.add(dedupe_key)
        normalized.append(norm)

    with _LOCK:
        if len(_CACHE) > 200:
            _CACHE.clear()
        _CACHE[cache_tuple] = (now_mono + CACHE_TTL_SEC, normalized)

    if db is not None:
        db.provider_cache.update_one(
            {"cache_key": cache_key},
            {"$set": {"cache_key": cache_key, "items": normalized, "expires_at": now_utc + timedelta(seconds=CACHE_TTL_SEC)}},
            upsert=True,
        )

    return normalized, {"status": "live", "message": f"Fetched {len(normalized)} jobs from Jooble India."}
