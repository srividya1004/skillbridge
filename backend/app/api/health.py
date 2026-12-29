from flask import Blueprint, current_app
from app.models.db import check_db_health
from app.services.email_brevo import get_email_service_status
from app.services.oauth_google import get_google_oauth_status
from app.utils.responses import err, ok

health_bp = Blueprint("health", __name__, url_prefix="/api/v1/health")


@health_bp.get("/live")
def live():
    return ok({"status": "alive", "service": "skillbridge-api"})


@health_bp.get("/ready")
def ready():
    client = current_app.extensions.get("mongo_client")
    db_name = current_app.config["MONGODB_DB_NAME"]
    healthy, reason = check_db_health(client, db_name)
    integrations = {
        "google_oauth": get_google_oauth_status(),
        "email_brevo": get_email_service_status(),
    }
    if not healthy:
        return err(
            "SERVICE_UNAVAILABLE",
            "Database readiness check failed.",
            503,
            {"database": reason, "integrations": integrations},
        )
    return ok({"status": "ready", "database": reason, "integrations": integrations})
