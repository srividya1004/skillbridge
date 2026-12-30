# SkillBridge — API Documentation (Stage 1)
Base URL: `/api/v1`  
Response envelope:
- Success: `{"data": <object|array>, "meta": <object>}`
- Error: `{"error": {"code": "<CODE>", "message": "<human message>", "request_id": "<id>", "details": <object>}}`

## Health
- `GET /api/v1/health/live` — Liveness probe (`200`).
- `GET /api/v1/health/ready` — Readiness probe (`200` when MongoDB is configured and reachable; `503 SERVICE_UNAVAILABLE` otherwise). Includes `google_oauth` and `email_brevo` configuration status.

## Authentication & Sessions
- `GET /api/v1/auth/providers` — Returns `{google_oauth, email_brevo}` configuration flags (no secrets).
- `POST /api/v1/auth/register` — Registers `job_seeker` or `recruiter` (`201`). Rejects `admin` (`403 FORBIDDEN_ROLE`), duplicate email (`409 EMAIL_EXISTS`), or weak password (`400 VALIDATION_ERROR`). Sets `HttpOnly` `sb_session` cookie and `sb_csrf` cookie.
- `POST /api/v1/auth/login` — Authenticates email/password (`200`). Generic `401 INVALID_CREDENTIALS` on mismatch; `403 ACCOUNT_SUSPENDED` if suspended.
- `POST /api/v1/auth/logout` — Authenticated + CSRF (`X-CSRF-Token`). Revokes session in MongoDB and clears cookies (`200`).
- `GET /api/v1/auth/me` — Authenticated (`200`). Returns current user, role, profile summary, and `csrf_token`.
- `GET /api/v1/auth/google/start`, `GET /api/v1/auth/google/callback` — Google OIDC sign-in/register with PKCE `S256`, single-use `oauth_states`, RS256 JWKS ID token signature verification, `403` admin block, and strict no-auto-link on password-only emails (`503 INTEGRATION_UNCONFIGURED` when unconfigured).
- `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password` — Rate-limited, anti-enumeration password recovery (`200` generic) via Brevo HTTP API v3 (`280/day` cap), single-use 30-min SHA-256 hashed tokens, session revocation, and audit logging (`503` when Brevo unconfigured).
- `POST /api/v1/auth/verify` — Authenticated email verification request (`503` when Brevo unconfigured).

## Resumes (Stage 2 — `job_seeker` only)
- `POST /api/v1/resumes` — Multipart upload (`file`, PDF/DOCX `<= 2 MB`, max 3 versions). Validates magic bytes/structure, stores in MongoDB GridFS, runs hybrid extraction, sets active (`201`).
- `GET /api/v1/resumes` — Lists user's resume versions (`200`).
- `GET /api/v1/resumes/{id}` — Returns resume metadata and latest analysis (`200` / `404`).
- `DELETE /api/v1/resumes/{id}` — CSRF required. Deletes GridFS blob, analyses, and reassigns active resume if needed (`200`).
- `POST /api/v1/resumes/{id}/activate` — CSRF required. Sets selected resume active (`200`).
- `POST /api/v1/resumes/{id}/analyze` — CSRF required. Re-runs extraction on stored GridFS file (`200`).
- `GET /api/v1/resumes/{id}/analyses` — Lists analysis history (`200`).
- `POST /api/v1/resumes/{id}/confirm` — CSRF required. Saves user-reviewed extraction to `confirmed_snapshot` and `job_seeker_profiles` (`200`).

## ATS & Rewriting (Stage 2 — `job_seeker` only)
- `POST /api/v1/ats/evaluate` — CSRF required. Runs `general` or `job_specific` (pasted JD) weighted evaluation, records `previous_score`/`score_delta` (`201`).
- `GET /api/v1/ats/history` — Lists ATS evaluation history (`200`).
- `GET /api/v1/ats/{id}` — Returns single ATS evaluation (`200`).
- `GET /api/v1/ats/{id}/report` — Downloads `application/pdf` ATS report (`200`).
- `POST /api/v1/ats/{id}/rewrite-suggestions` — CSRF required. Generates non-fabricating bullet/section rewrite suggestions (`200`).
- `POST /api/v1/ats/{id}/apply-rewrites` — CSRF required. Applies user-approved bullet edits (`200`).

## Jobs & Recommendations (Stage 3)
- `GET /api/v1/jobs` — Search & filter active jobs (`q`, `location`, `work_mode`, `industry`, `source`, `sync=1`, `page`, `limit`). Returns `{items, provider_status}` (`200`).
- `GET /api/v1/jobs/recommendations` — `job_seeker` only (`200`). Ranks active jobs using TF-IDF (`40`) + Required Skill Coverage (`40`) + Experience (`10`) + Education (`10`), normalized over applicable weights; accepts optional `resume_id`.
- `GET /api/v1/jobs/{id}` — Returns job details including `is_partial_snippet` and `source_url` (`200`).
- `POST /api/v1/jobs/{id}/save`, `DELETE /api/v1/jobs/{id}/save`, `GET /api/v1/jobs/saved` — `job_seeker` + CSRF (`200`).

## Profiles & RBAC (Stage 1)
- `GET /api/v1/users/me/profile` — `job_seeker` only (`200`).
- `PATCH /api/v1/users/me/profile` — `job_seeker` + CSRF (`200`). Updates `career_stage`, `target_roles`, `other_role`, `location`, `work_modes`, `skills`, `availability_date`, `visibility`, `onboarding_completed`.
- `PATCH /api/v1/users/me/privacy` — `job_seeker` + CSRF (`200`). Toggles `visibility` (defaults to `false`).
- `GET /api/v1/recruiter/company` — `recruiter` only (`200`). Returns company details and `verification_status`.
- `GET /api/v1/recruiter/jobs` — Approved `recruiter` only (`403 RECRUITER_NOT_APPROVED` while `pending`).

## Career Development Intelligence (Stage 4 — `job_seeker` unless noted)
- `GET /api/v1/skills/catalog` — Authenticated (`200`). Returns supported target roles, industries, skills, and assessment-supported skills.
- `POST /api/v1/skills/gaps` — `job_seeker` + CSRF (`201`). Analyzes gaps against `target_role` or `job_id` using confirmed profile/resume skills + assessment evidence.
- `GET /api/v1/skills/gaps/history` — `job_seeker` (`200`). Returns owner-scoped gap reports.
- `GET /api/v1/skills/insights` — Authenticated (`200`). Computes observed skill demand, qualifications, work modes, sample size, and limitations from active `jobs`.
- `POST /api/v1/roadmaps` — `job_seeker` + CSRF (`201`). Upserts a distinct prerequisite-ordered roadmap per `target_role` while preserving completed `learning_progress`.
- `GET /api/v1/roadmaps`, `DELETE /api/v1/roadmaps/{id}` — `job_seeker` (`200`). Returns all saved multi-role roadmaps, `suggested_roles` based on profile/resume, and allows deleting a saved roadmap.
- `GET /api/v1/learning/resources` — `job_seeker` (`200`). Returns 28 HTTP-200-verified resources with `skill`, `language` (`English`, `Hindi`, `Kannada`), `resource_type`, `difficulty`, `access_type` (`free`, `free_audit_paid_cert`, `free_preview`, `paid`), and `recommended=1` filters.
- `POST /api/v1/learning/resources/{id}/report` — `job_seeker` + CSRF (`200`). Flags a broken or outdated resource link for verification.
- `GET /api/v1/learning/progress`, `PATCH /api/v1/learning/progress/{item_key}` — `job_seeker` + CSRF (`200`). Persists explicit user study progress.
- `POST /api/v1/assessments/start` — `job_seeker` + CSRF (`201`). Starts adaptive skill assessment (`medium` start, no answer key leaked); returns `404 ASSESSMENT_UNAVAILABLE` for unsupported skills.
- `POST /api/v1/assessments/{id}/answer` — `job_seeker` + CSRF (`200`). Server-side grading, adapts difficulty, returns feedback & next question or final score.
- `GET /api/v1/assessments/{id}/result`, `GET /api/v1/assessments/history` — `job_seeker` (`200`). Owner-scoped results and skill-level assessment evidence.
- `GET /api/v1/users/me/dashboard` — `job_seeker` (`200`). Returns real aggregated ATS scores/trend, career readiness, top 3 recommended jobs, saved jobs count, active roadmap progress, learning progress, assessments summary, and recent activity.

## Recruiter, Applications, Notifications & Admin (Stage 5)
- `GET/PATCH /api/v1/recruiter/company` — `recruiter` + CSRF (`200`). View/update company details; resets `rejected`/`correction_requested` to `pending` on resubmit.
- `GET /api/v1/recruiter/dashboard` — `recruiter` (`200`). Real active jobs, application pipeline counts, and top consented candidate matches.
- `GET/POST /api/v1/recruiter/jobs`, `PATCH /api/v1/recruiter/jobs/{id}` — Approved `recruiter` + CSRF (`200`/`201`). Create, edit, publish (`active`), or close internal jobs.
- `GET /api/v1/recruiter/jobs/{id}/candidates` — Approved `recruiter` (`200`). Consent-aware (`visibility: true`) candidate ranking (`40/40/10/10`) separating `verified_matched_skills` from `self_reported_matched_skills`.
- `GET /api/v1/recruiter/jobs/{id}/applications` — Approved `recruiter` (`200`). Lists applications for recruiter's own job.
- `POST /api/v1/applications`, `GET /api/v1/applications` — `job_seeker` + CSRF (`201`/`200`). Apply once to active `internal` jobs (`409` duplicate, `400` external redirect).
- `PATCH /api/v1/applications/{id}/status` — Approved `recruiter` + CSRF (`200`). Updates stage (`applied`, `under_review`, `shortlisted`, `interview`, `selected`, `rejected`), appends `status_history`, logs `audit_logs`, and notifies applicant.
- `GET /api/v1/notifications`, `PATCH /api/v1/notifications/{id}/read`, `POST /api/v1/notifications/read-all` — Authenticated (`200`). In-app alerts.
- `GET/PATCH /api/v1/notifications/preferences` — Authenticated (`200` + CSRF on PATCH). Manage `in_app_enabled`, `email_application_updates`, `email_recruiter_updates`, `job_alerts_email`, `job_alert_frequency` (`daily`/`weekly`/`off`), and `min_match_score`.
- `GET /api/v1/notifications/unsubscribe?token=...` — Public 1-click unsubscribe (`302` redirect to `/notifications?unsubscribed=1`).
- `POST /api/v1/notifications/job-alerts/run` — `job_seeker` + CSRF (`200`). Generates personalized job alerts using `rank_jobs_for_candidate` and enqueues deduplicated Brevo email.
- `GET /api/v1/notifications/outbox` — Authenticated (`200`). Lists user's email delivery status (`sent`, `pending`, `skipped_quota`, `failed`).
- `POST /api/v1/notifications/cron/dispatch` — Authenticated via `X-Cron-Secret` (`200`/`401`). Triggered by GitHub Actions daily cron for bounded job alerts and outbox retries.
- `GET /api/v1/admin/overview`, `/admin/recruiters`, `/admin/users`, `/admin/jobs`, `/admin/audit` — `admin` only (`200`).
- `PATCH /api/v1/admin/recruiters/{id}/verification`, `/admin/users/{id}/status`, `/admin/jobs/{id}/moderation` — `admin` + CSRF (`200`).
- `GET/POST /api/v1/admin/catalog/roles`, `POST /api/v1/admin/catalog/questions`, `POST /api/v1/admin/catalog/resources` — `admin` + CSRF (`200`/`201`). Expandable MongoDB catalog management.

## SkillBridge AI Assistant (Stage 6)
- `GET /api/v1/assistant/suggestions` — Authenticated (`200`). Returns role-aware starter questions.
- `GET /api/v1/assistant/conversations`, `POST /api/v1/assistant/conversations` — Authenticated (`200`/`201` + CSRF on POST). Lists or creates owner-scoped AI conversations.
- `GET /api/v1/assistant/conversations/{id}`, `DELETE /api/v1/assistant/conversations/{id}` — Authenticated (`200` + CSRF on DELETE). Reads or deletes a conversation along with all its messages and pending confirmations (owner-scoped).
- `POST /api/v1/assistant/chat` — Authenticated + CSRF (`200`, rate-limited 25/min/user). Runs the hybrid SkillBridge Intelligence Engine (TF-IDF + phrase intent classification, follow-up context resolution, authorized service retrieval, and optional non-PII Gemini hook when configured/approved), returning grounded replies, suggestions, and optional confirmation-gated `action_proposal`.
- `POST /api/v1/assistant/actions/confirm`, `POST /api/v1/assistant/actions/cancel` — Authenticated + CSRF (`200`/`409`/`410`). Atomically claims and reauthorizes expiring one-time confirmation nonces bound to `(owner_id, action_name, args)`, executes allowlisted actions (`save_job`, `unsave_job`, `update_learning_progress`, `update_application_status`, `verify_recruiter`), and logs `audit_logs`.
