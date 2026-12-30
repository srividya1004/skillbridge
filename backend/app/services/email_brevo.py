import hashlib
import html
from datetime import datetime, timezone
import requests
from flask import current_app


def get_email_service_status():
    cfg = current_app.config
    configured = bool(cfg.get("BREVO_API_KEY") and cfg.get("BREVO_SENDER_EMAIL"))
    missing = []
    if not cfg.get("BREVO_API_KEY"):
        missing.append("BREVO_API_KEY")
    if not cfg.get("BREVO_SENDER_EMAIL"):
        missing.append("BREVO_SENDER_EMAIL")
    return {
        "configured": configured,
        "provider": "brevo_http_api",
        "daily_limit": int(cfg.get("BREVO_DAILY_LIMIT", 280)),
        "missing_config": missing,
    }


def _reserve_brevo_quota(db, api_key: str, daily_limit: int, priority: str = "essential") -> bool:
    if db is None:
        return True
    reserved_auth = int(current_app.config.get("BREVO_RESERVED_AUTH_QUOTA", 50))
    effective_limit = daily_limit if priority == "essential" else max(0, daily_limit - reserved_auth)
    if effective_limit <= 0:
        return False
    day_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    fp = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:12]
    existing = db.provider_quotas.find_one({"provider": "brevo", "day": day_str, "key_fingerprint": fp})
    if existing and existing.get("count", 0) >= effective_limit:
        return False
    res = db.provider_quotas.find_one_and_update(
        {"provider": "brevo", "day": day_str, "key_fingerprint": fp, "count": {"$lt": effective_limit}},
        {"$inc": {"count": 1}, "$set": {"updated_at": datetime.now(timezone.utc)}},
    )
    if not res:
        if not existing:
            try:
                db.provider_quotas.insert_one({
                    "provider": "brevo",
                    "day": day_str,
                    "key_fingerprint": fp,
                    "count": 1,
                    "updated_at": datetime.now(timezone.utc),
                })
                return True
            except Exception:
                return False
        return False
    return True


def render_skillbridge_email(title: str, body_html: str, cta_label: str | None = None, cta_url: str | None = None) -> str:
    """Responsive branded SkillBridge HTML email template."""
    cfg = current_app.config
    public_url = (cfg.get("APP_PUBLIC_URL") or "https://skillbridge-kohl-six.vercel.app").rstrip("/")
    logo_url = f"{public_url}/brand/SkillBridge%20Gradient%20Arch%20Logo.png"
    safe_title = html.escape(title)
    cta_block = ""
    if cta_label and cta_url:
        safe_label = html.escape(cta_label)
        safe_url = html.escape(cta_url, quote=True)
        cta_block = (
            f'<p style="margin:24px 0 8px 0;">'
            f'<a href="{safe_url}" sib-no-track data-sib-no-track="true" '
            f'style="display:inline-block;background:#06628E;color:#ffffff;'
            f'text-decoration:none;font-weight:600;font-size:14px;padding:12px 22px;border-radius:10px;">'
            f'{safe_label}</a></p>'
        )

    return f"""<!doctype html>
<html lang="en">
<body style="margin:0;padding:0;background:#F5F8FC;font-family:Inter,system-ui,-apple-system,sans-serif;color:#0B1424;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:28px 12px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:560px;background:#FFFFFF;border:1px solid #D8E2EF;border-radius:16px;overflow:hidden;">
          <tr>
            <td style="padding:20px 24px;border-bottom:1px solid #D8E2EF;background:linear-gradient(135deg,#F5F8FC 0%,#EEF4FB 100%);">
              <img src="{logo_url}" alt="SkillBridge" height="36" style="display:block;border:0;height:36px;width:auto;" />
            </td>
          </tr>
          <tr>
            <td style="padding:24px;">
              <h1 style="margin:0 0 12px 0;font-size:20px;line-height:1.3;color:#063B65;">{safe_title}</h1>
              <div style="font-size:14px;line-height:1.6;color:#334155;">{body_html}</div>
              {cta_block}
            </td>
          </tr>
          <tr>
            <td style="padding:16px 24px;background:#F5F8FC;border-top:1px solid #D8E2EF;font-size:12px;color:#475569;">
              SkillBridge — Career Intelligence &amp; Talent Matching<br/>
              If you did not request this email, you can safely ignore it.
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def send_transactional_email(to_email: str, to_name: str, subject: str, html_content: str, db=None, priority: str = "essential"):
    """Send email via Brevo HTTP API v3 only when configured & within daily free quota. Never fakes success."""
    status = get_email_service_status()
    if not status["configured"]:
        return False, "EMAIL_UNCONFIGURED", status["missing_config"]

    cfg = current_app.config
    target_db = db if db is not None else current_app.extensions.get("db")
    if not _reserve_brevo_quota(target_db, cfg["BREVO_API_KEY"], status["daily_limit"], priority=priority):
        return False, "EMAIL_QUOTA_EXHAUSTED", []

    try:
        resp = requests.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": cfg["BREVO_API_KEY"],
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={
                "sender": {
                    "name": cfg["BREVO_SENDER_NAME"],
                    "email": cfg["BREVO_SENDER_EMAIL"],
                },
                "to": [{"email": to_email, "name": to_name or to_email}],
                "subject": subject,
                "htmlContent": html_content,
            },
            timeout=8,
        )
        if 200 <= resp.status_code < 300:
            return True, "SENT", []
        return False, f"BREVO_HTTP_{resp.status_code}", []
    except requests.RequestException:
        return False, "EMAIL_DELIVERY_FAILED", []


def send_password_reset_email(to_email: str, to_name: str, reset_url: str, db=None):
    safe_name = html.escape(to_name or "there")
    body = (
        f"<p>Hi {safe_name},</p>"
        "<p>We received a request to reset your SkillBridge password. Click the button below to choose a new password. "
        "This link expires in <strong>30 minutes</strong> and can only be used once.</p>"
    )
    html_doc = render_skillbridge_email(
        "Reset your SkillBridge password",
        body,
        cta_label="Reset Password",
        cta_url=reset_url,
    )
    return send_transactional_email(to_email, to_name, "Reset your SkillBridge password", html_doc, db=db)


def send_notification_email(to_email: str, to_name: str, title: str, message: str, link_path: str = "", db=None):
    """Reusable helper for job alerts and application status notifications."""
    cfg = current_app.config
    public_url = (cfg.get("APP_PUBLIC_URL") or "https://skillbridge-kohl-six.vercel.app").rstrip("/")
    cta_url = f"{public_url}{link_path}" if link_path.startswith("/") else None
    body = f"<p>Hi {html.escape(to_name or 'there')},</p><p>{html.escape(message)}</p>"
    html_doc = render_skillbridge_email(
        title,
        body,
        cta_label="Open in SkillBridge" if cta_url else None,
        cta_url=cta_url,
    )
    return send_transactional_email(to_email, to_name, f"SkillBridge: {title}", html_doc, db=db)
