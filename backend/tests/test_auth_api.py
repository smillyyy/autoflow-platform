from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from threading import Barrier
from typing import Annotated

import pytest
from alembic.config import Config
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import update

from alembic import command
from app.core.config import Settings, get_settings
from app.core.database import create_db_engine, create_session_factory, get_db
from app.core.rate_limit import auth_rate_limiter
from app.core.security import hash_opaque_token
from app.main import app
from app.modules.identity.dependencies import require_platform_owner
from app.modules.identity.models import AccountToken, RefreshSession, User, utc_now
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

    # Verification token must be single-use; resend endpoint notes pending dispatch.
    resend_resp = client.post(
        "/api/v1/auth/verify-email/request",
        json={"email": "owner@example.com"},
    )
    assert resend_resp.status_code == 200
    assert "pending" in resend_resp.json()["message"].lower()

    assert (
        client.post(
            "/api/v1/auth/verify-email",
            json={"token": verification_token},
        ).status_code
        == 400
    )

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

    rotated = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert rotated.status_code == 200
    rotated_data = rotated.json()
    assert rotated_data["refresh_token"] != tokens["refresh_token"]

    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {rotated_data['access_token']}"},
        json={"refresh_token": rotated_data["refresh_token"]},
    )
    assert logout_resp.status_code == 200

    after_logout = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated_data["refresh_token"]},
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

    assert (
        client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": old_refresh},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": new_refresh},
        ).status_code
        == 401
    )


def test_concurrent_refresh_requests_cannot_both_succeed(auth_client):
    client, session_factory, settings = auth_client
    _register_and_verify(
        client, session_factory, settings, email="concurrent-refresh@example.com"
    )

    refresh_token = client.post(
        "/api/v1/auth/login",
        json={
            "email": "concurrent-refresh@example.com",
            "password": "SecurePassword123!",
        },
    ).json()["refresh_token"]

    barrier = Barrier(2)

    def attempt_refresh():
        with TestClient(app) as local_client:
            barrier.wait(timeout=5)
            return local_client.post(
                "/api/v1/auth/refresh",
                json={"refresh_token": refresh_token},
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: attempt_refresh(), range(2)))

    statuses = sorted(resp.status_code for resp in responses)
    assert statuses == [200, 401]

    # Because the second concurrent request reused the claimed token, the family
    # is revoked and even the winner's replacement token can no longer be refreshed.
    winner_refresh = next(
        resp.json()["refresh_token"] for resp in responses if resp.status_code == 200
    )
    assert (
        client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": winner_refresh},
        ).status_code
        == 401
    )


def test_concurrent_verification_and_reset_tokens_are_strictly_single_use(
    auth_client,
):
    client, session_factory, settings = auth_client
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "concurrent-token@example.com",
            "full_name": "Concurrent Token",
            "password": "SecurePassword123!",
        },
    )
    with session_factory() as db:
        verify_token = request_email_verification(
            db, "concurrent-token@example.com", settings
        )
        assert verify_token is not None

    verify_barrier = Barrier(2)

    def attempt_verify():
        with TestClient(app) as local_client:
            verify_barrier.wait(timeout=5)
            return local_client.post(
                "/api/v1/auth/verify-email",
                json={"token": verify_token},
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        verify_statuses = sorted(pool.map(lambda _: attempt_verify(), range(2)))
    assert verify_statuses == [200, 400]

    with session_factory() as db:
        reset_token = request_password_reset(
            db, "concurrent-token@example.com", settings
        )
        assert reset_token is not None

    reset_barrier = Barrier(2)

    def attempt_reset():
        with TestClient(app) as local_client:
            reset_barrier.wait(timeout=5)
            return local_client.post(
                "/api/v1/auth/password-reset/confirm",
                json={"token": reset_token, "new_password": "UpdatedPassword123!"},
            ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        reset_statuses = sorted(pool.map(lambda _: attempt_reset(), range(2)))
    assert reset_statuses == [200, 400]


def test_expired_refresh_verification_and_reset_tokens_rejected(auth_client):
    client, session_factory, settings = auth_client

    client.post(
        "/api/v1/auth/register",
        json={
            "email": "expired@example.com",
            "full_name": "Expired Tester",
            "password": "SecurePassword123!",
        },
    )
    with session_factory() as db:
        expired_verify = request_email_verification(db, "expired@example.com", settings)
        assert expired_verify is not None
        db.execute(
            update(AccountToken)
            .where(AccountToken.token_hash == hash_opaque_token(expired_verify))
            .values(expires_at=utc_now() - timedelta(minutes=1))
        )
        db.commit()

    assert (
        client.post(
            "/api/v1/auth/verify-email",
            json={"token": expired_verify},
        ).status_code
        == 400
    )

    # Issue fresh verification token and activate user
    with session_factory() as db:
        fresh_verify = request_email_verification(db, "expired@example.com", settings)
        assert fresh_verify is not None
    assert (
        client.post(
            "/api/v1/auth/verify-email",
            json={"token": fresh_verify},
        ).status_code
        == 200
    )

    login_data = client.post(
        "/api/v1/auth/login",
        json={"email": "expired@example.com", "password": "SecurePassword123!"},
    ).json()
    refresh_token = login_data["refresh_token"]

    with session_factory() as db:
        db.execute(
            update(RefreshSession)
            .where(RefreshSession.token_hash == hash_opaque_token(refresh_token))
            .values(expires_at=utc_now() - timedelta(minutes=1))
        )
        db.commit()

    assert (
        client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        ).status_code
        == 401
    )

    with session_factory() as db:
        expired_reset = request_password_reset(db, "expired@example.com", settings)
        assert expired_reset is not None
        db.execute(
            update(AccountToken)
            .where(AccountToken.token_hash == hash_opaque_token(expired_reset))
            .values(expires_at=utc_now() - timedelta(minutes=1))
        )
        db.commit()

    assert (
        client.post(
            "/api/v1/auth/password-reset/confirm",
            json={"token": expired_reset, "new_password": "NewPassword123!"},
        ).status_code
        == 400
    )


def test_inactive_user_me_and_malformed_auth_headers(auth_client):
    client, session_factory, settings = auth_client
    _register_and_verify(
        client, session_factory, settings, email="me-check@example.com"
    )

    login_data = client.post(
        "/api/v1/auth/login",
        json={"email": "me-check@example.com", "password": "SecurePassword123!"},
    ).json()
    access_token = login_data["access_token"]

    # Missing / malformed Authorization headers
    for headers in [
        {},
        {"Authorization": "Basic dXNlcjpwYXNz"},
        {"Authorization": "Bearer"},
        {"Authorization": "Bearer not-a-jwt"},
    ]:
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
        assert (
            client.post(
                "/api/v1/auth/logout",
                headers=headers,
                json={"refresh_token": login_data["refresh_token"]},
            ).status_code
            == 401
        )

    # Deactivated user must immediately fail /me even with an unexpired JWT
    with session_factory() as db:
        user = get_user_by_email(db, "me-check@example.com")
        assert user is not None
        user.is_active = False
        db.commit()

    assert (
        client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_token}"},
        ).status_code
        == 401
    )


def test_cross_user_logout_cannot_revoke_another_users_session(auth_client):
    client, session_factory, settings = auth_client
    _register_and_verify(client, session_factory, settings, email="alice@example.com")
    _register_and_verify(client, session_factory, settings, email="bob@example.com")

    alice_tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "SecurePassword123!"},
    ).json()
    bob_tokens = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "SecurePassword123!"},
    ).json()

    # Bob tries to log out Alice's refresh token
    bob_logout = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {bob_tokens['access_token']}"},
        json={"refresh_token": alice_tokens["refresh_token"]},
    )
    assert bob_logout.status_code == 200

    # Alice's refresh session must remain unaffected
    alice_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": alice_tokens["refresh_token"]},
    )
    assert alice_refresh.status_code == 200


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
    assert "pending" in req_existing.json()["message"].lower()

    with session_factory() as db:
        reset_token = request_password_reset(db, "reset@example.com", settings)
        assert reset_token is not None

    confirm_resp = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "BrandNewPassword123!"},
    )
    assert confirm_resp.status_code == 200

    assert (
        client.post(
            "/api/v1/auth/password-reset/confirm",
            json={"token": reset_token, "new_password": "AnotherPassword123!"},
        ).status_code
        == 400
    )

    assert (
        client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": login_data["refresh_token"]},
        ).status_code
        == 401
    )

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "BrandNewPassword123!"},
    )
    assert new_login.status_code == 200


@pytest.mark.parametrize(
    ("endpoint", "payload_fn", "expected_status"),
    [
        (
            "/api/v1/auth/login",
            lambda i: {"email": f"rl-login-{i}@example.com", "password": "Wrong!"},
            401,
        ),
        (
            "/api/v1/auth/register",
            lambda i: {
                "email": f"rl-reg-{i}@example.com",
                "full_name": "Rate User",
                "password": "SecurePassword123!",
            },
            201,
        ),
        (
            "/api/v1/auth/verify-email/request",
            lambda i: {"email": f"rl-ver-{i}@example.com"},
            200,
        ),
        (
            "/api/v1/auth/refresh",
            lambda i: {"refresh_token": f"invalid-refresh-token-{i}-000000"},
            401,
        ),
        (
            "/api/v1/auth/password-reset/request",
            lambda i: {"email": f"rl-reset-{i}@example.com"},
            200,
        ),
    ],
)
def test_auth_endpoints_enforce_rate_limits(
    auth_client, endpoint, payload_fn, expected_status
):
    client, _, _ = auth_client

    for idx in range(5):
        resp = client.post(endpoint, json=payload_fn(idx))
        assert resp.status_code == expected_status

    throttled = client.post(endpoint, json=payload_fn(99))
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
