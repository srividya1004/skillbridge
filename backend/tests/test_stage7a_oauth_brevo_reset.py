import base64
import json
import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse
import requests
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa


def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _make_signed_rs256_jwt(priv_key, kid: str, claims: dict) -> str:
    header = _b64u(json.dumps({"alg": "RS256", "kid": kid, "typ": "JWT"}).encode("utf-8"))
    payload = _b64u(json.dumps(claims).encode("utf-8"))
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = priv_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{header}.{payload}.{_b64u(sig)}"


def test_google_oauth_oidc_signature_linking_replay_and_admin_block(app, mock_db, monkeypatch):
    app.config["GOOGLE_CLIENT_ID"] = "test-google-client-id"
    app.config["GOOGLE_CLIENT_SECRET"] = "test-google-client-secret"
    app.config["GOOGLE_REDIRECT_URI"] = "http://localhost:5173/api/v1/auth/google/callback"
    app.config["APP_PUBLIC_URL"] = "http://localhost:5173"

    priv_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_nums = priv_key.public_key().public_numbers()
    n_bytes = pub_nums.n.to_bytes((pub_nums.n.bit_length() + 7) // 8, "big")
    e_bytes = pub_nums.e.to_bytes((pub_nums.e.bit_length() + 7) // 8, "big")
    jwk = {"kty": "RSA", "kid": "test-kid-1", "n": _b64u(n_bytes), "e": _b64u(e_bytes)}

    c = app.test_client()

    # 1. Admin role via Google OAuth must be blocked
    r_adm = c.get("/api/v1/auth/google/start?role=admin")
    assert r_adm.status_code == 403

    # 2. Start OAuth as job_seeker
    r_start = c.get("/api/v1/auth/google/start?role=job_seeker&mode=register&format=json")
    assert r_start.status_code == 200
    auth_url = r_start.get_json()["data"]["auth_url"]
    qs = parse_qs(urlparse(auth_url).query)
    state = qs["state"][0]
    nonce = qs["nonce"][0]
    assert qs["code_challenge_method"][0] == "S256"

    signed_id_token = _make_signed_rs256_jwt(priv_key, "test-kid-1", {
        "aud": "test-google-client-id",
        "iss": "https://accounts.google.com",
        "nonce": nonce,
        "exp": int(datetime.now(timezone.utc).timestamp()) + 300,
        "email_verified": True,
        "sub": "google-sub-123",
        "email": "gseeker@example.com",
        "name": "Google Seeker",
    })

    class _MockResp:
        def __init__(self, code, data):
            self.status_code = code
            self._data = data
        def json(self):
            return self._data

    def _mock_post(url, data=None, **kwargs):
        assert "oauth2.googleapis.com/token" in url
        return _MockResp(200, {"id_token": signed_id_token})

    def _mock_get(url, params=None, **kwargs):
        assert "googleapis.com/oauth2/v3/certs" in url
        return _MockResp(200, {"keys": [jwk]})

    monkeypatch.setattr(requests, "post", _mock_post)
    monkeypatch.setattr(requests, "get", _mock_get)
    from app.services import oauth_google
    oauth_google._JWKS_CACHE["keys"] = {}

    # 3. Callback verifies RS256 signature, creates private job_seeker and sets session cookies
    r_cb = c.get(f"/api/v1/auth/google/callback?code=auth-code-1&state={state}")
    assert r_cb.status_code == 302
    assert "/seeker/onboarding" in r_cb.headers["Location"]
    assert c.get_cookie("sb_session") is not None

    user = mock_db.users.find_one({"email_normalized": "gseeker@example.com"})
    assert user["role"] == "job_seeker"
    assert user["google_sub"] == "google-sub-123"
    prof = mock_db.job_seeker_profiles.find_one({"user_id": user["_id"]})
    assert prof["visibility"] is False

    # 4. State replay is rejected safely
    r_replay = c.get(f"/api/v1/auth/google/callback?code=auth-code-1&state={state}")
    assert r_replay.status_code == 302
    assert "oauth_error=" in r_replay.headers["Location"]

    # 5. Existing password-based account with matching email MUST NOT auto-link
    c.post("/api/v1/auth/register", json={
        "name": "Existing PW User",
        "email": "pwonly@example.com",
        "password": "Password1",
        "role": "job_seeker",
    })
    r_s2 = c.get("/api/v1/auth/google/start?role=job_seeker&mode=login&format=json")
    qs2 = parse_qs(urlparse(r_s2.get_json()["data"]["auth_url"]).query)
    signed_id_token = _make_signed_rs256_jwt(priv_key, "test-kid-1", {
        "aud": "test-google-client-id",
        "iss": "https://accounts.google.com",
        "nonce": qs2["nonce"][0],
        "exp": int(datetime.now(timezone.utc).timestamp()) + 300,
        "email_verified": True,
        "sub": "google-sub-pwonly",
        "email": "pwonly@example.com",
        "name": "PW Only",
    })
    r_cb2 = c.get(f"/api/v1/auth/google/callback?code=auth-code-2&state={qs2['state'][0]}")
    assert r_cb2.status_code == 302
    assert "oauth_error=" in r_cb2.headers["Location"]
    pw_user = mock_db.users.find_one({"email_normalized": "pwonly@example.com"})
    assert pw_user.get("google_sub") is None


def test_brevo_email_forgot_and_reset_password_revokes_sessions(app, mock_db, monkeypatch):
    app.config["BREVO_API_KEY"] = "test-brevo-key"
    app.config["BREVO_SENDER_EMAIL"] = "noreply@skillbridge.test"
    app.config["BREVO_SENDER_NAME"] = "SkillBridge"
    app.config["BREVO_DAILY_LIMIT"] = 1
    app.config["APP_PUBLIC_URL"] = "http://localhost:5173"

    c = app.test_client()
    r_reg = c.post("/api/v1/auth/register", json={
        "name": "Reset User",
        "email": "reset.user@example.com",
        "password": "OldPassword1",
        "role": "job_seeker",
    })
    assert r_reg.status_code == 201
    assert c.get("/api/v1/auth/me").status_code == 200

    sent_payloads = []

    class _BrevoResp:
        status_code = 201

    def _mock_brevo_post(url, headers=None, json=None, **kwargs):
        sent_payloads.append({"url": url, "json": json})
        return _BrevoResp()

    monkeypatch.setattr(requests, "post", _mock_brevo_post)

    # 1. Non-existent email returns exact same generic 200 without sending email
    r_unknown = c.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert r_unknown.status_code == 200
    assert len(sent_payloads) == 0

    # 2. Existing email sends branded reset link via Brevo
    r_forgot = c.post("/api/v1/auth/forgot-password", json={"email": "reset.user@example.com"})
    assert r_forgot.status_code == 200
    assert r_forgot.get_json()["data"]["message"] == r_unknown.get_json()["data"]["message"]
    assert len(sent_payloads) == 1
    html_body = sent_payloads[0]["json"]["htmlContent"]
    assert "SkillBridge" in html_body
    m = re.search(r"token=([A-Za-z0-9_\-]+)", html_body)
    assert m is not None
    raw_token = m.group(1)

    # 3. Quota limit=1 blocks second Brevo email without claiming fake success
    from app.services.email_brevo import send_transactional_email
    with app.app_context():
        ok_q, code_q, _ = send_transactional_email("a@example.com", "A", "Sub", "<p>Hi</p>", db=mock_db)
    assert ok_q is False and code_q == "EMAIL_QUOTA_EXHAUSTED"

    # 4. Reset password updates hash, revokes active session, and rejects replay
    r_reset = c.post("/api/v1/auth/reset-password", json={
        "token": raw_token,
        "password": "NewPassword2",
    })
    assert r_reset.status_code == 200
    assert c.get("/api/v1/auth/me").status_code == 401

    r_replay = c.post("/api/v1/auth/reset-password", json={
        "token": raw_token,
        "password": "AnotherPassword3",
    })
    assert r_replay.status_code == 400

    # 5. Old password fails, new password succeeds
    assert c.post("/api/v1/auth/login", json={"email": "reset.user@example.com", "password": "OldPassword1"}).status_code == 401
    assert c.post("/api/v1/auth/login", json={"email": "reset.user@example.com", "password": "NewPassword2"}).status_code == 200
