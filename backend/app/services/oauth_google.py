import base64
import hashlib
import json
import secrets
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
import requests
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from flask import current_app

_JWKS_CACHE = {"keys": {}, "expires_at": 0.0}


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


def _hash_state(raw_state: str) -> str:
    return hashlib.sha256(raw_state.encode("utf-8")).hexdigest()


def _b64url_decode(val: str) -> bytes:
    rem = len(val) % 4
    if rem:
        val += "=" * (4 - rem)
    return base64.urlsafe_b64decode(val.encode("ascii"))


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def build_google_auth_url(db, role: str, mode: str, next_path: str = "") -> str:
    """Create a single-use OIDC state + PKCE challenge and return the Google consent URL."""
    cfg = current_app.config
    raw_state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(24)
    code_verifier = secrets.token_urlsafe(48)
    now = datetime.now(timezone.utc)

    db.oauth_states.insert_one({
        "state_hash": _hash_state(raw_state),
        "nonce": nonce,
        "code_verifier": code_verifier,
        "role": role,
        "mode": mode,
        "next_path": next_path,
        "used": False,
        "created_at": now,
        "expires_at": now + timedelta(minutes=10),
    })

    params = {
        "client_id": cfg["GOOGLE_CLIENT_ID"],
        "redirect_uri": cfg["GOOGLE_REDIRECT_URI"],
        "response_type": "code",
        "scope": "openid email profile",
        "state": raw_state,
        "nonce": nonce,
        "code_challenge": _pkce_challenge(code_verifier),
        "code_challenge_method": "S256",
        "prompt": "select_account",
    }
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params)


def consume_oauth_state(db, raw_state: str):
    """Atomically claim a single-use, unexpired OAuth state record."""
    if not raw_state:
        return None
    now = datetime.now(timezone.utc)
    return db.oauth_states.find_one_and_update(
        {"state_hash": _hash_state(raw_state), "used": False, "expires_at": {"$gt": now}},
        {"$set": {"used": True, "used_at": now}},
    )


def _get_google_jwks(force_refresh: bool = False) -> dict:
    now_m = time.monotonic()
    if not force_refresh and _JWKS_CACHE["keys"] and now_m < _JWKS_CACHE["expires_at"]:
        return _JWKS_CACHE["keys"]
    resp = requests.get("https://www.googleapis.com/oauth2/v3/certs", timeout=8)
    if resp.status_code != 200:
        raise ValueError("jwks_fetch_failed")
    keys_map = {}
    for jwk in resp.json().get("keys", []):
        if jwk.get("kty") == "RSA" and jwk.get("kid") and jwk.get("n") and jwk.get("e"):
            n_int = int.from_bytes(_b64url_decode(jwk["n"]), "big")
            e_int = int.from_bytes(_b64url_decode(jwk["e"]), "big")
            keys_map[jwk["kid"]] = rsa.RSAPublicNumbers(e_int, n_int).public_key()
    _JWKS_CACHE["keys"] = keys_map
    _JWKS_CACHE["expires_at"] = now_m + 3600.0
    return keys_map


def verify_google_id_token_signature(id_token: str, client_id: str, expected_nonce: str) -> tuple[dict | None, str]:
    """Verify Google OIDC ID token RS256 signature against Google JWKS and validate claims."""
    parts = (id_token or "").split(".")
    if len(parts) != 3:
        return None, "malformed_id_token"

    try:
        header = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
        claims = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
        sig = _b64url_decode(parts[2])
    except Exception:
        return None, "malformed_id_token"

    if header.get("alg") != "RS256" or not header.get("kid"):
        return None, "unsupported_alg"

    keys = _get_google_jwks()
    pub_key = keys.get(header["kid"])
    if pub_key is None:
        keys = _get_google_jwks(force_refresh=True)
        pub_key = keys.get(header["kid"])
    if pub_key is None:
        return None, "unknown_signing_key"

    signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
    try:
        pub_key.verify(sig, signing_input, padding.PKCS1v15(), hashes.SHA256())
    except InvalidSignature:
        return None, "invalid_signature"

    if claims.get("aud") != client_id:
        return None, "invalid_audience"
    if claims.get("iss") not in ("https://accounts.google.com", "accounts.google.com"):
        return None, "invalid_issuer"
    if claims.get("nonce") != expected_nonce:
        return None, "invalid_nonce"
    exp = int(claims.get("exp") or 0)
    if exp <= int(datetime.now(timezone.utc).timestamp()):
        return None, "token_expired"
    if claims.get("email_verified") is not True and str(claims.get("email_verified")).lower() != "true":
        return None, "email_not_verified"
    if not claims.get("sub") or not claims.get("email"):
        return None, "incomplete_claims"

    return {
        "sub": str(claims["sub"]),
        "email": str(claims["email"]).strip(),
        "name": str(claims.get("name") or claims["email"].split("@")[0]).strip()[:100],
    }, "ok"


def exchange_and_verify_google_code(code: str, code_verifier: str, expected_nonce: str) -> tuple[dict | None, str]:
    """Exchange authorization code for tokens and cryptographically verify Google ID token."""
    cfg = current_app.config
    try:
        tok_resp = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": cfg["GOOGLE_CLIENT_ID"],
                "client_secret": cfg["GOOGLE_CLIENT_SECRET"],
                "redirect_uri": cfg["GOOGLE_REDIRECT_URI"],
                "grant_type": "authorization_code",
                "code_verifier": code_verifier,
            },
            timeout=8,
        )
        if tok_resp.status_code != 200:
            return None, "token_exchange_failed"
        tok_data = tok_resp.json()
        id_token = tok_data.get("id_token")
        if not id_token:
            return None, "missing_id_token"

        return verify_google_id_token_signature(id_token, cfg["GOOGLE_CLIENT_ID"], expected_nonce)
    except (requests.RequestException, ValueError, TypeError):
        return None, "oauth_provider_error"
