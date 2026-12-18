from datetime import timedelta
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_opaque_token,
    hash_password,
    verify_password,
)
from app.modules.identity.models import (
    AccountToken,
    AccountTokenPurpose,
    RefreshSession,
    User,
    ensure_utc,
    utc_now,
)
from app.modules.identity.schemas import UserRegisterRequest


class EmailAlreadyRegisteredError(Exception):
    """Raised when attempting to register with an email already in use."""


class InvalidCredentialsError(Exception):
    """Raised when email or password authentication fails."""


class UnverifiedEmailError(Exception):
    """Raised when a user attempts to log in before verifying their email."""


class InvalidSessionError(Exception):
    """Raised when a refresh token is missing, expired, or revoked."""


class InvalidAccountTokenError(Exception):
    """Raised when a verification or password reset token is invalid or expired."""


def get_user_by_email(db: Session, email: str) -> User | None:
    """Fetch a user by normalized lowercase email."""
    stmt = select(User).where(User.email == email.strip().lower())
    return db.scalar(stmt)


def get_user_by_id(db: Session, user_id: str) -> User | None:
    """Fetch a user by primary key identifier."""
    stmt = select(User).where(User.id == user_id)
    return db.scalar(stmt)


def _create_account_token(
    db: Session,
    *,
    user_id: str,
    purpose: AccountTokenPurpose,
    ttl_minutes: int,
) -> str:
    """Invalidate prior unused tokens for a purpose and issue a new hashed token."""
    now = utc_now()
    db.execute(
        update(AccountToken)
        .where(
            AccountToken.user_id == user_id,
            AccountToken.purpose == purpose.value,
            AccountToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    raw_token = generate_opaque_token()
    record = AccountToken(
        user_id=user_id,
        purpose=purpose.value,
        token_hash=hash_opaque_token(raw_token),
        expires_at=now + timedelta(minutes=ttl_minutes),
    )
    db.add(record)
    return raw_token


def register_user(
    db: Session,
    payload: UserRegisterRequest,
    settings: Settings,
) -> tuple[User, str]:
    """Create a new unverified user and return the user plus verification token."""
    existing = get_user_by_email(db, payload.email)
    if existing is not None:
        raise EmailAlreadyRegisteredError("Registration could not be completed.")

    user = User(
        email=payload.email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_platform_owner=False,
        is_active=True,
        is_verified=False,
    )
    db.add(user)
    db.flush()

    verification_token = _create_account_token(
        db,
        user_id=user.id,
        purpose=AccountTokenPurpose.EMAIL_VERIFICATION,
        ttl_minutes=settings.email_verification_expire_minutes,
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise EmailAlreadyRegisteredError(
            "Registration could not be completed."
        ) from exc
    db.refresh(user)
    return user, verification_token


def request_email_verification(
    db: Session,
    email: str,
    settings: Settings,
) -> str | None:
    """Issue a new email verification token if an unverified active account exists."""
    user = get_user_by_email(db, email)
    if user is None or not user.is_active or user.is_verified:
        return None
    raw_token = _create_account_token(
        db,
        user_id=user.id,
        purpose=AccountTokenPurpose.EMAIL_VERIFICATION,
        ttl_minutes=settings.email_verification_expire_minutes,
    )
    db.commit()
    return raw_token


def verify_email_token(db: Session, raw_token: str) -> User:
    """Atomically consume a single-use verification token and activate the account."""
    now = utc_now()
    token_hash = hash_opaque_token(raw_token)
    claim_result = db.execute(
        update(AccountToken)
        .where(
            AccountToken.token_hash == token_hash,
            AccountToken.purpose == AccountTokenPurpose.EMAIL_VERIFICATION.value,
            AccountToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    if claim_result.rowcount != 1:
        db.rollback()
        raise InvalidAccountTokenError("Invalid or expired verification token.")

    token_record = db.scalar(
        select(AccountToken).where(AccountToken.token_hash == token_hash)
    )
    if token_record is None or ensure_utc(token_record.expires_at) <= now:
        db.commit()
        raise InvalidAccountTokenError("Invalid or expired verification token.")

    user = get_user_by_id(db, token_record.user_id)
    if user is None or not user.is_active:
        db.rollback()
        raise InvalidAccountTokenError("Invalid or expired verification token.")

    user.is_verified = True
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Verify credentials and account state with generic errors on failure."""
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        raise InvalidCredentialsError("Invalid email or password.")
    if not user.is_active:
        raise InvalidCredentialsError("Invalid email or password.")
    if not user.is_verified:
        raise UnverifiedEmailError("Email verification is required before login.")
    return user


def create_auth_session(
    db: Session,
    *,
    user: User,
    settings: Settings,
    family_id: str | None = None,
) -> tuple[str, str, RefreshSession]:
    """Create a short-lived access token and persisted hashed refresh session."""
    now = utc_now()
    raw_refresh = generate_opaque_token()
    session_record = RefreshSession(
        user_id=user.id,
        family_id=family_id or str(uuid4()),
        token_hash=hash_opaque_token(raw_refresh),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(session_record)
    db.commit()
    db.refresh(session_record)

    access_token = create_access_token(
        subject=user.id,
        is_platform_owner=user.is_platform_owner,
        settings=settings,
    )
    return access_token, raw_refresh, session_record


def revoke_session_family(db: Session, family_id: str) -> None:
    """Revoke every refresh session belonging to a compromised token family."""
    now = utc_now()
    db.execute(
        update(RefreshSession)
        .where(
            RefreshSession.family_id == family_id,
            RefreshSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    db.commit()


def revoke_all_user_sessions(db: Session, user_id: str) -> None:
    """Revoke all active refresh sessions for a user."""
    now = utc_now()
    db.execute(
        update(RefreshSession)
        .where(
            RefreshSession.user_id == user_id,
            RefreshSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


def rotate_refresh_session(
    db: Session,
    *,
    raw_refresh_token: str,
    settings: Settings,
) -> tuple[User, str, str]:
    """Atomically rotate a refresh token and revoke the entire family on reuse."""
    now = utc_now()
    token_hash = hash_opaque_token(raw_refresh_token)
    replacement_id = str(uuid4())

    # Atomic conditional claim stops concurrent requests rotating the same token.
    claim_result = db.execute(
        update(RefreshSession)
        .where(
            RefreshSession.token_hash == token_hash,
            RefreshSession.revoked_at.is_(None),
        )
        .values(revoked_at=now, replaced_by_id=replacement_id)
    )

    existing = db.scalar(
        select(RefreshSession).where(RefreshSession.token_hash == token_hash)
    )
    if existing is None:
        db.rollback()
        raise InvalidSessionError("Invalid or expired refresh session.")

    if claim_result.rowcount != 1:
        # Token was already revoked (reuse or concurrent replay): revoke entire family.
        revoke_session_family(db, existing.family_id)
        raise InvalidSessionError("Refresh session has been revoked.")

    if ensure_utc(existing.expires_at) <= now:
        existing.replaced_by_id = None
        db.commit()
        raise InvalidSessionError("Invalid or expired refresh session.")

    user = get_user_by_id(db, existing.user_id)
    if user is None or not user.is_active or not user.is_verified:
        revoke_session_family(db, existing.family_id)
        raise InvalidSessionError("Authenticated user is unavailable.")

    new_raw_refresh = generate_opaque_token()
    replacement = RefreshSession(
        id=replacement_id,
        user_id=user.id,
        family_id=existing.family_id,
        token_hash=hash_opaque_token(new_raw_refresh),
        expires_at=now + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(replacement)
    db.commit()

    access_token = create_access_token(
        subject=user.id,
        is_platform_owner=user.is_platform_owner,
        settings=settings,
    )
    return user, access_token, new_raw_refresh


def logout_refresh_session(
    db: Session,
    *,
    user_id: str,
    raw_refresh_token: str,
) -> bool:
    """Revoke the refresh session family belonging to the authenticated user."""
    existing = db.scalar(
        select(RefreshSession).where(
            RefreshSession.token_hash == hash_opaque_token(raw_refresh_token),
            RefreshSession.user_id == user_id,
        )
    )
    if existing is None:
        return False
    revoke_session_family(db, existing.family_id)
    return True


def request_password_reset(
    db: Session,
    email: str,
    settings: Settings,
) -> str | None:
    """Issue a single-use password reset token if an active user exists."""
    user = get_user_by_email(db, email)
    if user is None or not user.is_active:
        return None
    raw_token = _create_account_token(
        db,
        user_id=user.id,
        purpose=AccountTokenPurpose.PASSWORD_RESET,
        ttl_minutes=settings.password_reset_expire_minutes,
    )
    db.commit()
    return raw_token


def confirm_password_reset(
    db: Session,
    *,
    raw_token: str,
    new_password: str,
) -> User:
    """Atomically consume a password-reset token and revoke all active sessions."""
    now = utc_now()
    token_hash = hash_opaque_token(raw_token)
    claim_result = db.execute(
        update(AccountToken)
        .where(
            AccountToken.token_hash == token_hash,
            AccountToken.purpose == AccountTokenPurpose.PASSWORD_RESET.value,
            AccountToken.used_at.is_(None),
        )
        .values(used_at=now)
    )
    if claim_result.rowcount != 1:
        db.rollback()
        raise InvalidAccountTokenError("Invalid or expired password reset token.")

    token_record = db.scalar(
        select(AccountToken).where(AccountToken.token_hash == token_hash)
    )
    if token_record is None or ensure_utc(token_record.expires_at) <= now:
        db.commit()
        raise InvalidAccountTokenError("Invalid or expired password reset token.")

    user = get_user_by_id(db, token_record.user_id)
    if user is None or not user.is_active:
        db.rollback()
        raise InvalidAccountTokenError("Invalid or expired password reset token.")

    user.hashed_password = hash_password(new_password)
    revoke_all_user_sessions(db, user.id)
    db.commit()
    db.refresh(user)
    return user
