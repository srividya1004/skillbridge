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
        "missing_config": missing,
    }


def send_transactional_email(to_email: str, to_name: str, subject: str, html_content: str):
    """Send email via Brevo HTTP API only when configured. Never fakes success."""
    status = get_email_service_status()
    if not status["configured"]:
        return False, "EMAIL_UNCONFIGURED", status["missing_config"]

    cfg = current_app.config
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
