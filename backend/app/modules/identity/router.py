from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.rate_limit import (
    RateLimiter,
    RateLimiterBackendError,
    RateLimitExceededError,
    get_rate_limiter,
    resolve_client_ip,
)
from app.modules.identity.dependencies import get_current_user
from app.modules.identity.models import User
from app.modules.identity.schemas import (
    EmailVerificationConfirmRequest,
    EmailVerificationResendRequest,
    LogoutRequest,
    MessageResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.modules.identity.service import (
    EmailAlreadyRegisteredError,
    InvalidAccountTokenError,
    InvalidCredentialsError,
    InvalidSessionError,
    UnverifiedEmailError,
    authenticate_user,
    confirm_password_reset,
    create_auth_session,
    logout_refresh_session,
    register_user,
    request_email_verification,
    request_password_reset,
    rotate_refresh_session,
    verify_email_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _enforce_rate_limit(
    *,
    request: Request,
    scope: str,
    identifier: str | None,
    settings: Settings,
    limiter: RateLimiter,
) -> None:
    """Enforce IP and identifier sliding-window rate limits."""
    client_ip = resolve_client_ip(request, settings)
    keys = [f"{scope}:ip:{client_ip}"]
    if identifier:
        keys.append(f"{scope}:id:{identifier.strip().lower()}")

    try:
        for key in keys:
            limiter.check(
                key,
                limit=settings.auth_rate_limit_max_attempts,
                window_seconds=settings.auth_rate_limit_window_seconds,
            )
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(exc.retry_after)},
        ) from exc
    except RateLimiterBackendError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: Request,
    payload: UserRegisterRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> UserResponse:
    """Register a new unverified user account."""
    _enforce_rate_limit(
        request=request,
        scope="register",
        identifier=payload.email,
        settings=settings,
        limiter=get_rate_limiter(settings),
    )
    try:
        user, _verification_token = register_user(db, payload, settings)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return UserResponse.model_validate(user)


@router.post("/verify-email/request", response_model=MessageResponse)
def resend_verification(
    request: Request,
    payload: EmailVerificationResendRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> MessageResponse:
    """Create a verification token if eligible; automated email dispatch is pending."""
    _enforce_rate_limit(
        request=request,
        scope="verify_request",
        identifier=payload.email,
        settings=settings,
        limiter=get_rate_limiter(settings),
    )
    request_email_verification(db, payload.email, settings)
    return MessageResponse(
        message=(
            "If the account is eligible, a verification token was recorded. "
            "Automated email dispatch is pending and not enabled in this build."
        )
    )


@router.post("/verify-email", response_model=UserResponse)
def confirm_email_verification(
    payload: EmailVerificationConfirmRequest,
    db: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    """Verify a user's email address with a single-use verification token."""
    try:
        user = verify_email_token(db, payload.token)
    except InvalidAccountTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    payload: UserLoginRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenResponse:
    """Authenticate credentials and issue an access + refresh token pair."""
    _enforce_rate_limit(
        request=request,
        scope="login",
        identifier=payload.email,
        settings=settings,
        limiter=get_rate_limiter(settings),
    )
    try:
        user = authenticate_user(db, payload.email, payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except UnverifiedEmailError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    access_token, refresh_token, _session = create_auth_session(
        db,
        user=user,
        settings=settings,
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_session(
    request: Request,
    payload: RefreshTokenRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenResponse:
    """Rotate a refresh token and issue a fresh access + refresh token pair."""
    _enforce_rate_limit(
        request=request,
        scope="refresh",
        identifier=None,
        settings=settings,
        limiter=get_rate_limiter(settings),
    )
    try:
        user, access_token, new_refresh_token = rotate_refresh_session(
            db,
            raw_refresh_token=payload.refresh_token,
            settings=settings,
        )
    except InvalidSessionError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    payload: LogoutRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    """Revoke the server-side refresh session for the authenticated user."""
    logout_refresh_session(
        db,
        user_id=current_user.id,
        raw_refresh_token=payload.refresh_token,
    )
    return MessageResponse(message="Session revoked successfully.")


@router.post("/password-reset/request", response_model=MessageResponse)
def initiate_password_reset(
    request: Request,
    payload: PasswordResetRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> MessageResponse:
    """Issue a password reset token if eligible; email dispatch is pending."""
    _enforce_rate_limit(
        request=request,
        scope="password_reset",
        identifier=payload.email,
        settings=settings,
        limiter=get_rate_limiter(settings),
    )
    request_password_reset(db, payload.email, settings)
    return MessageResponse(
        message=(
            "If the account is eligible, a password reset token was recorded. "
            "Automated email dispatch is pending and not enabled in this build."
        )
    )


@router.post("/password-reset/confirm", response_model=MessageResponse)
def complete_password_reset(
    payload: PasswordResetConfirmRequest,
    db: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    """Confirm password reset and revoke all active sessions."""
    try:
        confirm_password_reset(
            db,
            raw_token=payload.token,
            new_password=payload.new_password,
        )
    except InvalidAccountTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    return MessageResponse(message="Password updated and active sessions revoked.")


@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    """Return the currently authenticated user's profile."""
    return UserResponse.model_validate(current_user)
