def test_health_live(client):
    resp = client.get("/api/v1/health/live")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["data"]["status"] == "alive"
    assert "meta" in body


def test_health_ready_fails_when_db_unconfigured(unconfigured_app):
    c = unconfigured_app.test_client()
    resp = c.get("/api/v1/health/ready")
    assert resp.status_code == 503
    body = resp.get_json()
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "MONGODB_URI is not configured" in body["error"]["details"]["database"]
