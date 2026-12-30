# SkillBridge — Deployment Guide (Stage 1 Pilot)

## Architecture & Origin Strategy
- **Frontend**: Vercel Hobby (`frontend/`, root directory `frontend`).
- **Backend**: Render Free (`render.yaml`, Gunicorn `gthread` with 1 worker and 4 threads, `512 MB` RAM limit, 15-min idle sleep).
- **Database**: MongoDB Atlas Free (M0, `512 MB` storage limit).
- **Same-Origin `/api` Routing**: `frontend/vercel.json` proxies `/api/:path*` to `https://skillbridge-api-kath.onrender.com/api/:path*` so `HttpOnly` `sb_session` and `sb_csrf` cookies remain same-origin (`SameSite=Lax; Secure`). SPA fallback routes `/(.*)` to `/index.html`.

## Environment Separation (Dev vs. Pilot vs. Test)
- **Local Development (`.env`)**: `MONGODB_DB_NAME=skillbridge_dev` (keeps local development data isolated from the public pilot).
- **Automated Tests (`pytest`)**: `MONGODB_TEST_DB_NAME=skillbridge_test` (or `mongomock` isolated fixtures).
- **Public Pilot (`render.yaml`)**: `MONGODB_DB_NAME=skillbridge_pilot` (Render Free production environment).

## Live Public Pilot URLs (Verified 30 Dec 2026)
- **Frontend (Vercel Hobby)**: `https://skillbridge-kohl-six.vercel.app`
- **Backend (Render Free)**: `https://skillbridge-api-kath.onrender.com`
- **Same-Origin `/api` Proxy**: `https://skillbridge-kohl-six.vercel.app/api/v1/health/ready` → `200 connected` (`962 ms`).
- **Stage 2 Hosted Latency (Render Free 512 MB, warm)**: `upload+parse = 4923 ms`, `general ATS = 2205 ms`, `job-specific ATS = 1928 ms`, `PDF report = 976 ms`. Check Render dashboard metrics tab directly for live container RSS memory.

## Mandatory Pending Items Before Real Users (Stage 7)
1. **Google OAuth**: Configured & verified on local and Render (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` with `https://skillbridge-kohl-six.vercel.app/api/v1/auth/google/callback`; live browser Google consent flow ready for manual check).
2. **Brevo Transactional Email**: Configured & verified on local (`201 Created` via `/v3/smtp/email`) and Render (`configured: true`, `280/day` cap; note: Brevo API v3 does not expose a per-request link-tracking disable flag).
3. **Separate Pilot DB Credentials**: Local `.env` uses `skillbridge_dev` and Render uses `skillbridge_pilot`; provision a separate least-privilege MongoDB Atlas database user/credential for the hosted pilot before accepting real user data.
4. **One-Time Production Admin Provisioning**: Never copy local `skillbridge_dev` admin credentials into production. Provision a dedicated production administrator in `skillbridge_pilot` once via Render Shell (`python -m app.utils.bootstrap_admin` with unique production `ADMIN_BOOTSTRAP_EMAIL` and `ADMIN_BOOTSTRAP_PASSWORD`).
5. **Gemini 3.5 Flash-Lite on Render (Free Tier)**: Temporarily **disabled by default server-side** (`GEMINI_EXTERNAL_ENABLED=false` in `config.py` / `gemini_client.py`) until 18+ age and regional eligibility are verified; the hybrid AI architecture and deterministic `local_sie` engine remain active (`provider_mode: "local_sie"`). Optionally remove `GEMINI_API_KEY` from Render Environment Variables for defense-in-depth.
6. **Google OAuth Public Publishing**: Move the Google Cloud OAuth Consent Screen from Testing mode to **In Production** before opening sign-in to real external users.
7. **Cron Dry-Run & Security Headers (Stage 7 Phase C)**: Added `dry_run` support to `POST /api/v1/notifications/cron/dispatch` and `.github/workflows/job-alerts-cron.yml`, plus `Permissions-Policy`, conditional HSTS, and `Cache-Control: no-store` on auth/resume endpoints (awaiting Phase C deploy after local manual review).

## Required Manual Setup (User Action)
1. **MongoDB Atlas**: Create free M0 cluster, create DB user, allow network access (`0.0.0.0/0` for Render dynamic IPs), copy `MONGODB_URI` into `.env` (local) and Render Environment Variables.
2. **Render Free**: Connect GitHub repo, deploy using `render.yaml`, set `MONGODB_URI`, `CORS_ORIGINS`, `APP_PUBLIC_URL`.
3. **Vercel Hobby**: Connect GitHub repo with Root Directory = `frontend`, update `frontend/vercel.json` destination to your Render URL.
4. **Admin Bootstrap**: Run `python -m app.utils.bootstrap_admin` locally (with `.env` pointing to Atlas) or in Render Shell with `ADMIN_BOOTSTRAP_EMAIL` and `ADMIN_BOOTSTRAP_PASSWORD` set.
5. **Optional Stage 1 Integrations**:
   - **Google OAuth**: Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` on Render.
   - **Brevo Email**: Set `BREVO_API_KEY`, `BREVO_SENDER_EMAIL`, `BREVO_SENDER_NAME` on Render.
