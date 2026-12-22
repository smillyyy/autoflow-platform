from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import create_db_engine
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


def test_readiness_check_reports_database(monkeypatch):
    monkeypatch.setattr("app.main.get_engine", lambda: create_db_engine("sqlite://"))

    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "available"}


def test_readiness_check_fails_when_database_is_unavailable(monkeypatch):
    def unavailable_engine():
        raise SQLAlchemyError("Database unavailable")

    monkeypatch.setattr("app.main.get_engine", unavailable_engine)

    response = client.get("/readyz")

    assert response.status_code == 503
    assert response.json()["detail"] == {
        "status": "not_ready",
        "dependency": "database",
    }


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
