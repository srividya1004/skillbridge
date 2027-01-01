# SkillBridge — Testing & Verification Log (Stage 1)

## 1. Backend Unit & API Tests (`pytest`)
- **Command**: `.\.venv\Scripts\python.exe -m pytest backend\tests -v`
- **Environment**: Python `3.14.7`, `pytest 8.3.4`, `mongomock 4.3.0` (test-only fixture; production code has no in-memory DB fallback).
- **Result**: **8 passed, 0 failed** (1.63s).
  - `test_health_live`: `200` liveness envelope verified.
  - `test_health_ready_fails_when_db_unconfigured`: `503 SERVICE_UNAVAILABLE` verified when `MONGODB_URI` is unset.
  - `test_public_admin_registration_rejected`: `403 FORBIDDEN_ROLE` verified when registering `role="admin"`.
  - `test_register_login_csrf_and_logout_flow`: `201` registration, private-default `visibility: false`, `409` duplicate email, `403 CSRF_MISSING` without `X-CSRF-Token`, `200` logout with CSRF, and `401` session revocation verified.
  - `test_generic_login_error_and_nosql_rejection`: `401 INVALID_CREDENTIALS` generic error and `400` NoSQL `$ne` operator rejection verified.
  - `test_pending_recruiter_restricted_from_jobs`: `201` recruiter registration (`pending`), `200 /recruiter/company`, `403 RECRUITER_NOT_APPROVED` on `/recruiter/jobs` verified.
  - `test_unconfigured_oauth_and_email_report_honestly`: `503 INTEGRATION_UNCONFIGURED` verified for unconfigured Google OAuth and Brevo email.
  - `test_seeker_onboarding_and_privacy_isolation`: `job_seeker` profile onboarding update, privacy opt-in toggle, and `403` isolation from `/recruiter/company` verified.

## 2. Frontend Lint & Production Build
- **Command**: `Set-Location frontend; npm run lint; npm run build`
- **Environment**: Node `v24.18.1`, npm `11.16.0`, Vite `6.4.6`.
- **Result**:
  - `npm run lint`: **Passed (0 errors, 2 fast-refresh warnings in `AuthContext.jsx` and `ThemeContext.jsx`)**.
  - `npm run build`: **Passed** (`dist/index.html`, `dist/assets/index-BuZgky6-.css` 41.29 kB, `dist/assets/index-BM-NMkb0.js` 441.34 kB in 29.91s).

## 3. Live MongoDB Atlas & Same-Origin Proxy Verification
- **MongoDB Atlas Connectivity & Indexes**: Verified `check_db_health` (`True connected`) and all 7 Stage 1 collections with unique/TTL/query indexes (`users`, `sessions`, `auth_tokens`, `job_seeker_profiles`, `recruiter_profiles`, `companies`, `audit_logs`).
- **Live End-to-End API Flow via Vite Proxy (`http://localhost:5173/api/v1` → `http://127.0.0.1:5000`)**:
  - `GET /` (`200`), `GET /api/v1/health/live` (`200`), `GET /api/v1/health/ready` (`200 connected`).
  - `POST /api/v1/auth/register` with `role="admin"` → `403 FORBIDDEN_ROLE`.
  - Synthetic `job_seeker` register (`201`, `visibility=False`, `sb_session` + `sb_csrf` cookies), `PATCH /users/me/profile` onboarding with `X-CSRF-Token` (`200`), cross-role `GET /recruiter/company` (`403`), logout without CSRF (`403`), logout with CSRF (`200`), `/auth/me` revoked (`401`), login (`200`).
  - Synthetic `recruiter` register (`201`, `verification_status="pending"`), `GET /recruiter/jobs` (`403 RECRUITER_NOT_APPROVED`).
  - Synthetic test records cleaned up after verification (`0` remaining).

## 4. Independent Playwright Chromium Responsive UI Suite
- **Command**: `Set-Location frontend; node tests/e2e/responsive.mjs`
- **Viewports**: `320px`, `390px`, `457px`, `768px`, `1024px`, `1366px`, `1440px`, `1920px` in both `light` and `dark` themes (`16` combinations).
- **Result**: **16/16 passed, 0 failures**. Verified zero horizontal overflow, visible header logo (`naturalWidth > 0`), all 6 WebP 3D illustrations loaded (`naturalWidth > 0`, lazy-loaded below fold), zero footer logos + copyright present, visible `h1`, mobile hamburger menu at `320px`/`390px`/`457px`, Auth role toggle (`Job Seeker` / `Recruiter`) + disabled unconfigured Google Sign-In button, **zero browser console errors** (fixed unauthenticated `/auth/me` `401` noise in `AuthContext.jsx`), and accessible labels.
- **Visual Screenshots Captured**: `landing_desktop_light_1440.png`, `landing_desktop_dark_1440.png`, `landing_mobile_light_390.png`, `landing_mobile_dark_390.png`.

## 5. Hosted Public Pilot E2E & Responsive Verification (30 Dec 2026)
- **Target URLs**: Frontend `https://skillbridge-kohl-six.vercel.app` → Proxied Backend `https://skillbridge-api-kath.onrender.com`
- **Hosted API, Security & Concurrency Checks**:
  - `GET /api/v1/health/ready` → `200 connected`; `GET /api/v1/auth/providers` → Google OAuth & Brevo honestly reported `configured: false`.
  - `POST /api/v1/auth/register` (`role: "admin"`) → `403 FORBIDDEN_ROLE`.
  - Synthetic `job_seeker`: register (`201`, `visibility: false`), session persistence (`/auth/me` `200`), CSRF enforcement (`403` without `X-CSRF-Token`, `200` with token), onboarding update (`200`), logout CSRF & session revocation (`401` after logout), and re-login (`200`).
  - Synthetic `recruiter`: register (`201`, `verification_status: "pending"`), `/recruiter/company` (`200`), `/recruiter/jobs` gated (`403 RECRUITER_NOT_APPROVED`).
  - Concurrent independent sessions (`ThreadPoolExecutor`, 2 simultaneous `job_seeker` sessions): verified isolated profiles and `403` cross-role denial.
  - Database separation & cleanup: local `.env` set to `skillbridge_dev` (distinct from Render's `skillbridge_pilot`), and all 4 synthetic test accounts cleaned up from `skillbridge_pilot`.
- **Hosted Playwright Chromium Responsive Suite**:
  - **Command**: `E2E_BASE_URL=https://skillbridge-kohl-six.vercel.app node tests/e2e/responsive.mjs`
  - **Result**: **16/16 viewport/theme combinations passed (`0` failures, `0` console errors)** across `320`, `390`, `457`, `768`, `1024`, `1366`, `1440`, `1920px` in `light` and `dark` themes.

## 7. Stage 2 Resume Intelligence & ATS Verification (30 Dec 2026)
- **Pytest (`.\.venv\Scripts\python.exe -m pytest backend\tests -v -s`)**: **17 passed, 0 failed** (`3.21s`).
  - **Skill Extraction Accuracy (5 manually labelled multi-industry synthetic resumes, 28 canonical skills)**: `TP=28, FP=0, FN=0`, **Precision = 1.000, Recall = 1.000, F1 = 1.000** (clean synthetic text; real-world unlisted skills may yield lower recall).
  - **Negation, Ambiguity & Varied Formatting**: Verified negated skills (`"No experience with Docker or Kubernetes; not familiar with Java"`) are excluded, `"Java"` is not falsely matched inside `"JavaScript"`, and `"Professional Experience"`, `"Technical Skills & Tools"`, `"Core Competencies"`, and inline `"Skills: ..."` headers parse cleanly.
  - **Distinct Resume & Cross-Resume Comparability Regression**: Verified weak (`18.08`) vs. strong (`92.22`) vs. fresher-with-projects (`81.56`) vs. keyword-stuffed (`38.39`) vs. digital-marketing (`84.06`) scores, identical repeated evaluations (`delta=0.0`), cross-resume comparability across different `resume_id`s when `mode`/`target_role`/`jd_hash`/`rubric_version` match, and distinct PDF reports per resume.
  - **Multi-Domain JD Verification**: Software & Digital Marketing resumes scored `> 60` on matching JDs and `< 25` on unrelated JDs.
- **Authenticated ATS UI Playwright Suite (`node tests/e2e/ats_authenticated.mjs`)**: **6/6 viewport/theme combinations passed** (`390px`, `768px`, `1440px` in `light` and `dark` themes; zero overflow, zero console errors).
- **Frontend Lint & Build**: `npm run lint` (`0` errors) and `npm run build` (`35.73s`) passed.
- **Hosted Stage 2 Pilot Smoke (`https://skillbridge-kohl-six.vercel.app/api/v1`)**:
  - Verified PDF (`v1.pdf`) & DOCX (`v2.docx`) upload to MongoDB Atlas GridFS (`skillbridge_pilot`), NLP extraction, General ATS without target role (`gen1=79.68`, `gen2=82.81` with cross-resume `comparable: true`), Job-Specific ATS (`67.72`), PDF report download (`3121 bytes`), cross-user `404` isolation, and 2 concurrent user uploads/evaluations.
  - **Measured Hosted Response Times**: `ready=962 ms`, `upload_parse=4923 ms`, `gen_ats=2205 ms`, `job_ats=1928 ms`, `pdf_report=976 ms`.
  - **Cleanup**: `4/4` synthetic test users and all associated GridFS blobs, analyses, and ATS evaluations removed.

## 8. Stage 3 Hybrid Jobs & Recommendation Engine (30 Dec 2026)
- **Pytest (`.\.venv\Scripts\python.exe -m pytest backend\tests -v`)**: **25 passed, 0 failed** (`5.62s`).
  - Verified `JOOBLE_DAILY_LIMIT=100`, midnight UTC reset key, persistent MongoDB `provider_quotas` & `provider_cache` surviving simulated server restart, atomic concurrent quota cap (`ThreadPoolExecutor`), HTML entity decoding (`&nbsp;`, `&amp;`, `&ndash;`), `posted_at: None` vs `updated_at` truthiness, HR skill extraction, ranked ordering, `N/A` vs `unknown` policy, internal-over-external deduplication, unconfigured/timeout/quota-exhausted Jooble fallback, per-user saved-job isolation, strict role/domain synonym matching (excluding unrelated jobs like `"Digital Python Developer"` on `"Digital Marketing"` and boilerplate description matches on `"Human Resources"`), separate `alternatives` with plain-English `mismatch_reasons`, honest empty state, and default Browse All Jobs cross-industry diversity (`round-robin` across genuine cached/internal industries independent of user resume).
- **Frontend Lint & Build**: `npm run lint` (`0` errors, `2` pre-existing context warnings) and `npm run build` (`21.12s`) passed.
- **Authenticated Playwright UI Suites**:
  - `node tests/e2e/ats_authenticated.mjs` (run from `frontend/`): **6/6 viewport/theme combinations passed** (`390px`, `768px`, `1440px` in `light` and `dark`, `0` failures).
  - Job Explorer Playwright E2E (`/seeker/jobs`): verified `SearchableCombobox` reopening when `"Digital Marketing"` is already selected, `"Relevant Alternatives (Close Matches)"` rendering, `0` horizontal overflow across `390px`, `768px`, `1440px` in `light` and `dark` themes, and `0` console/page errors.
- **Live Multi-Industry & Alternative Search E2E (`http://localhost:5173/api/v1`)**:
  - `Digital Marketing | Bengaluru`: `0` exact in Bengaluru -> `10` relevant Digital Marketing alternatives in Mumbai (`['Different location (Mumbai)']`); with `remote + full_time` -> `['Different location (Mumbai)', 'Onsite instead of remote']`.
  - `Python Developer | Bengaluru`: `5` exact matches in Bangalore.
  - `Finance | Mumbai`: `4` exact matches in Mumbai/Thane + `10` Finance alternatives in Bangalore.
  - `Human Resources | Hyderabad`: `0` exact in Hyderabad -> relevant HR alternatives (`Assistant Manager - HR Generalist @ Bangalore`).
  - `Internship + Remote`: `0` exact -> `10` alternatives with `['Onsite instead of remote', 'Full-time instead of internship']`.
  - `Quantum Blockchain Astronaut | Bengaluru`: `0` exact, `0` alternatives (honest empty state).
  - Combined Jooble quota verified at `4/100` (`resets_at_utc: 00:00 UTC`).

- **Hosted Stage 3 Pilot Verification (`https://skillbridge-kohl-six.vercel.app`)**:
  - `GET /api/v1/health/ready` returned `200` (`database: connected`).
  - Unauthenticated `GET /api/v1/jobs/recommendations` returned `401`; CSRF-missing `POST /api/v1/jobs/<id>/save` returned `403`.
  - Default `GET /api/v1/jobs?limit=10` cold-start fetched `19` genuine Jooble India listings across `4` industries (`Software & IT`, `General`, `Human Resources`, `Core Engineering`), `configured: True`, `daily_limit: 100`.
  - Cross-user isolation verified on hosted DB (`User A saved=1`, `User B saved=0`).
  - Hosted Playwright E2E (`/seeker/jobs`) passed `SearchableCombobox` reopening, live search, `6/6` viewport/theme overflow checks (`390px`, `768px`, `1440px` in `light` & `dark`), and `0` console/page errors.
  - All `5` synthetic hosted test users (`2` API + `3` Playwright) cleaned up from `skillbridge_pilot`.

- **Known Limitations (Stage 3)**:
  - External Jooble India listings often omit `work_mode`, `job_type`, and original `posted_at` (providing `updated_at` and partial snippets); SkillBridge reports `"Not specified"` / `"Updated"` honestly rather than inferring `"onsite"` or fabricating posting dates.
  - `ROLE_SYNONYMS` covers major domains (`digital marketing`, `human resources`, `software engineer`, `python developer`, `finance`); niche or multi-word custom queries fall back to all-token matching.
  - Combined local + pilot environments share the `100/day` Jooble free-tier API quota.

## 9. Stage 4 Career Development Intelligence (30 Dec 2026, Local)
- **Pytest (`.\.venv\Scripts\python.exe -m pytest backend\tests -v`)**: **36 passed, 0 failed** (`19.56s`), including 11 Stage 4 tests in `backend/tests/test_stage4_career_dev.py`:
  - **Database-Driven Scalability**: Verified inserting a brand-new skill (`Docker Compose`) into `db.questions` and a new role (`Cloud DevOps Specialist`) into `db.role_requirements` immediately works in `/skills/catalog`, `/assessments/start`, and `/skills/gaps` without code changes.
  - **Java & Multi-Industry Coverage**: Expanded MongoDB-backed question bank to **126 validated questions across 7 skills** (18 each for `Python`, `Java`, `SQL`, `JavaScript`, `Digital Marketing`, `Financial Modeling`, `Talent Acquisition`) and **34 HTTP-200-verified Learning Hub resources** (`2026-12-30`) across English, Hindi, and Kannada.
  - **Seeker Dashboard Synchronization & Isolation**: Verified `GET /api/v1/users/me/dashboard` reflects real gaps, roadmaps, ATS scores, recommendations, and assessments with full cross-user isolation.
  - Multi-industry skill gaps without a resume, partial external job snippet limitation (`readiness_score: None`), multi-role Skill Tree Roadmaps, consecutive assessment unseen-question prioritization (`revision_mode`), and Learning Hub filters/link reporting.
- **Frontend Lint & Production Build**: `npm run lint` (`0` errors, `2` pre-existing context warnings) and `npm run build` (`25.94s`) passed.
- **Stage 4 + Dashboard Authenticated Playwright Suite (Local & Hosted)**: Verified `/seeker/onboarding` (actual resume status, no outdated Coming Soon), `/seeker` Dashboard, `/seeker/gaps`, `/seeker/roadmap`, `/seeker/learning`, `/seeker/assessments` (7 DB-backed skills in dropdown), and `/seeker/insights` across `390px`, `768px`, and `1440px` in `light` and `dark` themes (`0` horizontal overflow, `0` console/page errors).
- **Hosted Stage 4 Pilot Verification (`https://skillbridge-kohl-six.vercel.app`, commit `8693285`)**:
  - `GET /api/v1/health/ready`: `200` (`database: connected`).
  - MongoDB `skillbridge_pilot` catalog initialized (`7` assessment skills including `Java`, `9` career roles including `Java Backend Developer`, `34` verified Learning Hub resources).
  - Multi-role roadmaps (`Java Backend Developer`, `Digital Marketing Specialist`), Java 10-question assessment start, unsupported skill `404` + `suggested_resources`, Insights (`sample_size: 39`), and cross-user isolation (`404` on User A's assessment, empty User B dashboard) all passed.
  - All `3` synthetic hosted test users (`2` API + `1` Playwright) cleaned up from `skillbridge_pilot`.

## 10. Stage 5 Recruiter, Admin & Application Management (30 Dec 2026, Local & Hosted)
- **Pytest (`.\.venv\Scripts\python.exe -m pytest backend\tests -v`)**: **39 passed, 0 failed** (`16.92s` after Admin analytics `?days=` aggregation update), including 3 Stage 5 tests in `backend/tests/test_stage5_recruiter_admin_apps.py`:
  - Recruiter pending block (`403`), admin correction request -> recruiter resubmit -> admin approval -> internal job publishing & immediate Job Explorer visibility.
  - Consent-aware candidate discovery (`visibility: true` only; private seekers excluded), `40/40/10/10` candidate ranking, duplicate application prevention (`409`), external job apply rejection (`400`), cross-recruiter `404` isolation, and interview status notifications.
  - Admin catalog additions (`/admin/catalog/roles`, `/admin/catalog/questions`) immediately reflected in Stage 4 catalog, user suspension, audit logs, and `GET /api/v1/admin/overview?days=7|30|90|all` analytics (`registration_trend`, `users_by_role`, `recruiters_by_status`, `applications_by_status`, `jobs_by_industry`).
- **Frontend Lint & Production Build**: `npm run lint` (`0` errors, `2` pre-existing context warnings) and `npm run build` (`43.38s`) passed.
- **Local Stage 5 3-Role Authenticated Playwright & RBAC Suites**: Verified Recruiter pending -> Admin approval -> Admin graphical analytics (`User Registration Trend`, `User Role Distribution`, `Analytics date range` filter) -> Recruiter job posting & Talent Discovery -> Seeker Applications & Notifications, plus 3-role login redirects (`/seeker`, `/recruiter`, `/admin`), cross-role `403` isolation, and logout revocation across `390px`, `768px`, and `1440px` in `light` and `dark` themes (`0` errors). Cleaned up `6` synthetic test users (`3` E2E + `3` RBAC).
- **Local Admin Provisioning & DB Separation**: `python -m app.utils.bootstrap_admin` verified `1` admin (`admin@skillbridge.local`) in `skillbridge_dev` and `0` admins in `skillbridge_pilot`.
- **Hosted Stage 5 Pilot Verification (`https://skillbridge-kohl-six.vercel.app`, commit `ad0f2fe`)**:
  - `GET /api/v1/health/ready`: `200` (`database: connected`, `status: ready`).
  - Seeker register (`201`), `/api/v1/applications` (`200`), `/api/v1/notifications` (`200`), and `403` cross-role denial on `/api/v1/recruiter/company` and `/api/v1/admin/overview`.
  - Recruiter register (`201`), `/api/v1/recruiter/company` (`200`), pending recruiter `POST /api/v1/recruiter/jobs` (`403`), and `403` on `/api/v1/admin/overview`.
  - Hosted Playwright authenticated & responsive checks (`/seeker`, `/applications`, `/notifications`, `/jobs` across `390px`, `768px`, `1440px` in `light` and `dark` themes): `0` horizontal overflow, `0` console/page errors.
  - Cleaned up `2` synthetic hosted test users from `skillbridge_pilot`.
- **Known Limitations & Stage 7 Pending Items**:
  - Email notifications (Brevo), Google OAuth, Forgot Password, separate production DB credentials, one-time production admin provisioning in `skillbridge_pilot`, combined Jooble quota verification, cross-module catalog integration, and final security/load testing remain tracked for Stage 7 before real users.

## 11. Stage 6 SkillBridge AI Assistant (30 Dec 2026, Local)
- **Pytest (`.\.venv\Scripts\python.exe -m pytest backend\tests -v`)**: **43 passed, 0 failed** (`21.62s`), including 4 Stage 6 suites in `backend/tests/test_stage6_assistant.py`:
  - **ATS Data Synchronization**: Verified `ats.py` (`total_score`), `GET /api/v1/users/me/dashboard` (`latest_ats.score == 76.4`, comparable `ats_trend`), and SIE (`76.4/100` for `Resume_v2.pdf`) stay synchronized—fixing the `overall_score` vs `total_score` schema mismatch that caused `null%` / `None/100`.
  - **Gemini 3.5 Flash-Lite Hybrid Routing, Multi-Intent & Privacy**: Verified `"What jobs are matching my skills?"` returns `get_job_recommendations` (not profile status), multi-request queries (`ATS score` + `jobs matching my skills`) execute multiple tools in one turn, `sanitize_non_pii_prompt` redacts emails/phones/IDs, `gemini:gemini-3.5-flash-lite` routing increments `db.provider_quotas`, and daily quota exhaustion / provider errors fall back cleanly to `local_sie`.
  - Job Seeker natural follow-up context (`"why?"` -> ATS breakdown), page-aware guidance (`current_page`), unfamiliar question handling (`unsupported_or_ambiguous` without repeating greeting), follow-up `save_job` confirmation, cross-user `404` isolation, `409` replay rejection, and cascade deletion of `ai_messages`.
  - Recruiter pending-approval gating on candidate discovery, honest fallback, and Admin pending-recruiter queue -> `verify_recruiter` confirmation -> approval + audit log.
- **Frontend Lint & Production Build**: `npm run lint` (`0` errors, `2` pre-existing context warnings) and `npm run build` (`17.25s`) passed.
- **Stage 6 3-Role Authenticated Playwright Suite**: Verified Dashboard `78.5%` sync, Floating AI Companion (`78.5/100`) on `/seeker`, dedicated `/seeker/assistant` (ATS follow-up `"why?"`, unfamiliar question, `"Top Matching Jobs for Your Profile"`, `Confirm` action, `Replay` TTS & voice controls/fallback, conversation delete), `/recruiter/assistant`, `/admin/assistant`, favicon fix (`0` 404/console errors), and `390px`/`768px`/`1440px` responsiveness in `light` & `dark` themes. Cleaned up `2` synthetic test users.
- **Hosted Stage 6 Pilot Verification (`https://skillbridge-kohl-six.vercel.app`, commit `8688d6c`)**:
  - `GET /api/v1/health/ready`: `200 connected`.
  - Seeker `"What jobs are matching my skills?"` -> `get_job_recommendations` (`provider_mode: local_sie` on Render because `GEMINI_API_KEY` is not yet configured in Render env vars), `"Save this job"` -> `actions/confirm` (`200`) + replay (`409`).
  - Cross-user conversation read/delete isolation (`404`) and Recruiter assistant (`200`).
  - Hosted Playwright UI checks (Floating + Dedicated `/seeker/assistant`, `Replay` TTS & voice controls/fallback, `390px`/`768px`/`1440px` in `light` & `dark` themes): `0` horizontal overflow, `0` console/page errors (including favicon).
  - Cleaned up `3` synthetic hosted test users from `skillbridge_pilot`.
- **Model Evaluation & Known Limitations**:
  - Hybrid SIE uses `gemini-3.5-flash-lite` (Free Tier, 12 RPM / 250 RPD project-wide cap, 6s timeout, zero PII transmitted) for semantic tool planning & general career guidance, with deterministic `local_sie` fallback. Free-tier prompts/outputs may be used by Google to improve products, so private resumes, emails, phone numbers, and DB records are never sent externally.
  - Browser voice (`SpeechRecognition` / `speechSynthesis`) releases `getUserMedia` tracks before `SpeechRecognition.start()` to prevent Windows WASAPI mic contention, persists `sb_voice_enabled` and `sb_mic_device_id` in `localStorage`, and uses `Stop`/`Mute`/`Replay`/`Retry` controls. Headless Chromium verifies UI controls and fallback; live physical mic/speaker capture should be confirmed in Chrome/Edge on localhost/HTTPS.

## 12. Stage 7 Phase A: Google OAuth, Brevo Email & Password Recovery (30 Dec 2026, Local)
- **Pytest (`.\.venv\Scripts\python.exe -m pytest backend\tests -v`)**: **45 passed, 0 failed** (`29.81s`), including 2 Stage 7 Phase A suites in `backend/tests/test_stage7a_oauth_brevo_reset.py`:
  - Google OAuth OIDC (`google/start`, `google/callback`) with **RS256 JWKS signature verification** (`cryptography`), PKCE `S256`, single-use `oauth_states`, `admin` role blocking (`403`), rejecting automatic email-only linking onto existing password accounts, private-by-default `job_seeker` creation, and state replay rejection.
  - Brevo HTTP API v3 (`POST /v3/smtp/email`) branded HTML templates, atomic daily quota cap (`280/day` under Brevo's `300/day` free limit), anti-enumeration `forgot-password` (`200` generic), single-use expiring `reset-password` token, session revocation (`401` on `/auth/me`), and token replay rejection (`400`).
- **Live Local `.env` Verification (`http://localhost:5173`)**:
  - `GET /api/v1/auth/providers`: `google_oauth.configured=True`, `email_brevo.configured=True`.
  - `GET /api/v1/auth/google/start`: `403` for `role=admin`; valid Google OIDC URL with `S256` PKCE for `job_seeker`.
  - Live Brevo `POST /v3/smtp/email` (`201 Created`, `messageId` returned) using the verified SkillBridge sender (note: scoped transactional key returns `403` on `/v3/account` & `/v3/senders` as expected).
  - End-to-end password recovery: `forgot-password` (`200`), expired token (`400`), valid token reset (`200`), token reuse (`400`), session revocation (`401`), old password rejected (`401`), new password login (`200`), and synthetic user cleanup.
- **Frontend Lint, Build & Playwright (`stage7a_ui.mjs`)**: `npm run lint` (`0` errors), `npm run build` (`39.81s`), and Playwright verified `Continue with Google` enabled, `Forgot password?` link, `/forgot-password`, and `/reset-password` across `390px`/`768px`/`1440px` in `light` & `dark` themes (`0` errors).
- **Hosted Stage 7 Phase A Pilot Verification (`https://skillbridge-kohl-six.vercel.app`, commit `7cf5876`)**:
  - `GET /api/v1/health/ready`: `200 connected`.
  - `GET /api/v1/auth/providers`: `google_oauth.configured=True`, `email_brevo.configured=True`.
  - `GET /api/v1/auth/google/start`: `403` for `role=admin`; valid OIDC URL with `https://skillbridge-kohl-six.vercel.app` `redirect_uri` and `S256` PKCE for `job_seeker` (end-to-end live Google browser consent on production remains for manual check).
  - Hosted `forgot-password` (`200`), `reset-password` (`200`), replay (`400`), session revocation (`401`), and new password login (`200`) passed; `1` synthetic hosted user cleaned up.
  - Hosted Playwright UI (`hosted_stage7a_ui.mjs`): `Continue with Google` enabled, `/forgot-password`, `/reset-password` across `390px`/`768px`/`1440px` in `light` & `dark` themes passed (`0` errors).

## 13. Stage 7 Phase B: Personalized Job Alerts, Email Outbox & Preferences (30 Dec 2026, Local)
- **Pytest (`.\.venv\Scripts\python.exe -m pytest backend\tests -v`)**: **47 passed, 0 failed** (`28.33s`), including 2 Stage 7 Phase B suites in `backend/tests/test_stage7b_notifications_alerts.py`:
  - Personalized job alerts (`rank_jobs_for_candidate`) with genuine `/seeker/jobs` links, same-day duplicate prevention (`email_outbox` unique `dedupe_key`), 1-click unsubscribe (`unsubscribe?token=...`), `X-Cron-Secret` protection (`401`/`200`), and Brevo quota priority reservation (`BREVO_RESERVED_AUTH_QUOTA` keeping essential auth/password-reset emails working even when alert quota is exhausted).
  - **Transient Brevo `502` retry backoff (`attempts` increment, `next_retry_at`, `last_error: BREVO_HTTP_502`).**
- **Hosted Stage 7 Phase B Pilot Verification (`https://skillbridge-kohl-six.vercel.app`, commit `1a2837d`)**:
  - `GET /api/v1/health/ready`: `200 connected` (Brevo + Google OAuth configured).
  - `POST /api/v1/notifications/cron/dispatch` without/with invalid `X-Cron-Secret`: `401 Unauthorized` (protects cron endpoint).
  - Notification preferences (`GET`/`PATCH /api/v1/notifications/preferences`) persisted in `skillbridge_pilot` MongoDB.
  - Disabled `job_alerts_email` prevented email dispatch (`email_outbox` recorded `status: "unsubscribed"`, `last_error: "disabled_by_user_preference"`, `attempts: 0`, `sent_at: null`).
  - Duplicate prevention verified (`outbox` count stayed `1` across repeated `POST /api/v1/notifications/job-alerts/run` calls).
  - `GET /api/v1/notifications/unsubscribe?token=invalid-token-xyz`: `302` redirect with `unsubscribed=0`.
  - Role isolation: Recruiter `POST /api/v1/notifications/job-alerts/run` -> `403`, Seeker `GET /api/v1/admin/overview` -> `403`.
  - Hosted Playwright UI (`/notifications`): `390px`, `768px`, `1440px` across `light` & `dark` themes -> `0` horizontal overflow, `0` console/page errors.
  - Cleaned up all synthetic hosted test records (`3` synthetic users) from `skillbridge_pilot`.
  - Note: GitHub CLI (`gh`) is not installed locally, so `workflow_dispatch` on `.github/workflows/job-alerts-cron.yml` (`30 3 * * *` UTC) can be triggered from the GitHub Actions tab for a live cron dispatch check without emailing real users. Provider acceptance (`201 Created` from Brevo API) is distinct from confirmed human inbox delivery.

## 14. Stage 7 Phase C: Security, Scalability, AI & Application-Wide Audit (30 Dec 2026, Local + Hosted)
- **Pytest (`.\.venv\Scripts\python.exe -m pytest backend\tests -v`)**: **51 passed, 0 failed** (`26.06s`), including [test_stage7c_security_reliability.py](backend/tests/test_stage7c_security_reliability.py):
  - Security headers (`Permissions-Policy`, `Cache-Control: no-store` on `/api/v1/auth*` & `/api/v1/resumes*`, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) and `RedactingFilter` log sanitization.
  - `POST /api/v1/notifications/cron/dispatch` with `dry_run: true` (matches fresh jobs without DB writes or Brevo sends), valid 1-click `unsubscribe` cancelling queued `email_outbox` rows, and 30-day external job freshness filtering.
  - `bootstrap_admin.main()` → duplicate-safe re-run → `POST /api/v1/auth/login` → `GET /api/v1/admin/overview` → `403` cross-role isolation.
  - Gemini free-tier privacy & eligibility fail-closed gates (`eligibility_unverified_fallback` when 18+/region is unknown, `region_restricted_fallback` on EEA/UK/CH, `pii_fail_closed` on emails/Aadhaar/confidential markers, zero external HTTP calls).
- **Learning Resource Link Verification (`verify_learning_links.py`, 34 active resources)**: `33/34` returned HTTP `200`/`3xx` with matching documentation/course titles; `1/34` (`res-finmod-cfi`, `https://corporatefinanceinstitute.com/resources/financial-modeling/`) returned HTTP `403` (automated bot protection).
- **Manual Milestones Recorded (30 Dec 2026)**: Production admin login (`skillbridge_pilot`), Google OAuth public publishing, and Google Search Console ownership verification (`5b0a398`) completed manually; Google OAuth branding approval remains pending.
- **Hosted Stage 7 Phase C Deployment Verification (`https://skillbridge-kohl-six.vercel.app`, commit `8dc95f8`)**:
  - `GET /api/v1/health/ready`: `200 connected`.
  - Google Search Console meta tag (`VdU9mQ1fQZ4oMZpblguoZMv4VYQz6Ja4N2J5cCno9M4`) preserved on `/`.
  - `/privacy` and `/terms` (`200`, `0` overflow, `0` console/page errors) accurately reflect `local_sie` mode and temporary external Gemini disablement.
  - Auth, public `admin` block (`403`), cross-role isolation (`403`), AI Assistant (`provider_mode: "local_sie"` with zero outbound Gemini calls), notification preferences/outbox (`200`), and cron secret protection (`401`) passed; `2` synthetic users cleaned up from `skillbridge_pilot`.

## 15. Stage 7 Phase D: Final Release Preparation & Verification (31 Dec 2026)
- **Complete 3-Role End-to-End Functional + Bounded Concurrency (`stage7d_e2e_and_perf.py`)**:
  - Admin login, `/admin/overview`, and recruiter approval (`PATCH /api/v1/admin/recruiters/<id>/verification`) passed.
  - Approved recruiter job creation (`POST /api/v1/recruiter/jobs`), seeker `.docx` upload/analyze/confirm, General ATS, Skill Gaps, Roadmap, Learning Hub, Adaptive Assessment, opt-in candidate discovery, internal application (`POST /api/v1/applications`), shortlisting, and in-app notification passed.
  - AI Assistant multi-intent query + confirmation-gated save-job action (`provider_mode: "local_sie"`) passed.
  - Bounded 3-role concurrency (`6` parallel requests across Seeker, Recruiter, Admin): completed in `1.39s`, `p50=820ms`, `max=1381ms`, `0` errors; Flask RSS memory `222.1 MB` (within Render Free `512 MB` limit). **Scope note**: this is a bounded local concurrency smoke test, not proof of unlimited multi-user capacity; production throughput is constrained by Render Free (`512 MB` RAM, 1 Gunicorn worker / 4 threads, 15-min idle sleep) and Atlas M0 (`512 MB`). Cleaned up `3` synthetic users.
- **Final Responsive UI Audit (`stage7d_ui_audit.mjs` + `stage7d_admin_ui_audit.mjs`)**: **`224/224` checks** across **`16` pages** (`11` public/Seeker/Recruiter pages = `154` checks + `5` Admin Console pages `/admin`, `/admin/recruiters`, `/admin/users`, `/admin/taxonomy`, `/admin/assistant` = `70` checks) at `320px`, `390px`, `768px`, `1024px`, `1366px`, `1440px`, and `1920px` in `light` & `dark` themes passed with `0` overflow and `0` console/page errors.
- **Production Readiness & Pending Items**:
  - Hosted GitHub Actions manual dispatch (`dry_run: true` supported) returned `users_checked=0, total_matched=0, sent=0, failed=0, retried=0, skipped_quota=0` without emailing real users.
  - Controlled Brevo transactional email delivery verified (`201 Created` via `/v3/smtp/email` using an authorized test account; provider acceptance is distinct from confirmed human inbox placement).
  - Manually accessible `res-finmod-cfi` verified as `access_type: "free_preview"` (`paid_note`: free articles/templates; full FMVA program is paid; automated HTTP `GET` returns `403` bot-protection).
  - External Gemini remains disabled by default (`GEMINI_EXTERNAL_ENABLED=false`, `local_sie` active); Speech-to-Text and Text-to-Speech passed manual production verification in Chrome on HTTPS; Google OAuth branding approval remains the only pending manual item.

## 16. Performance Optimization & Job Alert Consistency (1 Jan 2027, Commit `65e6eda`)
- **Backend Regression (`pytest`)**: **`52 passed, 0 failed`** (`108.94s`), including `test_job_alerts_external_updated_at_expiry_missing_and_dedupe` (verifying external `posted_at: None` + recent `updated_at`, stale `>30d`, expired `expires_at <= now`, missing timestamps, `dry_run=True` with 0 DB writes/emails, and same-day deduplication).
- **Frontend Lint & Build**: `npm run lint` (`0` errors, `2` pre-existing context warnings) and `npm run build` (`1m 1s`) passed; added `3.5s` backend-wakeup feedback in `AuthContext.jsx`, `App.jsx`, `AuthPage.jsx`, and `RoleDashboards.jsx`, and removed duplicate `/users/me/profile` mount fetch from `SeekerDashboard`.
- **Startup & Lazy NLP/ML Measurements (`measure_nlp_perf.py`)**:
  - Local `import app`: **`47,202 ms` → `1,206 ms`** (`97.4%` faster); Flask boot RSS: **`212.4–222.1 MB` → `53.1 MB`** (`rss_before_nlp: 63.8 MB` → `rss_after_nlp: 114.6 MB` on first NLP use, `first_use_nlp: 11,621 ms`, `warm_nlp: 0 ms`; thread-safe `_MATCHER_LOCK` & `_INDEX_LOCK` + `SCHEMA_VERSION` guard).
- **Hosted Production Verification (`https://skillbridge-kohl-six.vercel.app`, Commit `65e6eda`, GitHub CI `success`)**:
  - `/health/ready`: first hit **`3,591 ms`**, warm **`1,010 ms`**.
  - Warm Login (`/auth/login`): **`2,143 ms`**; Warm `/auth/me`: **`1,031 ms`**; First-use ML `/users/me/dashboard` (lazy-loading `scikit-learn`): **`13,918 ms`**.
  - Job Explorer vs. Job Alerts Consistency: `Job Explorer recommendations=30`, `Dashboard top_jobs=3` (top Jooble match `score=52.29`, `posted_at=None`, `updated_at=2026-12-25T18:09:02.293000`), Alert Run #1 (`email disabled`): `matched=5`, `reason=matched`, `outbox=['unsubscribed']`, Alert Run #2 (same day): `matched=5`, `deduplicated=True`, `reason=already_notified_today`.
  - Google Search Console meta tag preserved on `/`.

## 17. Personalized Job Alert Email Links & Deep-Linking (1 Jan 2027, Commit `aba31ba`)
- **Backend Regression (`pytest`)**: **`54 passed, 0 failed`** (`48.27s`), including `test_job_alert_email_links_external_internal_and_missing_html` (validating `https://` external `source_url`/`apply_url`, internal `/seeker/jobs?job_id=<id>` deep links with `Apply Now`/`View & Apply Now` buttons, honest handling of missing/invalid `http://` links, HTML XSS escaping, and unsubscribe links) and `test_google_oauth_next_path_validation` (rejecting cross-origin, protocol-relative, backslash, `/auth`, and cross-role redirects).
- **Frontend Lint, Build & Hosted Deep-Link Playwright (`test_deeplink_auth_ui.mjs` on `https://skillbridge-kohl-six.vercel.app`)**: `npm run lint` (`0` errors) and `npm run build` (`27.52s`) passed; Playwright verified unauthenticated deep-link `next` preservation, rejection of `https://evil.com` redirect on login, valid internal job deep-link return after login, authenticated deep-link navigation, and cross-role isolation (`5/5` checks passed); `GET /api/v1/auth/google/start?...&next=...` returned `200` with `auth_url`; GitHub Actions `SkillBridge CI` on `aba31ba` passed (`completed`, `success`).
- **Google OAuth Branding Appeal (1 Jan 2027)**: Branding appeal submitted on **1 January 2027** and currently **under review**.
- **Synthetic Pilot Cleanup Status (Completed 1 Jan 2027)**: After Atlas IP allowlisting, read-only inspection identified and removed `hosted_perf_9c85366a@example.com`, `deeplink_s_6be8b8ca@example.com`, and `deeplink_r_6be8b8ca@example.com` (`10 -> 7`), and a follow-up read-only audit identified and removed the remaining `4` confirmed synthetic accounts (`stage7b_ui_e5732aa1@example.com`, `stage7b_ui_62d946fd@example.com`, `perf_base_23a993fd@example.com`, `perf_base_2d03481a@example.com`) with their associated `3` sessions, `4` seeker profiles, and `2` notification preferences (`7 -> 3` genuine users remaining: `4mh23cb041@gmail.com`, `gmsrividya102004@gmail.com`, `adminskillbridge01@gmail.com`, with `0` synthetic accounts remaining and all genuine resumes, ATS evaluations, assessments, AI conversations, and notifications intact).
- **Controlled Job Alert Email & Final Production Smoke (1 Jan 2027)**: Controlled Brevo email sent exclusively to authorized admin address (`accepted=True`, `5` genuine Jooble matches with job-specific `https://in.jooble.org/desc/...` `Apply Now` links); manual inbox receipt and job-specific `Apply Now` link navigation verified on **1 January 2027**. Final smoke checks passed (`/api/v1/health/ready` `200`, `/` meta tag, `/privacy` `200`, `/terms` `200`, `/api/v1/jobs` `200`, public admin register `403`, unauthenticated cron `401`). Scheduled eligible-user email delivery (`03:30 UTC` cron) remains awaiting confirmation on its next automated run.
- **Bounded Local Concurrency & Memory (`stage7c_perf_concurrency.py`)**:
  - `6` concurrent multi-role sessions (`job_seeker` + `recruiter`) against local Flask (`127.0.0.1:5000`) + Atlas `skillbridge_dev`: completed in `1.41s`, `p50=1069ms`, `max=1397ms`, `0` failures, `dry_run` cron dispatch `200`, Flask RSS memory `42.8 MB` (within Render Free `512 MB` limit).
- **Database Catalog & Link Audit (`skillbridge_dev`)**: `7` reviewed multi-industry assessment skills (`digital marketing`, `financial modeling`, `java`, `javascript`, `python`, `sql`, `talent acquisition`) and `34` active learning resources with `0` non-HTTPS URLs.
- **Frontend Lint, Build & Local Multi-Role Playwright (`stage7c_local_ui.mjs`)**: `npm run lint` (`0` errors), `npm run build` (`21.08s`), and `30/30` responsive/theme checks (`390px`, `768px`, `1440px` × `light`/`dark`) across Landing `/`, Seeker (`/seeker`, `/seeker/assistant`, `/notifications`), and Recruiter (`/recruiter`) passed with `0` overflow and `0` console/page errors; Landing AI Assistant badge updated from `"Coming soon"` to `"Available now"`.
- **UI Refinements Deployed (`cf6e171`)**: Official multicolored Google `G` logo + centered `OR` divider on `AuthPage.jsx`, and WCAG AA `.sb-alert-*` / `StatusBadge` contrast across Job Seeker, Recruiter, and Admin pages.
- **Known Limitations (Stage 4)**:
  - Adaptive question bank currently covers 6 core multi-industry skills (`Python`, `SQL`, `JavaScript`, `Digital Marketing`, `Financial Modeling`, `Talent Acquisition`); unsupported skills are reported honestly rather than returning unvalidated questions.
  - Company & Industry Insights reflect only active listings stored in SkillBridge and warn when sample sizes are small.

## 6. Mandatory Pending Items Before Real Users
- Google OAuth live configuration & smoke test (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`).
- Brevo transactional email live configuration & smoke test (`BREVO_API_KEY`, `BREVO_SENDER_EMAIL`).
- Separate least-privilege MongoDB Atlas credentials for pilot (`skillbridge_pilot`) vs. local dev (`skillbridge_dev`).
