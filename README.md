# SkillBridge — Connecting Talent to Tomorrow

SkillBridge is a privacy-first, AI-assisted career intelligence and recruitment platform built for Job Seekers, Recruiters, and Administrators on a ₹0 free-tier architecture.

## Live Public Pilot URLs
- **Web Application (Vercel Hobby)**: https://skillbridge-kohl-six.vercel.app
- **Backend API (Render Free)**: https://skillbridge-api-kath.onrender.com
- **Privacy Policy**: https://skillbridge-kohl-six.vercel.app/privacy
- **Terms of Service**: https://skillbridge-kohl-six.vercel.app/terms

## Technology Stack
- **Frontend**: React (JavaScript), Vite, Tailwind CSS, Motion, Lucide Icons
- **Backend**: Python 3.14, Flask, Gunicorn (`gthread`), Argon2id, spaCy, scikit-learn
- **Database**: MongoDB Atlas Free (M0) with GridFS private resume storage & TTL/unique indexes
- **Integrations**: Google OAuth (OIDC + PKCE), Brevo HTTP v3 transactional email, Jooble India REST API (`100/day`), GitHub Actions daily cron (`dry_run` supported), Local SkillBridge Intelligence Engine (`local_sie`; external Gemini disabled by default)

## Final Feature Checklist (F01–F22)
- [x] **Authentication & Onboarding (F01, F02)**: Email/password + Google OAuth Sign-In (`S256` PKCE), Argon2id, HttpOnly/CSRF sessions, Brevo password recovery, three isolated workspaces (`/seeker`, `/recruiter`, `/admin`).
- [x] **Resume Intelligence & ATS (F03–F06)**: PDF/DOCX upload to private GridFS (up to 5 versions), spaCy + taxonomy extraction, user review/confirm, General & Job-Specific ATS evaluation, user-approved rewrites, PDF reports.
- [x] **Job Explorer & Ranking (F07, F08)**: Jooble India integration with atomic MongoDB quota/cache (`100/day`), internal recruiter jobs, TF-IDF + weighted skill/role/location ranking, saved jobs.
- [x] **Career Development (F09–F13)**: Multi-industry Skill Gap Analyzer, interactive prerequisite Career Roadmaps, multi-language Learning Hub (34 curated resources), adaptive Skill Assessments (7 DB-driven skills), Company/Industry Insights, synchronized Seeker Dashboard.
- [x] **Recruiter, Applications & Admin (F14–F18)**: Admin-verified recruiter workflow, consent-based candidate discovery, internal applications & status updates, Admin analytics & catalog moderation.
- [x] **SkillBridge AI & Notifications (F19, F20)**: Context-aware `local_sie` assistant with confirmation-gated actions, in-app notifications, Brevo email outbox with auth-quota priority, preferences, 1-click unsubscribe, and GitHub Actions daily cron.
- [x] **Deployment & Concurrency (F21, F22)**: Same-origin Vercel `/api/*` proxy, MongoDB Atlas isolation (`skillbridge_dev` vs `skillbridge_pilot` via `skillbridge_prod_user`), security headers, rate limiting, and `51/51` automated tests.

## Known Limitations & Pending Manual Items
1. **Google OAuth Branding Appeal**: Branding appeal submitted on **1 January 2027** and currently **under review** by Google.
2. **Voice Assistant (Verified)**: Speech-to-Text and Text-to-Speech were manually verified in Chrome on production HTTPS (`https://skillbridge-kohl-six.vercel.app`).
3. **Job Alert Email Receipt (Verified)**: Manual controlled email receipt and job-specific `Apply Now` link verification passed on **1 January 2027**; scheduled eligible-user daily cron delivery (`03:30 UTC`) awaits confirmation on its next automated run.
4. **External Gemini Disabled by Default**: `GEMINI_EXTERNAL_ENABLED=false` preserves `local_sie` until verified 18+ age and non-EEA/UK/CH eligibility or a paid/zero-retention tier is established.
4. **Free-Tier Hosting & Bounded Concurrency**: Render Free (`512 MB` RAM, 1 Gunicorn worker / 4 threads, 15-min idle sleep), MongoDB Atlas M0 (`512 MB`), Jooble (`100/day`), Brevo (`280/day` pilot cap). Lazy NLP/ML loading reduced local app import from `47.2s` → `1.2s` (`53.1 MB` boot RSS, `114.6 MB` after first NLP use); hosted `/health/ready` first hit `3,591 ms` / warm `1,010 ms`, warm login `2,143 ms`, warm `/auth/me` `1,031 ms`, and first-use ML `/users/me/dashboard` `13,918 ms` (subsequent warm hits avoid ML import cost). Local bounded `6`-request 3-role concurrency smoke (`1.39s`, `222.1 MB` RSS) does not imply unlimited multi-user capacity.
5. **External Content Caveats**: Jooble snippets may be partial (`is_partial_snippet`), text extraction cannot inspect visual PDF layout, and `res-finmod-cfi` (classified `free_preview`) returns HTTP `403` to automated scrapers while remaining accessible manually in a browser.

## Documentation Index
- [docs/PRD.md](docs/PRD.md) · [docs/SRD.md](docs/SRD.md) · [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md)
- [docs/API.md](docs/API.md) · [docs/DATABASE.md](docs/DATABASE.md) · [docs/SECURITY.md](docs/SECURITY.md)
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) · [docs/TESTING.md](docs/TESTING.md) · [docs/PROGRESS.md](docs/PROGRESS.md)
