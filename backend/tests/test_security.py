from datetime import timedelta

import jwt
import pytest

from app.core.config import Settings
from app.core.security import (
    TokenError,
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verify():
    hashed = hash_password("StrongPassword123!")

    assert hashed != "StrongPassword123!"
    assert hashed.startswith("$argon2")
    assert verify_password("StrongPassword123!", hashed) is True
    assert verify_password("WrongPassword123!", hashed) is False
    assert verify_password("StrongPassword123!", "not-a-valid-hash") is False


def test_opaque_token_generation_and_hashing():
    raw_a = generate_opaque_token()
    raw_b = generate_opaque_token()

    assert raw_a != raw_b
    assert len(raw_a) >= 48
    assert hash_opaque_token(raw_a) == hash_opaque_token(raw_a)
    assert hash_opaque_token(raw_a) != raw_a
    assert len(hash_opaque_token(raw_a)) == 64


def test_jwt_create_and_strict_decode():
    settings = Settings(
        app_env="test",
        jwt_secret_key="test-secret-key-with-sufficient-length-32chars",
    )
    token = create_access_token(
        subject="user-123",
        is_platform_owner=False,
        settings=settings,
    )

    payload = decode_access_token(token, settings)
    assert payload.sub == "user-123"
    assert payload.is_platform_owner is False
    assert payload.typ == "access"
    assert payload.iss == settings.jwt_issuer
    assert payload.aud == settings.jwt_audience


def test_jwt_rejects_expired_tampered_and_wrong_claims():
    settings = Settings(
        app_env="test",
        jwt_secret_key="test-secret-key-with-sufficient-length-32chars",
    )
    expired = create_access_token(
        subject="user-123",
        is_platform_owner=False,
        settings=settings,
        expires_delta=timedelta(minutes=-5),
    )
    with pytest.raises(TokenError):
        decode_access_token(expired, settings)

    wrong_audience = Settings(
        app_env="test",
        jwt_secret_key=settings.jwt_secret_key,
        jwt_audience="other-audience",
    )
    token_other_aud = create_access_token(
        subject="user-123",
        is_platform_owner=False,
        settings=wrong_audience,
    )
    with pytest.raises(TokenError):
        decode_access_token(token_other_aud, settings)

    wrong_typ = jwt.encode(
        {
            "sub": "user-123",
            "is_platform_owner": False,
            "typ": "refresh",
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "iat": 1700000000,
            "exp": 9999999999,
            "jti": "abc",
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(TokenError):
        decode_access_token(wrong_typ, settings)


def test_production_settings_reject_default_secret():
    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(app_env="production")

    prod_settings = Settings(
        app_env="production",
        jwt_secret_key="a-very-strong-production-secret-key-over-32-chars",
    )
    assert prod_settings.app_env == "production"
