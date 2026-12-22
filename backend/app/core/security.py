import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from pydantic import BaseModel

from app.core.config import Settings

MIN_PASSWORD_LENGTH = 12
_password_hasher = PasswordHasher()


class TokenError(Exception):
    """Raised when an access token cannot be decoded or validated."""


class TokenPayload(BaseModel):
    """Validated claims extracted from a JWT access token."""

    sub: str
    is_platform_owner: bool
    typ: str
    iss: str
    aud: str
    exp: int
    iat: int
    jti: str


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must contain at least {MIN_PASSWORD_LENGTH} characters"
        )
    return _password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored Argon2 hash."""
    try:
        return _password_hasher.verify(hashed_password, plain_password)
    except (VerificationError, InvalidHashError):
        return False


def generate_opaque_token() -> str:
    """Generate a high-entropy opaque token for refresh or single-use flows."""
    return secrets.token_urlsafe(48)


def hash_opaque_token(token: str) -> str:
    """Hash an opaque token with SHA-256 before database storage."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(
    *,
    subject: str,
    is_platform_owner: bool,
    settings: Settings,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a short-lived signed JWT access token."""
    now = datetime.now(UTC)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {
        "sub": subject,
        "is_platform_owner": is_platform_owner,
        "typ": "access",
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": uuid4().hex,
    }
    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str, settings: Settings) -> TokenPayload:
    """Decode and strictly validate a signed JWT access token."""
    try:
        raw_payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            issuer=settings.jwt_issuer,
            audience=settings.jwt_audience,
            options={
                "require": [
                    "sub",
                    "is_platform_owner",
                    "typ",
                    "iss",
                    "aud",
                    "exp",
                    "iat",
                    "jti",
                ]
            },
        )
        payload = TokenPayload.model_validate(raw_payload)
    except (jwt.PyJWTError, ValueError) as exc:
        raise TokenError("Invalid or expired authentication token.") from exc

    if payload.typ != "access":
        raise TokenError("Invalid token type.")
    return payload
