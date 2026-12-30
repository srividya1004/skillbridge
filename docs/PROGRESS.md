# SkillBridge — Implementation plan and progress tracker
Baseline 29 Dec 2026 | Developer Srividya | Final target 5 Jan 2027 | INR 0
Use alongside PRD.md and SRD.md. This is a live project record: update daily with commit, tests, hosted URL, blockers, next steps. Do not turn planned work into claimed completion. Target dates assume time availability and no major integration failure.

## Planning baseline (14 of 15 prepared/confirmed, 93% by count)
| Milestone | Status |
|---|---|
| Product vision, scope, deadline, cost | Confirmed |
| Authentication and onboarding | Confirmed |
| Resume analysis requirements | Confirmed |
| ATS rules and resume rewriting | Confirmed |
| Job ranking, skill gaps and company insights | Confirmed |
| Roadmap, learning, assessments, progress | Confirmed |
| Recruiter, admin, applications and notifications | Confirmed |
| Core technology stack | Confirmed |
| Original logo, themes, motion, date picker, design quality | Confirmed |
| UI/UX page concepts for three roles | Drafted/reviewed in planning |
| Hybrid AI assistant architecture and permissions | Confirmed |
| Database/API/system design | Drafted in SRD |
| PRD and SRD | Drafted and ready for review |
| Implementation/test/release plan | Drafted |
| Provider/account and environment preflight | Pending actual account checks and deployment smoke |
The milestone list is consolidated from earlier planning discussions; this percentage denotes preparation, not implementation, and differs from the earlier approximate 80% baseline. User review and external service account checks remain open.

## Actual project status
Implementation: Stage 1 foundation implemented locally (F01/F02 core vertical slice + F21/F22 deployment/security foundation).
Testing: Backend `pytest` 17/17 passed (Stage 1 + Stage 2, including F1=1.000, negation/ambiguity, distinct resume scoring & cross-resume comparability); frontend `eslint` 0 errors, `vite build` passed (30.61s), and authenticated ATS Playwright suite passed (6/6 viewports/themes).
Deployment: Stage 1 public pilot live and verified — Frontend `https://skillbridge-kohl-six.vercel.app` (Vercel Hobby), Backend `https://skillbridge-api-kath.onrender.com` (Render Free), MongoDB Atlas (`skillbridge_pilot`).

## Daily delivery schedule
| Date | Learn first | Build and integrate | Completion evidence |
|---|---|---|---|
| Dec 29 | Git, frontend/backend, cloud configuration | Verify prerequisites; open repo; save documents/logo; account preflight | Version checks, file tree, blocker list |
| Dec 30 | React components/routing, Flask APIs, MongoDB CRUD, OAuth/session/RBAC | Scaffold, reusable theme/date picker/motion, landing/auth/onboarding, role shells, cloud DB, early HTTPS pilot | Build/lint, auth role isolation, Google/recovery/email smoke or explicit blockers, hosted URLs and deployment log |
| Dec 31 | NLP/NER/regex, PDF/DOCX parsing, scoring | Upload/version/active resume + review; ATS general and job-specific weights, feedback, rewrite approval, PDF, history | Parser fixtures, ownership tests, hand-calculated score checks and report |
| Jan 1 | TF-IDF, cosine, normalization, skill gap, job data | Internal and authorized external job integration, filters, ranking, saved jobs, external apply redirect, gaps and company trends | Real permitted API test, ranking fixtures, source/provenance, outage fallback |
| Jan 2 | Prerequisites, adaptive difficulty, progress | Career roadmap, learning resources, validated questions/assessments, progress histories | Real data links, adaptive paths, milestone and score history tests |
| Jan 3 | CRUD, permissions, status machine, event/outbox | Recruiter verification, jobs, discovery/ranking, own applications, admin management, in-app/email | End-to-end internal apply, status change, notification; negative access tests |
| Jan 4 | Intent recognition, retrieval, LLM, speech, action safety | Hybrid SIE, floating + dedicated chat, personalized context, LLM and fallback, voice, history/delete, confirmed actions, integration | Real provider quota smoke, browser voice test, replay/permission tests, privacy checks |
| Jan 5 | Testing and release | Regression, accessibility/mobile/themes, security, concurrent load, production smoke, fixes, docs/viva | Verified public demo URLs, pass/fail report, performance results/limitations, release tag |
Test each increment and deploy early; do not wait until Jan 5. The timeline is compressed and optimistic for a solo developer. If an integration remains blocked, document the requirement, error and options; user approval required for any scope change. Prioritize core vertical slices and early infrastructure checks without silently deferring confirmed features.

## Feature status matrix
All F01–F22 from PRD start as Not started. For each requirement use status: Ready for coding / In progress / Implemented unverified / Tested locally / Tested hosted / Blocked. Only count acceptance after required evidence. Track both local and hosted tests and unresolved dependencies.
| Requirement | Coding | Tests | Hosted |
|---|---|---|---|
| F01 auth, F02 onboarding | In progress (Stage 1 email/password, RBAC, onboarding implemented; OAuth/Brevo unconfigured) | Tested locally & hosted (pytest + E2E) | Deployed (`https://skillbridge-kohl-six.vercel.app`) |
| F03 resume, F04 extraction | Implemented & deployed (PDF/DOCX, GridFS, spaCy PhraseMatcher, review/confirm) | Tested locally & hosted (pytest + GridFS E2E) | Deployed (`https://skillbridge-kohl-six.vercel.app`) |
| F05 ATS, F06 rewriting | Implemented & deployed (General without role, Job-Specific with role/JD, PDF report) | Tested locally & hosted (pytest + hosted E2E) | Deployed (`https://skillbridge-kohl-six.vercel.app`) |
| F07 jobs, F08 ranking | Not started | Not run | Not deployed |
| F09 gaps/insights, F10 roadmap | Not started | Not run | Not deployed |
| F11 learning, F12 assessment, F13 progress | Not started | Not run | Not deployed |
| F14 recruiter jobs, F15 discovery | Not started | Not run | Not deployed |
| F16 applications, F17 notifications | Not started | Not run | Not deployed |
| F18 admin | Not started | Not run | Not deployed |
| F19 AI, F20 actions | Not started | Not run | Not deployed |
| F21 deployment, F22 concurrency | Stage 1 foundation implemented | Tested locally & hosted (concurrent sessions + Playwright 16/16) | Deployed (`https://skillbridge-kohl-six.vercel.app`) |

## Open dependency decisions / checks
- Verify Antigravity, Python 3.11 or 3.12 (choose actual compatible dependencies), Node LTS, npm and Git on developer laptop.
- Create/check free-only GitHub, MongoDB Atlas, Render and Vercel accounts. Test public deploy and RAM usage early. Render's free service sleeps and does not offer production SLA. Do not run an always-on worker assumption. Use durable tasks.
- Google OAuth consent/client/redirect, verification/forgot-password email sender and delivery without paid domain.
- Adzuna account free quota/India availability/license/attribution/cache scope. Do not assume provider grants integration.
- Gemini free model/key/privacy, no billing or private data. Browser voice compatibility. Custom deterministic fallback.
- Actual validated skill taxonomy/assessment data, learning resources and permitted job sources. Report real coverage.
- Logo: copy exact original supplied asset into frontend/public/brand before final design. No recreated logo.
- Proposed pilot operational limits in SRD (file sizes, number of active versions, performance targets, question count) need validation and review; no unapproved scope change.

## Daily entry template
Date / task: 2026-12-29 / Stage 1 Foundation
Concept learned: Flask app factory, bounded MongoClient, Argon2id, HttpOnly+CSRF cookies, Vite+Tailwind+React DayPicker design system.
Requirement IDs: F01, F02, F21, F22 (Stage 1 foundation)
Commit: `31a235f` (Stage 1 foundation) + Stage 1 final UI & Playwright responsive suite pushed to `main`
Commands and test outcomes: `pytest backend/tests -v` (8 passed); `npm run lint` (0 errors); `npm run build` (built in 27.40s); `node tests/e2e/responsive.mjs` (Playwright Chromium: 16/16 viewport/theme checks passed across 320–1920px including 457px, 0 failures); live MongoDB Atlas `/api/v1/health/ready` (`200 connected`) and E2E auth/CSRF/onboarding/RBAC checks passed.
Hosted URL / deployment evidence: Stage 2 live on `https://skillbridge-kohl-six.vercel.app` & `https://skillbridge-api-kath.onrender.com` (`3a10007`). Hosted smoke passed: `gen1=79.68`, `gen2=82.81`, `job=67.72`, `pdf=3121 bytes`, `4/4` synthetic accounts cleaned.
Actual changes: Removed target role selector from General ATS; labeled cross-resume comparisons; verified 17/17 pytest, lint/build, and hosted Stage 2 E2E, isolation, concurrency, and latency.
Blocker and next step: Check Render dashboard RSS memory; keep Google OAuth, Brevo, and separate pilot DB credentials tracked before real users. Ready for Stage 3 approval.
Confirmed changes (user approval only): Normalized `*.md.md` doc filenames to `*.md`.
