import threading
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import PyMongoError

_INDEX_LOCK = threading.Lock()


def create_mongo_client(uri: str):
    """Create a single bounded MongoClient per process. Never falls back to in-memory DB."""
    if not uri:
        return None
    return MongoClient(
        uri,
        maxPoolSize=10,
        minPoolSize=1,
        serverSelectionTimeoutMS=4000,
        connectTimeoutMS=4000,
        socketTimeoutMS=8000,
        retryWrites=True,
    )


def check_db_health(client, db_name: str):
    if client is None:
        return False, "MONGODB_URI is not configured"
    try:
        client.admin.command("ping")
        _ = client[db_name].name
        return True, "connected"
    except PyMongoError as exc:
        return False, f"database unreachable: {type(exc).__name__}"


SCHEMA_VERSION = "2027-01-01-v1"


def ensure_indexes(db):
    """Create required unique and query indexes for Stage 1 collections."""
    if db is None:
        return
    if db.app_metadata.find_one({"_id": "schema_init", "version": SCHEMA_VERSION}, {"_id": 1}):
        return
    with _INDEX_LOCK:
        if db.app_metadata.find_one({"_id": "schema_init", "version": SCHEMA_VERSION}, {"_id": 1}):
            return
        _ensure_indexes_unlocked(db)
        db.app_metadata.update_one(
            {"_id": "schema_init"},
            {"$set": {"version": SCHEMA_VERSION}},
            upsert=True,
        )


def _ensure_indexes_unlocked(db):

    # users
    db.users.create_index([("email_normalized", ASCENDING)], unique=True, name="uniq_email_normalized")
    db.users.create_index([("google_sub", ASCENDING)], unique=True, sparse=True, name="uniq_google_sub_sparse")
    db.users.create_index([("role", ASCENDING), ("status", ASCENDING)], name="idx_role_status")

    # sessions (TTL auto-cleanup on expires_at)
    db.sessions.create_index([("token_hash", ASCENDING)], unique=True, name="uniq_session_token_hash")
    db.sessions.create_index([("user_id", ASCENDING)], name="idx_session_user_id")
    db.sessions.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_session_expires")

    # auth_tokens (verification / password reset)
    db.auth_tokens.create_index([("token_hash", ASCENDING)], unique=True, name="uniq_auth_token_hash")
    db.auth_tokens.create_index([("user_id", ASCENDING), ("purpose", ASCENDING)], name="idx_auth_token_user_purpose")
    db.auth_tokens.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_auth_token_expires")

    # job_seeker_profiles
    db.job_seeker_profiles.create_index([("user_id", ASCENDING)], unique=True, name="uniq_seeker_user_id")

    # recruiter_profiles
    db.recruiter_profiles.create_index([("user_id", ASCENDING)], unique=True, name="uniq_recruiter_user_id")
    db.recruiter_profiles.create_index([("verification_status", ASCENDING)], name="idx_recruiter_verification")

    # companies
    db.companies.create_index([("name_normalized", ASCENDING)], name="idx_company_name_norm")

    # audit_logs
    db.audit_logs.create_index([("actor_id", ASCENDING), ("created_at", DESCENDING)], name="idx_audit_actor_time")

    # Stage 2: resumes, resume_analyses, ats_evaluations
    db.resumes.create_index([("owner_id", ASCENDING), ("version", ASCENDING)], unique=True, name="uniq_resume_owner_version")
    db.resumes.create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_resume_owner_time")
    db.resume_analyses.create_index([("owner_id", ASCENDING), ("resume_id", ASCENDING)], name="idx_analysis_owner_resume")
    db.ats_evaluations.create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_ats_owner_time")

    # Stage 3: jobs, saved_jobs, provider_quotas, provider_cache
    db.jobs.create_index([("source", ASCENDING), ("external_id", ASCENDING)], unique=True, name="uniq_job_source_ext")
    db.jobs.create_index([("status", ASCENDING), ("posted_at", DESCENDING)], name="idx_job_status_posted")
    db.saved_jobs.create_index([("user_id", ASCENDING), ("job_id", ASCENDING)], unique=True, name="uniq_saved_user_job")
    db.provider_quotas.create_index([("provider", ASCENDING), ("day", ASCENDING), ("key_fingerprint", ASCENDING)], unique=True, name="uniq_provider_day_key")
    db.provider_cache.create_index([("cache_key", ASCENDING)], unique=True, name="uniq_provider_cache_key")
    db.provider_cache.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_provider_cache_expires")

    # Stage 4: skill_gap_reports, roadmaps, learning_progress, assessment_attempts + expandable DB catalogs
    db.skill_gap_reports.create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_gap_owner_time")
    db.roadmaps.create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_roadmap_owner_time")
    db.learning_progress.create_index([("owner_id", ASCENDING), ("item_key", ASCENDING)], unique=True, name="uniq_progress_owner_item")
    db.assessment_attempts.create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_assess_owner_time")
    db.assessment_attempts.create_index([("owner_id", ASCENDING), ("skill", ASCENDING)], name="idx_assess_owner_skill")

    db.questions.create_index([("id", ASCENDING)], unique=True, name="uniq_question_id")
    db.questions.create_index([("skill_normalized", ASCENDING), ("reviewed", ASCENDING), ("active", ASCENDING), ("difficulty", ASCENDING)], name="idx_question_lookup")
    db.learning_resources.create_index([("id", ASCENDING)], unique=True, name="uniq_resource_id")
    db.learning_resources.create_index([("skill_normalized", ASCENDING), ("active", ASCENDING), ("access_type", ASCENDING)], name="idx_resource_lookup")
    db.role_requirements.create_index([("role_key", ASCENDING)], unique=True, name="uniq_role_req_key")

    # Stage 5: applications, notifications, recruiter jobs index
    db.jobs.create_index([("recruiter_id", ASCENDING), ("status", ASCENDING), ("posted_at", DESCENDING)], name="idx_job_recruiter_status")
    db.applications.create_index([("applicant_id", ASCENDING), ("job_id", ASCENDING)], unique=True, name="uniq_app_applicant_job")
    db.applications.create_index([("job_id", ASCENDING), ("status", ASCENDING), ("submitted_at", DESCENDING)], name="idx_app_job_status")
    db.applications.create_index([("applicant_id", ASCENDING), ("submitted_at", DESCENDING)], name="idx_app_applicant_time")
    db.notifications.create_index([("recipient_id", ASCENDING), ("created_at", DESCENDING)], name="idx_notif_recipient_time")
    db.notifications.create_index([("recipient_id", ASCENDING), ("dedupe_key", ASCENDING)], unique=True, sparse=True, name="uniq_notif_dedupe")

    # Stage 6: AI Assistant conversations, messages, and confirmation nonces
    db.ai_conversations.create_index([("owner_id", ASCENDING), ("updated_at", DESCENDING)], name="idx_ai_conv_owner_time")
    db.ai_messages.create_index([("conversation_id", ASCENDING), ("created_at", ASCENDING)], name="idx_ai_msg_conv_time")
    db.ai_messages.create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_ai_msg_owner_time")
    db.ai_action_confirmations.create_index([("nonce", ASCENDING)], unique=True, name="uniq_ai_action_nonce")
    db.ai_action_confirmations.create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)], name="idx_ai_action_owner_time")
    db.ai_action_confirmations.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_ai_action_expires")

    # Stage 7A: OAuth single-use state tokens (TTL 10 min)
    db.oauth_states.create_index([("state_hash", ASCENDING)], unique=True, name="uniq_oauth_state_hash")
    db.oauth_states.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_oauth_state_expires")

    # Stage 7B: Notification preferences & durable email outbox
    db.notification_preferences.create_index([("user_id", ASCENDING)], unique=True, name="uniq_notif_pref_user")
    db.notification_preferences.create_index([("unsubscribe_token_hash", ASCENDING)], unique=True, sparse=True, name="uniq_notif_unsub_hash")
    db.email_outbox.create_index([("recipient_id", ASCENDING), ("dedupe_key", ASCENDING)], unique=True, name="uniq_outbox_recipient_dedupe")
    db.email_outbox.create_index([("status", ASCENDING), ("next_retry_at", ASCENDING)], name="idx_outbox_status_retry")
    db.email_outbox.create_index([("recipient_id", ASCENDING), ("created_at", DESCENDING)], name="idx_outbox_recipient_time")

    from app.intelligence.career_dev import ensure_career_dev_catalog

    ensure_career_dev_catalog(db)
