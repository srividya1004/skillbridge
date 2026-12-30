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
Testing: Backend `pytest` 23/23 passed (Stages 1–3, including HTML entity unescape, HR taxonomy, persistent MongoDB quota/cache & concurrent race tests); frontend `eslint` 0 errors, `vite build` passed (22.90s), live 4-industry Jooble searches passed (`4/100` quota), and authenticated Playwright passed (6/6 viewports/themes).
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
| F07 jobs, F08 ranking | Implemented locally (Jooble India `in.jooble.org` + quota/cache + TF-IDF 40/40/10/10 + Job Explorer) | Tested locally (pytest + live Jooble API + Playwright) | Pending deploy |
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
Date / task: 2026-12-30 / Stage 3 Job Recommendation Engine & Job Explorer
Concept learned: Hybrid job normalization, HTML entity sanitization, persistent atomic MongoDB quota/cache (`100/day`, `00:00 UTC`), TF-IDF + weighted ranking (`40+40+10+10`), and user-first UI copy.
Requirement IDs: F07, F08 (Stage 3)
Commit: Local Stage 3 complete & verified (pending manual review before commit/deploy)
Commands and test outcomes: `pytest backend/tests -v` (23 passed); `npm run lint` (0 errors); `npm run build` (22.90s); `node tests/e2e/ats_authenticated.mjs` (6/6 viewports/themes); live 4-industry Jooble India searches (`Digital Marketing`, `Finance`, `Human Resources`, `Python`) passed (`4/100` quota).
Hosted URL / deployment evidence: Stage 1 & Stage 2 live at `https://skillbridge-kohl-six.vercel.app` & `https://skillbridge-api-kath.onrender.com`; Stage 3 pending manual review before deploy.
Actual changes: Implemented Jooble India (`in.jooble.org`) adapter with atomic MongoDB quota/cache, HR taxonomy, HTML entity decoding, city alias matching, Job Explorer UI with Search Jobs button & comboboxes, ATS Checker link, and permanent standards in `DESIGN_SYSTEM.md`.
Known limitations & pending items: External Jooble listings provide partial snippets (`is_partial_snippet: true`); text extraction cannot inspect visual PDF layout; Render Free has 512 MB RAM & 15-min idle sleep. Mandatory before real users: Google OAuth, Brevo email, Forgot Password, separate least-privilege pilot DB credentials.
Remaining schedule (30 Dec 2026 -> 5 Jan 2027): Stages 1–6 & Stage 7 Phase A (Google OAuth OIDC with RS256 JWKS signature verification, PKCE & strict no-auto-link policy, Brevo transactional email service with 280/day quota cap & branded templates, Forgot/Reset Password with single-use hashed tokens & session revocation, production env precedence fix, high-contrast reset alerts) deployed & verified (`7cf5876`; `45/45` pytest, `npm run lint`, `npm run build`, hosted `https://skillbridge-kohl-six.vercel.app` API/OAuth-start/recovery/Playwright checks with synthetic cleanup; awaiting manual production Google consent & inbox check before Phase B) -> Stage 7 Phase B (Email notifications for job alerts & application updates, combined Jooble/Gemini/Brevo quota verification) -> Stage 7 Phase C (Separate least-privilege pilot DB credentials, one-time production admin provisioning in `skillbridge_pilot`, cross-module catalog integration) -> Stage 7 Phase D (Final security, concurrency & load testing, final hosted verification & public release by 5 Jan 2027).
