from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "autoflow-api",
    }


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "Welcome to Autoflow Platform API"
    assert response.json()["docs"] == "/docs"


def test_system_capabilities_endpoint():
    response = client.get("/api/v1/system/capabilities")

    assert response.status_code == 200
    payload = response.json()
    assert payload["app_name"] == "Autoflow"
    assert payload["auth_email_dispatch"] == "pending"
    assert set(payload["features"].keys()) == {
        "scheduler_enabled",
        "email_notifications_enabled",
        "remote_access_mode",
        "ai_copilot_enabled",
    }
    assert "jwt_secret_key" not in str(payload).lower()
