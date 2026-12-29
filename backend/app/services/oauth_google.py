from flask import current_app


def get_google_oauth_status():
    cfg = current_app.config
    configured = bool(
        cfg.get("GOOGLE_CLIENT_ID")
        and cfg.get("GOOGLE_CLIENT_SECRET")
        and cfg.get("GOOGLE_REDIRECT_URI")
    )
    missing = []
    if not cfg.get("GOOGLE_CLIENT_ID"):
        missing.append("GOOGLE_CLIENT_ID")
    if not cfg.get("GOOGLE_CLIENT_SECRET"):
        missing.append("GOOGLE_CLIENT_SECRET")
    if not cfg.get("GOOGLE_REDIRECT_URI"):
        missing.append("GOOGLE_REDIRECT_URI")
    return {
        "configured": configured,
        "provider": "google_oidc",
        "missing_config": missing,
    }
