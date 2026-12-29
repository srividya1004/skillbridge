import threading
import time
from collections import defaultdict, deque
from functools import wraps
from flask import current_app, request
from app.utils.responses import err


class InMemoryRateLimiter:
    """Bounded thread-safe sliding-window rate limiter per process."""

    def __init__(self, max_keys=5000):
        self._lock = threading.Lock()
        self._buckets = defaultdict(deque)
        self._max_keys = max_keys

    def check(self, key: str, max_requests: int, window_sec: int):
        now = time.monotonic()
        cutoff = now - window_sec
        with self._lock:
            if len(self._buckets) > self._max_keys and key not in self._buckets:
                self._buckets.clear()
            dq = self._buckets[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= max_requests:
                retry_after = max(1, int(dq[0] + window_sec - now) + 1)
                return False, retry_after
            dq.append(now)
            return True, 0


_limiter = InMemoryRateLimiter()


def rate_limit(scope: str, max_requests=None, window_sec=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            limit = max_requests or current_app.config.get("RATE_LIMIT_AUTH_MAX", 15)
            window = window_sec or current_app.config.get("RATE_LIMIT_AUTH_WINDOW_SEC", 60)
            client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
            allowed, retry_after = _limiter.check(f"{scope}:{client_ip}", limit, window)
            if not allowed:
                resp, status = err(
                    "RATE_LIMITED",
                    "Too many requests. Please wait before trying again.",
                    429,
                    {"retry_after_seconds": retry_after},
                )
                resp.headers["Retry-After"] = str(retry_after)
                return resp, status
            return fn(*args, **kwargs)

        return wrapper

    return decorator
