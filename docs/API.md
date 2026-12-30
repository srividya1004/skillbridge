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
- `GET /api/v1/auth/google/start`, `GET /api/v1/auth/google/callback` — Returns `503 INTEGRATION_UNCONFIGURED` until Google OAuth env vars are set.
- `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/verify` — Returns `503 INTEGRATION_UNCONFIGURED` until Brevo env vars are set.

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
