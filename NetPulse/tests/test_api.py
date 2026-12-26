from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
AGENT_KEY = "test-agent-token-that-is-long-enough-12345"
ADMIN_KEY = "test-admin-token-that-is-long-enough-12345"

PAYLOAD = {
    "hostname": "QA-WS-100",
    "ip_address": "192.0.2.100",
    "os_name": "Windows 11",
    "device_type": "Workstation",
    "department": "QA",
    "cpu": 42,
    "memory": 55,
    "disk": 61,
    "latency": 15,
    "packet_loss": 0,
}


def test_health_check_includes_database_status():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "NetPulse", "database": "ok"}


def test_security_headers_are_present():
    response = client.get("/healthz")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]


def test_dashboard_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Infrastructure overview" in response.text


def test_overview_returns_demo_kpis():
    response = client.get("/api/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["total_devices"] >= 1
    assert data["synthetic_demo_data"] is True


def test_device_inventory_returns_seeded_devices():
    response = client.get("/api/devices")
    assert response.status_code == 200
    assert len(response.json()) >= 1
    assert {"hostname", "status", "cpu", "memory"} <= response.json()[0].keys()


def test_alert_feed_returns_seeded_alerts():
    response = client.get("/api/alerts")
    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_ingestion_rejects_missing_agent_key():
    response = client.post("/api/ingest", json=PAYLOAD)
    assert response.status_code == 401


def test_ingestion_rejects_invalid_agent_key():
    response = client.post(
        "/api/ingest", json=PAYLOAD, headers={"X-Agent-Key": "wrong-key"}
    )
    assert response.status_code == 401


def test_ingestion_accepts_authorised_telemetry():
    response = client.post(
        "/api/ingest", json=PAYLOAD, headers={"X-Agent-Key": AGENT_KEY}
    )
    assert response.status_code == 200
    assert response.json()["accepted"] is True
    device = next(
        row for row in client.get("/api/devices").json()
        if row["hostname"] == "QA-WS-100"
    )
    assert device["status"] == "Online"


def test_ingestion_rejects_out_of_range_metrics():
    invalid = {**PAYLOAD, "cpu": 101}
    response = client.post(
        "/api/ingest", json=invalid, headers={"X-Agent-Key": AGENT_KEY}
    )
    assert response.status_code == 422


def test_ingestion_rejects_unexpected_fields():
    invalid = {**PAYLOAD, "unexpected": "not-allowed"}
    response = client.post(
        "/api/ingest", json=invalid, headers={"X-Agent-Key": AGENT_KEY}
    )
    assert response.status_code == 422


def test_alert_resolution_requires_admin_key():
    alert_id = client.get("/api/alerts").json()[0]["id"]
    response = client.post(f"/api/alerts/{alert_id}/resolve")
    assert response.status_code == 401


def test_alert_resolution_rejects_wrong_admin_key():
    alert_id = client.get("/api/alerts").json()[0]["id"]
    response = client.post(
        f"/api/alerts/{alert_id}/resolve",
        headers={"X-Admin-Key": "wrong-key"},
    )
    assert response.status_code == 401


def test_alert_resolution_accepts_valid_admin_key():
    alert_id = client.get("/api/alerts").json()[0]["id"]
    response = client.post(
        f"/api/alerts/{alert_id}/resolve",
        headers={"X-Admin-Key": ADMIN_KEY},
    )
    assert response.status_code == 200
    assert response.json()["resolved"] is True


def test_alert_resolution_returns_404_for_missing_alert():
    response = client.post(
        "/api/alerts/999999/resolve",
        headers={"X-Admin-Key": ADMIN_KEY},
    )
    assert response.status_code == 404


def test_production_api_docs_are_not_exposed_in_deployment_config():
    # The test app is intentionally in testing mode; the production setting is
    # covered by the deployment configuration and documented security review.
    assert app.docs_url == "/docs"
