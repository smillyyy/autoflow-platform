import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.core.security import MIN_PASSWORD_LENGTH

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(value: str) -> str:
    """Validate and normalize an email address."""
    normalized = value.strip().lower()
    if len(normalized) > 320 or not _EMAIL_PATTERN.match(normalized):
        raise ValueError("Invalid email address.")
    return normalized


NormalizedEmail = Annotated[str, AfterValidator(_normalize_email)]


class UserRegisterRequest(BaseModel):
    """Payload for registering a new user account."""

    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)


class UserLoginRequest(BaseModel):
    """Payload for authenticating an existing user."""

    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(BaseModel):
    """Payload for rotating a refresh token."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(min_length=16, max_length=256)


class LogoutRequest(BaseModel):
    """Payload for revoking an active refresh session on logout."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(min_length=16, max_length=256)


class EmailVerificationConfirmRequest(BaseModel):
    """Payload for confirming a single-use email verification token."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=16, max_length=256)


class EmailVerificationResendRequest(BaseModel):
    """Payload for requesting a new email verification token."""

    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail


class PasswordResetRequest(BaseModel):
    """Payload for requesting a single-use password reset token."""

    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail


class PasswordResetConfirmRequest(BaseModel):
    """Payload for completing a password reset."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)


class UserResponse(BaseModel):
    """Public representation of a user account (never includes password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    is_platform_owner: bool
    is_active: bool
    is_verified: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Authentication response with short-lived access token and refresh token."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class MessageResponse(BaseModel):
    """Generic status message response."""

    message: str
