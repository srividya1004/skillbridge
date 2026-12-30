import os
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from app.api.admin import admin_bp
from app.api.applications import applications_bp
from app.api.assistant import assistant_bp
from app.api.ats import ats_bp
from app.api.auth import auth_bp
from app.api.career_dev import assessments_bp, learning_bp, skills_bp
from app.api.health import health_bp
from app.api.jobs import jobs_bp
from app.api.profiles import profiles_bp
from app.api.recruiter import recruiter_bp
from app.api.resumes import resumes_bp
from app.config import CONFIG_MAP
from app.models.db import create_mongo_client, ensure_indexes
from app.utils.responses import configure_logging, register_error_handlers, register_request_hooks


def create_app(config_name=None, db_override=None):
    load_dotenv()
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    cfg_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])

    app = Flask(__name__)
    app.config.from_object(cfg_cls)

    configure_logging(app)
    register_request_hooks(app)
    register_error_handlers(app)

    CORS(
        app,
        origins=app.config["CORS_ORIGINS"],
        supports_credentials=True,
        allow_headers=["Content-Type", "X-CSRF-Token", "X-Request-Id"],
        methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    )

    if db_override is not None:
        app.extensions["mongo_client"] = None
        app.extensions["db"] = db_override
        ensure_indexes(db_override)
    else:
        client = create_mongo_client(app.config["MONGODB_URI"])
        app.extensions["mongo_client"] = client
        app.extensions["db"] = client[app.config["MONGODB_DB_NAME"]] if client is not None else None
        if app.extensions["db"] is not None and not app.config["TESTING"]:
            try:
                ensure_indexes(app.extensions["db"])
            except Exception as exc:
                app.logger.warning("Index initialization deferred: %s", type(exc).__name__)

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profiles_bp)
    app.register_blueprint(resumes_bp)
    app.register_blueprint(ats_bp)
    app.register_blueprint(jobs_bp)
    app.register_blueprint(skills_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(assessments_bp)
    app.register_blueprint(recruiter_bp)
    app.register_blueprint(applications_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(assistant_bp)

    return app
