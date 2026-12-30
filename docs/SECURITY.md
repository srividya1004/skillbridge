# SkillBridge — Security & Privacy Architecture (Stage 7 Phase C)

## 1. Authentication, Sessions & CSRF
- **Session Cookies**: `sb_session` is `HttpOnly`, `SameSite=Lax`, and `Secure` in production (`ProductionConfig`), backed by SHA-256 hashed tokens (`db.sessions.token_hash`) with MongoDB TTL expiration (`expires_at`).
- **CSRF Protection**: Double-submit `sb_csrf` cookie + `X-CSRF-Token` header verified against `session_csrf` via constant-time `hmac.compare_digest` on all authenticated state-changing requests (`POST`, `PATCH`, `PUT`, `DELETE`).
- **Password Security**: `bcrypt`/`werkzeug` salted hashing, password strength validation, anti-enumeration `forgot-password`, single-use expiring `auth_tokens`, and full session revocation upon password reset.
- **Google OAuth**: OIDC authorization code flow with `S256` PKCE, single-use `oauth_states` (`TTL 10 min`), RS256 JWKS signature verification (`cryptography`), `admin` role blocking (`403`), and no automatic email-only linking onto existing password accounts.

## 2. Role Isolation & Privacy
- **Three Isolated Workspaces**: `job_seeker` (`/seeker`), `recruiter` (`/recruiter`), and `admin` (`/admin`), enforced server-side via `@require_role(...)` and `@require_approved_recruiter`. Public admin registration is blocked (`403`).
- **Private Resumes & Candidate Consent**: Resumes are stored privately in MongoDB GridFS scoped by `owner_id`. Candidate discovery requires explicit `discoverable` opt-in, and ranking excludes protected/irrelevant personal attributes.
- **AI Privacy Safeguards**: `gemini_client.py` sends only `sanitize_non_pii_prompt()` output (emails, phones, and 24-hex IDs redacted) plus non-identifying context flags to `gemini-3.5-flash-lite`; private resumes, PII, and DB records are never transmitted externally.
- **Notification & Unsubscribe Tokens**: `unsubscribe_token_hash` is SHA-256 hashed in `notification_preferences`; `serialize_preferences` never returns raw tokens to the browser. Valid unsubscribe requests immediately cancel queued `pending`/`failed` `job_alert` rows in `email_outbox`.

## 3. Transport, Headers & Logging
- **HTTP Security Headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(), geolocation=()`, conditional `Strict-Transport-Security` on HTTPS, and `Cache-Control: no-store` on `/api/v1/auth*` and `/api/v1/resumes*`.
- **Rate Limiting**: Bounded thread-safe sliding-window limiter (`rate_limit`) on auth, OAuth, password recovery, and AI assistant endpoints.
- **Log Redaction**: `RedactingFilter` strips `mongodb+srv://...`, `Bearer ...`, and `password`/`secret`/`api_key`/`token` values from `app.logger`.
- **Cron Endpoint Protection**: `POST /api/v1/notifications/cron/dispatch` requires constant-time `X-Cron-Secret` verification (`CRON_DISPATCH_SECRET`) and supports read-only `dry_run: true`.

## 4. Mandatory Manual Production Actions (Before Phase D / Real Users)
1. **Separate Pilot DB User**: Create a least-privilege MongoDB Atlas user scoped to `skillbridge_pilot` (separate from `skillbridge_dev`).
2. **One-Time Production Admin Provisioning**: Run `python -m app.utils.bootstrap_admin` once in Render Shell against `skillbridge_pilot` with unique production credentials.
3. **Google OAuth Public Publishing**: Submit the Google Cloud OAuth Consent Screen for **In Production** verification (currently Testing mode restricts sign-in to added test users).
4. **Brevo Domain/Sender Authentication**: Maintain verified sender authentication (SPF/DKIM) on Brevo for inbox deliverability.
