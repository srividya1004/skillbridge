# SkillBridge — Database Schema & Indexes (Stage 1)
Database: MongoDB Atlas via PyMongo (`MongoClient` with `maxPoolSize=10`, `minPoolSize=1`, `serverSelectionTimeoutMS=4000`).  
No production in-memory database fallback is permitted.

## Stage 1 Collections & Indexes (`backend/app/models/db.py`)
| Collection | Key Fields | Indexes |
|---|---|---|
| `users` | `name`, `email`, `email_normalized`, `password_hash`, `role` (`job_seeker` \| `recruiter` \| `admin`), `status` (`active` \| `suspended`), `email_verified`, `google_sub`, `created_at`, `updated_at` | Unique `email_normalized`; Unique sparse `google_sub`; Compound `(role, status)` |
| `sessions` | `user_id`, `token_hash`, `csrf_token`, `revoked`, `created_at`, `expires_at` | Unique `token_hash`; `user_id`; TTL on `expires_at` (`expireAfterSeconds=0`) |
| `auth_tokens` | `user_id`, `token_hash`, `purpose`, `expires_at` | Unique `token_hash`; `(user_id, purpose)`; TTL on `expires_at` |
| `job_seeker_profiles` | `user_id`, `career_stage`, `target_roles`, `other_role`, `location`, `preferred_industries`, `work_modes`, `skills`, `availability_date`, `visibility` (default `false`), `onboarding_completed`, `resume_status` | Unique `user_id` |
| `recruiter_profiles` | `user_id`, `company_name`, `company_website`, `verification_status` (default `pending`), `correction_reason` | Unique `user_id`; `verification_status` |
| `companies` | `name`, `name_normalized`, `industry_id`, `website`, `verified` | `name_normalized` |
| `audit_logs` | `actor_id`, `role`, `operation`, `target_id`, `outcome`, `created_at` | `(actor_id, created_at)` |
| `jobs` | `source` (`internal` \| `jooble`), `external_id`, `source_url`, `title`, `company_name`, `location`, `work_mode`, `industry`, `description`, `is_partial_snippet`, `required_skills`, `status`, `posted_at`, `expires_at` | Unique `(source, external_id)`; `(status, posted_at)` |
| `saved_jobs` | `user_id`, `job_id`, `saved_at` | Unique `(user_id, job_id)` |
| `provider_quotas` | `provider`, `day` (UTC `YYYY-MM-DD`), `key_fingerprint`, `count`, `updated_at` | Unique `(provider, day, key_fingerprint)` |
| `provider_cache` | `cache_key`, `items`, `expires_at` | Unique `cache_key`; TTL on `expires_at` |
| `skill_gap_reports` | `owner_id`, `target_role`, `job_id`, `resume_id`, `report`, `created_at` | `(owner_id, created_at DESC)` |
| `roadmaps` | `owner_id`, `target_role`, `industry`, `readiness_score`, `milestones`, `created_at` | `(owner_id, created_at DESC)` |
| `learning_progress` | `owner_id`, `item_key` (`skill:*` \| `resource:*`), `status`, `updated_at` | Unique `(owner_id, item_key)` |
| `assessment_attempts` | `owner_id`, `skill`, `status`, `total_questions`, `current_difficulty`, `asked_ids`, `responses`, `score_pct`, `proficiency_label`, `created_at`, `completed_at` | `(owner_id, created_at DESC)`; `(owner_id, skill)` |
| `questions` | `id`, `skill`, `skill_normalized`, `industry`, `difficulty`, `format`, `question`, `options`, `correct_index`, `explanation`, `reviewed`, `active` | Unique `id`; `(skill_normalized, reviewed, active, difficulty)` |
| `learning_resources` | `id`, `skill`, `skill_normalized`, `industry`, `title`, `provider`, `url`, `resource_type`, `difficulty`, `language`, `access_type`, `verified_at`, `active` | Unique `id`; `(skill_normalized, active, access_type)` |
| `role_requirements` | `role_key`, `role_name`, `industry`, `required_skills`, `preferred_skills`, `active` | Unique `role_key` |
| `applications` | `applicant_id`, `job_id`, `recruiter_id`, `resume_id`, `resume_name`, `shared_skills`, `status`, `interview_details`, `status_history`, `submitted_at` | Unique `(applicant_id, job_id)`; `(job_id, status, submitted_at DESC)`; `(applicant_id, submitted_at DESC)` |
| `notifications` | `recipient_id`, `event_type`, `title`, `message`, `link`, `read`, `dedupe_key`, `created_at` | `(recipient_id, created_at DESC)`; Unique sparse `(recipient_id, dedupe_key)` |
| `ai_conversations` | `owner_id`, `role`, `title`, `context_meta`, `message_count`, `created_at`, `updated_at` | `(owner_id, updated_at DESC)` |
| `ai_messages` | `conversation_id`, `owner_id`, `sender`, `text`, `intent`, `provider_mode`, `suggestions`, `action_proposal`, `created_at` | `(conversation_id, created_at ASC)`; `(owner_id, created_at DESC)` |
| `ai_action_confirmations` | `nonce`, `owner_id`, `conversation_id`, `action_name`, `args`, `preview_summary`, `status`, `created_at`, `expires_at` | Unique `nonce`; `(owner_id, created_at DESC)`; TTL `expires_at` |
| `oauth_states` | `state_hash`, `nonce`, `code_verifier`, `role`, `mode`, `used`, `created_at`, `expires_at` | Unique `state_hash`; TTL `expires_at` |
| `notification_preferences` | `user_id`, `in_app_enabled`, `email_application_updates`, `email_recruiter_updates`, `job_alerts_email`, `job_alert_frequency`, `min_match_score`, `unsubscribe_token_hash`, `last_job_alert_at` | Unique `user_id`; Unique sparse `unsubscribe_token_hash` |
| `email_outbox` | `recipient_id`, `recipient_email`, `event_type`, `dedupe_key`, `priority`, `subject`, `status`, `attempts`, `lease_until`, `next_retry_at`, `sent_at` | Unique `(recipient_id, dedupe_key)`; `(status, next_retry_at)`; `(recipient_id, created_at DESC)` |
