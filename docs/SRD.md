# SkillBridge — Software Requirements and System Design (SRD/SRS)
Version 1.0 planning baseline | 29 Dec 2026 | Deadline 5 Jan 2027 | INR 0
Companion to SkillBridge_PRD.md. Confirmed product requirements are authoritative; proposed technical parameters below are starting configurations to validate, not permission to change features.

## 1. System architecture
Modular monolith: React + JavaScript (Vite, Tailwind CSS, Lucide, Motion; React DayPicker subject to compatibility), Flask Python application factory + blueprints, MongoDB Atlas via PyMongo, spaCy/PhraseMatcher and Scikit-learn. pdfplumber and python-docx; NumPy/Pandas only if needed; lightweight PDF generator such as ReportLab. Git/GitHub, Antigravity, Pytest, Playwright, Locust. No TypeScript, PostgreSQL, FastAPI, expensive training or microservices. Frontend static deployment (Vercel Hobby proposed), HTTPS routes to Flask/Gunicorn (Render free proposed), MongoDB external persistent store. Keep a provider abstraction for jobs, LLM and email. Prefer same-origin /api forwarding where supported; otherwise explicit CORS origins, secure cookie flow and browser integration tests. Never expose credentials in Vite variables. Production setup from Day 1; use separate test namespace/fixtures, not live user records.

## 2. Repository and boundaries
skillbridge/
- frontend/src/{components,layouts,pages,features,services,context,styles,hooks,utils}; JavaScript only. Central CSS tokens; reusable shell, Button, Card, Modal, FormField, DatePicker, Status, EmptyState, Skeleton, ErrorBoundary, theme/navigation, shared assistant component.
- backend/app/{api,models,services,intelligence,security,tasks,utils}; config, app factory, wsgi entry, test data fixtures (explicitly test-only); backend/tests; requirements.txt.
- docs/{PRD.md,SRD.md,API.md,DATABASE.md,PROGRESS.md,TESTING.md,DEPLOYMENT.md}; README, .gitignore, .env.example (placeholders), lockfile, CI and render config. No real secrets or resumes in Git. Each module extends existing contracts and tests.

## 3. Data model
Use ObjectId references, UTC timestamps (display IST/local as appropriate), explicit schema validation, unique indexes, pagination and ownership-scoped queries. Record schema/scoring version. No arbitrary client-provided user ID/role.
| Collection | Essential fields / relationships / indexes |
|---|---|
| users | unique normalized email; password_hash nullable for Google-only; role, status, email_verified, google_sub unique sparse, created/updated |
| sessions, auth_tokens | user_id, token_hash, expiry TTL, purpose/revoked; single-use recovery/verification |
| job_seeker_profiles | unique user_id, career_stage, location, goals/Other, preferences, confirmed skills/education/experience/projects/certifications, visibility false default, source resume/version |
| recruiter_profiles | unique user_id, company_id, verification status, approved_at, reviewer, correction reason |
| companies | name, industry_id, official website, verified status |
| resumes | owner_id, file_id/GridFS reference, SHA256, MIME, size, original name, version, timestamps, parse status; active resume reference stored atomically on profile to avoid two active |
| resume_analyses | owner_id, resume_id, extraction version, structured draft, confirmed snapshot, warnings, timestamp; indexed owner/resume |
| ats_evaluations | owner/resume/version, target job/JD snapshot hash, rubric version, breakdown, evidence, suggestions, timestamp |
| industries, skills | stable unique slug, label, category, aliases, industry refs, prerequisites, active status; avoid ambiguous aliases by context |
| jobs | source, external_id, source URL, company_id/name, title, description, normalized required/preferred skill IDs, education/experience, location/work mode/type, dates/status, recruiter owner_id for internal; unique compound source/external_id; query indexes |
| saved_jobs | unique user_id/job_id |
| applications | unique applicant_id/job_id; recruiter ownership through job, consent to share selected application snapshot, status, history, submitted_at |
| skill_gap_reports | owner_id, role/job reference, profile snapshot/version, matching/missing/unknown skills, generated_at |
| role_requirements | industry/role, job-related skill requirements, prerequisites and source provenance |
| learning_resources | skill IDs, provider, title, URL, price/free certificate metadata, checked_at, active status |
| roadmaps | owner_id, target role, ordered milestone/prerequisite references, source gap, version |
| learning_progress | unique owner_id/resource or milestone ID, status, self-report/assessment evidence, updated_at |
| questions | skill_id, difficulty, question, options, correct answer (server only), explanation, reviewed/active |
| assessment_attempts | owner_id, skill_id, question IDs, responses, difficulty trajectory, score/version, completion |
| conversations, messages | owner_id/role, conversation_id, content, timestamps; ownership indexes; delete history and related messages |
| assistant_actions | owner_id/role, allowlisted type, validated args, confirmation token hash, expiry/status, idempotency key |
| notifications | recipient_id, event type, read_at, dedupe key, delivery status, retry timestamp |
| audit_logs | actor_id, role, operation, target_id, timestamp, outcome, redacted details; no raw tokens/resumes |
| background_tasks | task type, owner, payload references (not raw private text), state, lease expiry, attempts, idempotency key, error code, timestamps; indexes state/next_run |
Storage: limit uploaded resumes initially to 2 MB each and 3 versions per user as provisional configurable pilot limits (multiple resumes preserved; confirm UX before release). GridFS in Atlas if account capacity permits; track total storage and refuse oversized/capacity-exhausted requests without data loss. No relying on ephemeral hosting disk. Use temporary files only during parsing and delete. Delete/export user data using ownership checks and documented retention rules. Private resume access except explicit user-authorized application sharing; recruiter discovery uses only opted-in allowed profile fields, not raw resumes.

## 4. API contracts
Base /api/v1. JSON unless file/form/download; common success {data,meta}, error {error:{code,message,request_id,details}}. 400 invalid, 401 unauthenticated, 403 unauthorized, 404 absent/non-owned, 409 conflict, 413 size, 429 limits, 503 unavailable. Pagination limit default 20/max 100; input schemas. Endpoint paths below are initial contracts; document each implemented method, schema, examples and ownership in API.md.
| Service | Representative endpoints |
|---|---|
| Auth | POST /auth/register, /auth/login, /auth/logout, /auth/verify, /auth/forgot-password, /auth/reset-password; GET /auth/google/start, /auth/google/callback, /auth/me |
| Profiles | GET/PATCH /users/me/profile, /users/me/preferences, /users/me/privacy |
| Resumes | POST/GET /resumes; GET/DELETE /resumes/{id}; POST /resumes/{id}/analyze, /confirm, /activate; GET /resumes/{id}/analyses |
| ATS | POST /ats/evaluate; GET /ats/history, /ats/{id}, /ats/{id}/report; POST /ats/{id}/rewrite-suggestions |
| Jobs | GET /jobs, /jobs/{id}, /jobs/recommendations; POST/DELETE /jobs/{id}/save; GET /jobs/saved |
| Gap/insights | POST /skills/gaps; GET /skills, /skills/insights?industry=&company= |
| Learning | POST /roadmaps; GET /roadmaps; GET /learning/resources; PATCH /learning/progress/{id}; GET /learning/progress |
| Assessments | POST /assessments/start, /assessments/{id}/answer; GET /assessments/{id}/result, /assessments/history |
| Recruiter | GET/PATCH /recruiter/company; POST /recruiter/verification; GET/POST /recruiter/jobs; PATCH /recruiter/jobs/{id}; GET /recruiter/jobs/{id}/candidates and /applications |
| Applications | POST /applications; GET /applications; PATCH /applications/{id}/status (authorized recruiter) |
| Admin | GET /admin/overview, /admin/users, /admin/recruiters, /admin/audit; PATCH account/moderation/approval endpoints; CRUD /admin/skills, /industries, /resources, /questions |
| Assistant | GET/POST /assistant/conversations; DELETE /assistant/conversations/{id}; POST /assistant/conversations/{id}/messages, /assistant/actions/{id}/confirm, /cancel |
| Notifications | GET /notifications; PATCH /notifications/{id}/read; PATCH /notifications/preferences |
| Tasks | GET /tasks/{id} (owner only) |
| Health | GET /health/live, /health/ready; admin-only detailed health |
Long tasks return 202 and task ID; client polls with backoff. Success only after actual completion; error explains retry. Mutations use server validation, ownership and atomic update/idempotency.

## 5. Algorithms (locked weights)
### 5.1 Resume extraction
Validate actual file type and size; safe text extraction; clean whitespace without losing sections; regex on email/phone/links; spaCy PhraseMatcher over normalized taxonomy (including multiword patterns, contextual aliases); pretrained or rule-based section/entity extraction for education/experience/certificates; evidence spans and warnings; user confirms. Do not claim custom NER training unless actually performed and evaluated. Use lightweight spaCy pipeline initially for memory; no expensive training. Missing/not-parsed is not proof a skill is absent.

### 5.2 TF-IDF and cosine similarity
Normalize canonical skill tokens and job/profile text consistently; retain multiword skills as canonical features. Fit TfidfVectorizer on a shared corpus of active eligible jobs (transform candidate with same fitted vocabulary; never independently fit resume/job); document actual parameters and use stable corpus/version for comparisons. TF-IDF weights term frequency by document rarity; sklearn default smoothed IDF = ln((1+N)/(1+df))+1, L2-normalized vectors. Cosine = dot(A,B)/(||A|| ||B||); handle empty/zero vectors as unavailable or 0 with explanation. Fit only on job-related text, not names/personal contact; limit corpus size and cache by data version. No large model training.
Required coverage = |confirmed matched required skills| / |required skills|, using alias-normalized IDs. Matching score measures relevance, not competency or hiring probability. Keep assessed proficiency separate.

### 5.3 General ATS score (max 100)
25 formatting/readability (parse success, correct order, recognizable layout, text extraction); 20 essential sections (career-stage appropriate); 10 contact completeness/validity; 15 skills presentation (clear, supported, deduped); 15 experience OR project descriptions (freshers not penalized for no work history); 10 education; 5 language/content quality (only measurable, explainable checks). Each criterion scores 0–1 from versioned explicit subrules; show evidence, suggested corrections and score breakdown. No claim universal ATS standard. Exact measurable subrules and fixtures to be implemented/tested before feature acceptance; unknown signals must be noted, not invented.
### 5.4 Job-specific ATS (max 100)
40 required skill coverage + 25 cosine text relevance + 15 experience relevance + 10 education alignment + 10 preferred skill/certification relevance. Scores are criterion fractions multiplied by weights. Compare selected resume against selected JD (not unconfirmed profile additions). 
### 5.5 Job recommendation and recruiter ranking (max 100)
40 cosine relevance + 40 required skill coverage + 10 experience alignment + 10 education alignment. Use confirmed profile/job-related features; required eligibility filters explicit, unknown listed rather than misclassified. Return reason codes and missing skills. For any unspecified criteria (e.g. job has no education requirement), proposed policy: show N/A and normalize over applicable weights; if required information missing on candidate, mark unknown and do not award unsupported credit; show applicable weights and missing evidence. Distinguish 0 match from no available data; test identical, partially matching, disjoint, empty and missing criterion cases. No scores derived from sensitive attributes. Document rubric/version and deterministic tie-breaking (score, source freshness, stable ID).

### 5.6 Skill gap and roadmap
Set comparison required and preferred; map skill prerequisites using data-driven role_requirements; topological ordering (detect cycles), prioritize missing required then preferred, omit already completed skills or show review if assessment evidence suggests gap. Company/industry trend = count and fraction of dated, distinct permitted active postings mentioning canonical skill; report sample count/window/source; avoid extrapolating to all market. Learning resource mapping vetted and cost labeled.
### 5.7 Adaptive assessment
Start medium; select unseen reviewed items by skill/difficulty. Correct increases one level, incorrect decreases one; bound levels. Proposed initial attempt 5–10 items depending bank coverage; no repetition, insufficient bank -> unavailable/partial. Grade server-side; store individual question difficulty and correctness, versioned transparent proficiency heuristic and feedback. Never expose answer key pre-submission. Question bank generated by prompts only as drafts, manually validated before use.
### 5.8 SkillBridge Intelligence Engine (SIE)
Authenticate role and request; classify intent using rules, phrase matching and optionally lightweight retrieval (TF-IDF over curated help/intents). Resolve authorized context and route to existing services, not raw database/model access. Generate grounded template reply; optional pretrained LLM enhances phrasing/intent for non-sensitive public or synthetic information. Use Gemini free tier only after quota/terms/consent assessment: do not transmit private resumes, contact info, user history or personal data to external model; use minimal non-identifying context only when approved, restrict prompt and output, treat uploaded resume/JD and LLM output as untrusted. On timeout, quota, refusal or invalid response use deterministic fallback, label status; core algorithms still work. Text/voice; browser SpeechRecognition/SpeechSynthesis when supported, permission and disclosure if browser sends audio externally; text fallback, no recording retained by default. Store chats privately and allow deletion.
Actions: allowlist and structured arguments validation; preview exact scope and effects; generate expiring one-time confirmation nonce bound to user/action/args; confirm from UI (voice action still needs explicit confirmation), reauthorize ownership/current state, execute atomic service method once, audit; cancellation and expiry. Start with save job, update own learning progress, approved recruiter application status, admin approval operations; any additional action goes through same policy. Do not grant direct model DB access or bypass approval.

## 6. Security and privacy
Password hashing (Argon2id or bcrypt), verify on server; random one-use hashed expiring recovery tokens, generic responses/rate limiting. OAuth OIDC state/nonce/PKCE where supported, verified issuer/audience/expiry, link identities only via verified email and safe account linking; no role claims trusted from browser. Session via secure HttpOnly cookies, SameSite and CSRF protection for all mutations, explicit CORS allowlist if cross-origin; do not persist access tokens in localStorage. Choose deployment origin scheme early and test cross-site cookie restrictions. Account role/status/owner checks on every endpoint and job; no public admin provision; bootstrap admin with environment-driven one-time script. Protect against NoSQL injection and unsafe file content, bounded parsing, filename normalization, HTML escape/sanitize, no arbitrary URL fetching, safe URL redirects, least-privilege DB credential, redact logs, HTTPS, environment secrets. Rate limit logins, upload, job sync, AI and email. Audit admin/recruiter changes; delete conversations with messages. Use synthetic test resumes; no real PII until hosted security checks pass. Recruiter opt-in distinct from specific application consent. No sensitive attributes in ranking. Security checklist and privacy notice before public pilot.

## 7. Concurrency and operational limits
Render free: limited CPU/RAM (512 MB), 15-min idle sleep/cold starts, ephemeral files; not production SLA. Start Gunicorn gthread with one process and small bounded threads (e.g. 4), measure actual RSS/latency before increasing; instantiate PyMongo once per process, bounded pool, timeouts. Avoid one spaCy model per request; no heavy parallel fitting; set numeric library thread limits. Cache shared data by version, page queries, cap corpus; do not cache private responses across users. Use durable Mongo task records and a single bounded background execution slot in pilot; atomic claim/lease, recover expired leases on restart, idempotent effects, persist progress, limited attempts/backoff; no in-memory-only queue. Free web service may sleep, so work resumes on next authorized access/restart; no guaranteed always-on worker or scheduled delivery. Separate worker service is an upgrade path, not assumed free. Heavy tasks yield 202; UI polls status; rate limits/backpressure return 429/503 instead of unbounded load. Short ordinary requests must remain independently responsive within measured capacity. Email/job fetch triggered in bounded queue (respect provider terms and actual quotas); no keep-alive abuse or unauthorized crawling. 
Proposed initial load-test target: 10 concurrent mixed synthetic users for 5 min, warmed ordinary APIs p95 under 2s and <1% unexpected errors, zero cross-user access, correct queue/retry results; then attempt 25/50 if permitted, record actual latency/RSS/error and provider limits. Cold-start time measured separately. These are engineering targets, not current measurements or guaranteed capacity. Test locally/staging first; only load test own deployment within provider terms.

## 8. Infrastructure gates (official docs reviewed 29 Dec 2026)
| Component | Candidate | Evidence / restriction / decision needed |
|---|---|---|
| Frontend | Vercel Hobby | https://vercel.com/docs/plans/hobby ; https://vercel.com/legal/terms ; non-commercial only, limits. Verify Git integration and /api proxy; if blocked, propose same-origin combined static build + Flask or alternative free host. |
| Backend | Render Free | https://render.com/docs/free ; https://render.com/pricing ; https://render.com/docs/faq ; 512 MB, idle cold start, no persistent disk; suitable academic pilot, not always-on production. Actual build, startup and memory gate. |
| Database | MongoDB Atlas Free | https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/ ; https://www.mongodb.com/docs/atlas/manage-clusters/ ; 512 MB data+indexes, shared limits. Account setup, network access/TLS, DB user and persistence test. |
| OAuth | Google OAuth | https://developers.google.com/identity/protocols/oauth2/web-server ; create consent screen/client + exact redirect URI; test/publish availability, minimal identity scopes. |
| External jobs | Adzuna candidate | https://developer.adzuna.com/overview ; https://developer.adzuna.com/docs/terms_of_service ; verify available free plan, India coverage, quota, permitted storage, attribution and source redirect before integrating; no scraping or indefinite caching outside terms. Use valid own recruiter jobs during outage, clearly label live-source status. |
| Email | Brevo candidate | https://developers.brevo.com/docs/send-a-transactional-email ; https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan ; 300 sends/day free; verify sender/domain without paid domain, real deliverability and quota. Use HTTP API, secret server only; in-app continues if delivery fails. |
| LLM | Gemini API free candidate | https://ai.google.dev/gemini-api/docs/pricing ; https://ai.google.dev/gemini-api/docs/rate-limits ; free access depends on model and account, project quotas; submitted content may improve provider products; no private data. Verify model and key, usage controls and fallback. |
| Voice | Web Speech API | https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition ; limited browser support, possible third-party recognition; test supported browser, disclose and fallback. |
No paid account upgrade, credits that auto-convert to billed use, paid domain, SMS service, or unverified quota. Actual accounts, OAuth, sender, keys, API licenses, deployment and capacity not yet tested. If services cannot satisfy confirmed scope at INR 0, report and request decision rather than silently dropping features.

## 9. Testing and deployment definition of done
- Pytest: extraction/normalization, weighted scoring exact fixture, no fake data, ranking/roadmap/assessment, identity/permissions, API validation, tasks idempotency/restart and notification state.
- Integration: actual test MongoDB, register/authorization/Google, storage upload/retrieval, ATS PDF, external API adapter success/fail, email test, application transitions, AI fallback/confirmation/ownership/deletion.
- Playwright: all three roles, onboarding, both themes, hamburger/mobile, date picker keyboard, resume-to-job-to-apply, recruiter approval and status, admin CRUD, AI chat; test real backend in hosted pilot. Use synthetic profiles.
- Security: CSRF, cross-user ID substitution, pending/suspended recruiter, no admin creation, session revocation, malicious input and file size, no secret leakage, rate limits, confirmation replay.
- Locust: mixed synthetic traffic and background work; measured warm p95, failures, RAM; document tested capacity and cold starts.
- CI: frontend lint/test/build and backend tests; pin dependencies/lock; record Git commit, public URL, API health, deployment status, actual test output and blockers. No green status unless evidenced. No paid resource enablement.

## 10. Permanent Scalability & Extensibility Standards
- **Database-Driven Catalogs (No Hardcoded Business Locks)**: Skills, industries, role requirements (`role_requirements`), learning resources (`learning_resources`), and assessment questions (`questions`) are stored in MongoDB and indexed for concurrent queries. New items added to MongoDB take effect immediately across all modules without application code edits; startup seeding uses `$setOnInsert` so admin/DB additions are preserved.
- **Honest Coverage & Real Computation**: Never invent answers, ratings, durations, statistics, or universal coverage. When validated questions or job requirements are unavailable, report the limitation honestly and surface relevant Learning Hub resources.
- **Concurrency & ₹0 Constraints**: Use bounded MongoDB connection pools, compound indexes, pagination, caching, and rate limiting across Recruiter, Admin, and AI Assistant modules. 
