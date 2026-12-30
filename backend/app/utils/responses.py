import logging
import re
import uuid
from flask import g, jsonify, request


class RedactingFilter(logging.Filter):
    """Redact sensitive tokens, passwords, and connection strings from logs."""

    PATTERNS = [
        re.compile(r"(mongodb(?:\+srv)?://)[^\s\"']+", re.IGNORECASE),
        re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
        re.compile(r"((?:password|secret|api_key|token)\s*[:=]\s*)[^\s,;\"']+", re.IGNORECASE),
    ]

    def filter(self, record):
        msg = record.getMessage()
        for pat in self.PATTERNS:
            msg = pat.sub(r"\1[REDACTED]", msg)
        record.msg = msg
        record.args = ()
        return True


def configure_logging(app):
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
    )
    handler.addFilter(RedactingFilter())
    app.logger.handlers = [handler]
    app.logger.setLevel(logging.INFO)


def register_request_hooks(app):
    @app.before_request
    def _assign_request_id():
        g.request_id = request.headers.get("X-Request-Id") or uuid.uuid4().hex[:16]

    @app.after_request
    def _add_security_headers(response):
        response.headers.setdefault("X-Request-Id", getattr(g, "request_id", ""))
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), geolocation=()")
        if request.is_secure:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if request.path.startswith("/api/v1/auth") or request.path.startswith("/api/v1/resumes"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


def ok(data=None, meta=None, status=200):
    payload = {"data": data, "meta": meta or {}}
    return jsonify(payload), status


def err(code, message, status=400, details=None):
    payload = {
        "error": {
            "code": code,
            "message": message,
            "request_id": getattr(g, "request_id", None),
            "details": details or {},
        }
    }
    return jsonify(payload), status


def register_error_handlers(app):
    @app.errorhandler(400)
    def _bad_request(_e):
        return err("BAD_REQUEST", "Invalid request payload.", 400)

    @app.errorhandler(404)
    def _not_found(_e):
        return err("NOT_FOUND", "Requested resource was not found.", 404)

    @app.errorhandler(405)
    def _method_not_allowed(_e):
        return err("METHOD_NOT_ALLOWED", "Method not allowed for this endpoint.", 405)

    @app.errorhandler(413)
    def _payload_too_large(_e):
        return err("PAYLOAD_TOO_LARGE", "Request payload exceeds size limit.", 413)

    @app.errorhandler(500)
    def _internal_error(e):
        app.logger.exception("Unhandled server error: %s", type(e).__name__)
        return err("INTERNAL_ERROR", "An unexpected server error occurred.", 500)
