from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)


def test_password_hashing_and_verification():
    password_hash = hash_password("a-strong-password-123")
    assert password_hash != "a-strong-password-123"
    assert verify_password("a-strong-password-123", password_hash)
    assert not verify_password("wrong-password", password_hash)


def test_password_hashing_rejects_short_password():
    with pytest.raises(ValueError):
        hash_password("short")


def test_opaque_tokens_are_random_and_only_hashes_are_stored():
    first = generate_opaque_token()
    second = generate_opaque_token()
    assert first != second
    assert hash_opaque_token(first) != first
    assert len(hash_opaque_token(first)) == 64


def test_access_token_has_strict_claims():
    token = create_access_token("user-123", "token-123")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert payload["typ"] == "access"
    assert payload["jti"] == "token-123"


def test_access_token_rejects_wrong_type():
    settings = get_settings()
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": "user-123",
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "iat": now,
            "exp": now + timedelta(minutes=10),
            "typ": "refresh",
        },
        settings.jwt_secret_key.get_secret_value(),
        algorithm="HS256",
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)
