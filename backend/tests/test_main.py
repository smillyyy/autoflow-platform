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


def test_readiness_check_reports_database(monkeypatch):
    monkeypatch.setattr("app.main.check_database", lambda: True)

    response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "available"}


def test_readiness_check_fails_when_database_is_unavailable(monkeypatch):
    monkeypatch.setattr("app.main.check_database", lambda: False)

    response = client.get("/readyz")

    assert response.status_code == 503
    assert response.json()["detail"] == {
        "status": "not_ready",
        "dependency": "database",
    }
