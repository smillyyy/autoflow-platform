from pathlib import Path
from typing import Annotated

import pytest
from alembic.config import Config
from fastapi import Depends
from fastapi.testclient import TestClient

from alembic import command
from app.core.config import Settings, get_settings
from app.core.database import create_db_engine, create_session_factory, get_db
from app.core.rate_limit import auth_rate_limiter
from app.main import app
from app.modules.identity.dependencies import require_platform_owner
from app.modules.identity.models import User
from app.modules.identity.service import (
    get_user_by_email,
    request_email_verification,
    request_password_reset,
)


@pytest.fixture()
def auth_client(tmp_path: Path):
    auth_rate_limiter.reset()
    db_file = tmp_path / "test_autoflow.db"
    db_url = f"sqlite:///{db_file}"

    alembic_cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(db_url)
    session_factory = create_session_factory(engine)
    test_settings = Settings(
        app_env="test",
        database_url=db_url,
        jwt_secret_key="test-jwt-secret-key-at-least-32-characters",
        auth_rate_limit_max_attempts=5,
        auth_rate_limit_window_seconds=60,
    )

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    try:
        with TestClient(app) as client:
            yield client, session_factory, test_settings
    finally:
        app.dependency_overrides.clear()
        auth_rate_limiter.reset()
        engine.dispose()


def _register_and_verify(
    client: TestClient,
    session_factory,
    settings: Settings,
    *,
    email: str,
    full_name: str = "Test User",
    password: str = "SecurePassword123!",
) -> dict:
    register_resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )
    assert register_resp.status_code == 201

    with session_factory() as db:
        token = request_email_verification(db, email, settings)
        assert token is not None

    verify_resp = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verify_resp.status_code == 200
    assert verify_resp.json()["is_verified"] is True
    return verify_resp.json()


def test_register_requires_verification_then_login_refresh_and_logout(auth_client):
    client, session_factory, settings = auth_client

    register_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "  Owner@Example.com ",
            "full_name": "Test Owner",
            "password": "SecurePassword123!",
        },
    )
    assert register_resp.status_code == 201
    registered = register_resp.json()
    assert registered["email"] == "owner@example.com"
    assert registered["is_platform_owner"] is False
    assert registered["is_verified"] is False
    assert "hashed_password" not in registered

    unverified_login = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "SecurePassword123!"},
    )
    assert unverified_login.status_code == 403

    with session_factory() as db:
        verification_token = request_email_verification(
            db, "owner@example.com", settings
        )
        assert verification_token is not None

    verify_resp = client.post(
        "/api/v1/auth/verify-email",
        json={"token": verification_token},
    )
    assert verify_resp.status_code == 200
    assert verify_resp.json()["is_verified"] is True

    # Verification token must be single-use.
    reuse_verify = client.post(
        "/api/v1/auth/verify-email",
        json={"token": verification_token},
    )
    assert reuse_verify.status_code == 400

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "SecurePassword123!"},
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    assert tokens["token_type"] == "bearer"
    assert tokens["expires_in"] == 600

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == registered["id"]

    # Rotate refresh token
    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    rotated = refresh_resp.json()
    assert rotated["refresh_token"] != tokens["refresh_token"]

    # Logout revokes the active refresh session family
    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {rotated['access_token']}"},
        json={"refresh_token": rotated["refresh_token"]},
    )
    assert logout_resp.status_code == 200

    after_logout = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated["refresh_token"]},
    )
    assert after_logout.status_code == 401


def test_refresh_token_reuse_revokes_entire_family(auth_client):
    client, session_factory, settings = auth_client
    _register_and_verify(client, session_factory, settings, email="reuse@example.com")

    login_data = client.post(
        "/api/v1/auth/login",
        json={"email": "reuse@example.com", "password": "SecurePassword123!"},
    ).json()
    old_refresh = login_data["refresh_token"]

    rotated = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh},
    ).json()
    new_refresh = rotated["refresh_token"]

    # Replaying old_refresh must fail AND revoke the family including new_refresh
    replay_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh},
    )
    assert replay_resp.status_code == 401

    compromised_family_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_refresh},
    )
    assert compromised_family_resp.status_code == 401


def test_public_registration_rejects_privileged_fields_and_duplicates(auth_client):
    client, _, _ = auth_client

    privileged = client.post(
        "/api/v1/auth/register",
        json={
            "email": "attacker@example.com",
            "full_name": "Attacker",
            "password": "SecurePassword123!",
            "is_platform_owner": True,
        },
    )
    assert privileged.status_code == 422

    payload = {
        "email": "dup@example.com",
        "full_name": "First User",
        "password": "SecurePassword123!",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_generic_login_errors_for_invalid_and_inactive_accounts(auth_client):
    client, session_factory, settings = auth_client
    _register_and_verify(
        client, session_factory, settings, email="inactive@example.com"
    )

    missing_user = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "WrongPassword!"},
    )
    wrong_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": "WrongPassword!"},
    )
    assert missing_user.status_code == 401
    assert wrong_pw.status_code == 401
    assert missing_user.json()["detail"] == wrong_pw.json()["detail"]

    with session_factory() as db:
        user = get_user_by_email(db, "inactive@example.com")
        assert user is not None
        user.is_active = False
        db.commit()

    inactive_login = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": "SecurePassword123!"},
    )
    assert inactive_login.status_code == 401
    assert inactive_login.json()["detail"] == wrong_pw.json()["detail"]


def test_password_reset_flow_and_session_revocation(auth_client):
    client, session_factory, settings = auth_client
    _register_and_verify(client, session_factory, settings, email="reset@example.com")

    login_data = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "SecurePassword123!"},
    ).json()

    # Request endpoint returns generic response for both existing and unknown emails
    req_existing = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "reset@example.com"},
    )
    req_unknown = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "nobody@example.com"},
    )
    assert req_existing.status_code == 200
    assert req_unknown.status_code == 200
    assert req_existing.json() == req_unknown.json()

    with session_factory() as db:
        reset_token = request_password_reset(db, "reset@example.com", settings)
        assert reset_token is not None

    confirm_resp = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "BrandNewPassword123!"},
    )
    assert confirm_resp.status_code == 200

    # Reset token cannot be reused
    assert (
        client.post(
            "/api/v1/auth/password-reset/confirm",
            json={"token": reset_token, "new_password": "AnotherPassword123!"},
        ).status_code
        == 400
    )

    # Prior refresh session must be revoked after password reset
    assert (
        client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": login_data["refresh_token"]},
        ).status_code
        == 401
    )

    # New password works
    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "BrandNewPassword123!"},
    )
    assert new_login.status_code == 200


def test_login_rate_limiting(auth_client):
    client, _, _ = auth_client

    for _ in range(5):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit@example.com", "password": "WrongPassword!"},
        )
        assert resp.status_code == 401

    throttled = client.post(
        "/api/v1/auth/login",
        json={"email": "ratelimit@example.com", "password": "WrongPassword!"},
    )
    assert throttled.status_code == 429
    assert "Retry-After" in throttled.headers


def test_platform_owner_guard_dependency(auth_client):
    client, session_factory, settings = auth_client
    _register_and_verify(client, session_factory, settings, email="member@example.com")

    @app.get("/_test/platform-owner-only")
    def platform_owner_route(
        current_user: Annotated[User, Depends(require_platform_owner)],
    ):
        return {"id": current_user.id}

    try:
        token = client.post(
            "/api/v1/auth/login",
            json={"email": "member@example.com", "password": "SecurePassword123!"},
        ).json()["access_token"]

        forbidden = client.get(
            "/_test/platform-owner-only",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert forbidden.status_code == 403

        with session_factory() as db:
            user = get_user_by_email(db, "member@example.com")
            assert user is not None
            user.is_platform_owner = True
            db.commit()

        allowed = client.get(
            "/_test/platform-owner-only",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert allowed.status_code == 200
    finally:
        app.router.routes = [
            route
            for route in app.router.routes
            if getattr(route, "path", "") != "/_test/platform-owner-only"
        ]
