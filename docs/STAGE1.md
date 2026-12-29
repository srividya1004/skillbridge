# SkillBridge — Antigravity kickoff / Stage 1
Use only after creating a dedicated local folder and confirming tools. Copy PRD, SRD and tracker to docs/ as PRD.md, SRD.md, PROGRESS.md. Keep this prompt as docs/STAGE1.md. Copy the original supplied SkillBridge image into frontend/public/brand/ using its actual format and name; do not redraw. If no file yet, flag asset pending and do not generate a replacement logo.
Developer: Srividya; deadline Jan 5 2027; budget INR 0. 

## Step 0 — on Windows in the Antigravity terminal
Open a dedicated empty folder such as SkillBridge (do not overwrite another project). Check:
    node --version
    npm --version
    python --version
    git --version
If a command is missing or incompatible, report it first. Use compatible Node LTS and Python 3.11/3.12 if needed; do not install/change global software blindly. Create docs/ and copy the supplied documents. Never paste passwords, connection strings, OAuth secrets or API keys into AI chat or commit them. Put secrets directly into local ignored environment files and hosting secret settings when requested. Check free plan eligibility before signup; never enter card details or upgrade.

## Paste this into Antigravity after opening the folder
You are assisting a solo developer implementing SkillBridge, an academic career intelligence platform. Read docs/PRD.md, docs/SRD.md and docs/PROGRESS.md completely; identify conflicts or missing inputs before changes. They are the baseline, not suggestions. Do not change any confirmed feature, core stack, branding or deadline. Use React JavaScript (not TypeScript), Vite, Tailwind, Flask Python, MongoDB/PyMongo, spaCy and scikit-learn according to SRD. No paid services, no external AI training, no unauthorized scraping. Write production-oriented code and test it. Do not invent a working integration, data, metric or test result. Explain key files/concepts in simple English after each stage.

**Stage 1 ONLY: create and test the application foundation. Do not implement all modules at once.**
1. Inspect current folder and docs; preserve existing files. Report proposed commands, compatibility, project structure and blockers. If nonempty unexpected project exists, stop before overwriting.
2. Initialize Git (local only until user authorizes remote); create .gitignore for .env, .venv, node_modules, generated files, private uploads and credentials; .env.example with placeholders. Never generate secrets into tracked files. 
3. Scaffold frontend (Vite React JS) and backend (Flask application factory, modular blueprints, configuration, validation, consistent JSON responses, logging, /api/v1/health/live and /health/ready). Provide requirements.txt and lockfile, tests, minimal CI/build config. Do not use Flask debug server for hosted production. Make local development convenient without breaking deployment. 
4. Shared design system: existing exact logo (asset pending if not present), SRD colours, readable typography, light/dark themes with preference persistence, responsive layouts, grouped collapsible sidebar, minimal glassmorphism, hover/focus/reduced motion, reusable date picker for needed dates, unique landing and auth layouts. Make dark logo readable without changing brand. Use optional motion library only if needed; no heavy video download. No fake stats, no screen full of decorative content. For not-yet-implemented routes clearly indicate development pending; do not claim functionality.
5. Create cloud database connection configuration with a single bounded MongoClient per process; health readiness verifies actual DB connection when configured. No production in-memory database fallback or dummy successful connection. Include test config and test fixtures separate. Implement initial collections and required unique indexes (auth/user/profile/recruiter). 
6. First vertical slice: implement email/password registration, login/logout, verified sessions and role permissions, job seeker/recruiter roles, admin provision separately. Include secure password hashes, CSRF, input validation, generic auth errors, rate limiting, private-default, pending recruiter state, job seeker onboarding with optional resume (upload processing next stage; explicit UI state), multiple roles + Other, manual profile. Google OAuth and email verification/password recovery use real verified adapters/config, not stubs displayed as success. If secrets or provider approvals are missing, implement safe disabled/unconfigured state, list exact required configuration and pause only that integration. Never accept a browser-supplied admin role.
7. Configure early public pilot deployment: prepare Vercel static frontend + Render free Flask service or documented same-origin routing arrangement; keep all secrets on backend. Use production Gunicorn and HTTPS, explicit origins; verify secure cookie/CSRF approach and cross-site restrictions. Start lean: don't install heavy NLP models until needed, no dedicated paid workers. Add /health checks and deployment instructions. Actual service signups and integration checks require user action; do not claim public deployment until URL verified.
8. Test changes: backend auth/validation/roles/ownership, frontend lint/build, Playwright smoke for navigation/theme/responsiveness, DB readiness behavior, actual login if configured. Record exact commands and pass/fail outputs; do not silently skip. Update docs/API.md, DATABASE.md, TESTING.md, DEPLOYMENT.md and PROGRESS.md with status per requirement. 
9. Finish by reporting changed files, concepts learned, exact run commands, actual results, blockers, next task. STOP before Stage 2 and ask for review. No pushing or paid API calls automatically.

## Stage 1 acceptance checklist
- [ ] Existing docs and logo preserved.
- [ ] Frontend and backend run; frontend production build succeeds.
- [ ] Actual MongoDB connection verified or blocked explicitly.
- [ ] Email/password login, role permissions and private-default profile tested.
- [ ] Google/OAuth and recovery configuration validated or flagged blocked.
- [ ] Pending recruiter restricted; no public admin creation.
- [ ] Shared layout/theme/hover/calendar behavior tested; readable and not cluttered.
- [ ] Public HTTPS frontend/backend deployed and tested, or named blocker with no false claim.
- [ ] Tests and tracker updated, exact next module agreed.
