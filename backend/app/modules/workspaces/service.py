from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import generate_opaque_token, hash_opaque_token
from app.modules.identity.models import User, ensure_utc, utc_now
from app.modules.workspaces.models import (
    AuditLog,
    MembershipStatus,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMembership,
    WorkspaceRole,
    WorkspaceStatus,
)
from app.modules.workspaces.schemas import (
    WorkspaceCreateRequest,
    WorkspaceInvitationCreateRequest,
    WorkspaceMemberResponse,
)


class WorkspaceConflictError(Exception):
    """Raised when a workspace slug or membership already exists."""


class WorkspaceNotFoundError(Exception):
    """Raised when a target workspace or member is inaccessible."""


class WorkspacePermissionError(Exception):
    """Raised when an operation violates workspace role policies."""


class InvalidInvitationError(Exception):
    """Raised when an invitation token is invalid, expired, or mismatched."""


def record_audit_log(
    db: Session,
    *,
    workspace_id: str,
    actor_id: str,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict[str, object] | None = None,
) -> AuditLog:
    """Append an audit log entry inside the current database transaction."""
    entry = AuditLog(
        workspace_id=workspace_id,
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details_json=details or {},
    )
    db.add(entry)
    return entry


def create_workspace(
    db: Session,
    *,
    payload: WorkspaceCreateRequest,
    creator: User,
) -> Workspace:
    """Create a workspace and assign its creator as active owner."""
    existing = db.scalar(select(Workspace).where(Workspace.slug == payload.slug))
    if existing is not None:
        raise WorkspaceConflictError("Workspace slug is already in use.")

    workspace = Workspace(
        name=payload.name.strip(),
        slug=payload.slug,
        status=WorkspaceStatus.ACTIVE.value,
        settings_json={},
        created_by_id=creator.id,
    )
    db.add(workspace)
    db.flush()

    membership = WorkspaceMembership(
        workspace_id=workspace.id,
        user_id=creator.id,
        role=WorkspaceRole.OWNER.value,
        status=MembershipStatus.ACTIVE.value,
    )
    db.add(membership)
    record_audit_log(
        db,
        workspace_id=workspace.id,
        actor_id=creator.id,
        action="workspace.created",
        resource_type="workspace",
        resource_id=workspace.id,
        details={"slug": workspace.slug},
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise WorkspaceConflictError("Workspace slug is already in use.") from exc
    db.refresh(workspace)
    return workspace


def list_user_workspaces(db: Session, *, user_id: str) -> list[Workspace]:
    """Return all active workspaces where the user holds an active membership."""
    stmt = (
        select(Workspace)
        .join(
            WorkspaceMembership,
            WorkspaceMembership.workspace_id == Workspace.id,
        )
        .where(
            WorkspaceMembership.user_id == user_id,
            WorkspaceMembership.status == MembershipStatus.ACTIVE.value,
            Workspace.status == WorkspaceStatus.ACTIVE.value,
        )
        .order_by(Workspace.created_at.asc())
    )
    return list(db.scalars(stmt).all())


def get_active_membership(
    db: Session,
    *,
    workspace_id: str,
    user_id: str,
) -> tuple[Workspace, WorkspaceMembership] | None:
    """Resolve an active workspace and active membership for a user."""
    stmt = (
        select(Workspace, WorkspaceMembership)
        .join(
            WorkspaceMembership,
            WorkspaceMembership.workspace_id == Workspace.id,
        )
        .where(
            Workspace.id == workspace_id,
            Workspace.status == WorkspaceStatus.ACTIVE.value,
            WorkspaceMembership.user_id == user_id,
            WorkspaceMembership.status == MembershipStatus.ACTIVE.value,
        )
    )
    row = db.execute(stmt).first()
    if row is None:
        return None
    return row[0], row[1]


def list_workspace_members(
    db: Session,
    *,
    workspace_id: str,
) -> list[WorkspaceMemberResponse]:
    """List members belonging to a single workspace."""
    stmt = (
        select(WorkspaceMembership, User)
        .join(User, User.id == WorkspaceMembership.user_id)
        .where(WorkspaceMembership.workspace_id == workspace_id)
        .order_by(WorkspaceMembership.created_at.asc())
    )
    rows = db.execute(stmt).all()
    return [
        WorkspaceMemberResponse(
            id=membership.id,
            workspace_id=membership.workspace_id,
            user_id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=membership.role,
            status=membership.status,
            created_at=membership.created_at,
        )
        for membership, user in rows
    ]


def create_invitation(
    db: Session,
    *,
    workspace_id: str,
    actor_membership: WorkspaceMembership,
    payload: WorkspaceInvitationCreateRequest,
    ttl_hours: int = 72,
) -> tuple[WorkspaceInvitation, str]:
    """Create a hashed single-use workspace invitation."""
    if (
        payload.role == WorkspaceRole.OWNER
        and actor_membership.role != WorkspaceRole.OWNER.value
    ):
        raise WorkspacePermissionError(
            "Only workspace owners can invite another owner."
        )

    existing_member = db.scalar(
        select(WorkspaceMembership)
        .join(User, User.id == WorkspaceMembership.user_id)
        .where(
            WorkspaceMembership.workspace_id == workspace_id,
            User.email == payload.email,
            WorkspaceMembership.status == MembershipStatus.ACTIVE.value,
        )
    )
    if existing_member is not None:
        raise WorkspaceConflictError("User is already an active workspace member.")

    raw_token = generate_opaque_token()
    invitation = WorkspaceInvitation(
        workspace_id=workspace_id,
        email=payload.email,
        role=payload.role.value,
        token_hash=hash_opaque_token(raw_token),
        invited_by_id=actor_membership.user_id,
        expires_at=utc_now() + timedelta(hours=ttl_hours),
    )
    db.add(invitation)
    db.flush()
    record_audit_log(
        db,
        workspace_id=workspace_id,
        actor_id=actor_membership.user_id,
        action="workspace.invitation_created",
        resource_type="workspace_invitation",
        resource_id=invitation.id,
        details={"email": payload.email, "role": payload.role.value},
    )
    db.commit()
    db.refresh(invitation)
    return invitation, raw_token


def accept_invitation(
    db: Session,
    *,
    raw_token: str,
    user: User,
) -> WorkspaceMembership:
    """Atomically consume a workspace invitation matching the signed-in user."""
    now = utc_now()
    token_hash = hash_opaque_token(raw_token)
    claim = db.execute(
        update(WorkspaceInvitation)
        .where(
            WorkspaceInvitation.token_hash == token_hash,
            WorkspaceInvitation.accepted_at.is_(None),
        )
        .values(accepted_at=now)
    )
    if claim.rowcount != 1:
        db.rollback()
        raise InvalidInvitationError("Invalid or already used invitation token.")

    invitation = db.scalar(
        select(WorkspaceInvitation).where(
            WorkspaceInvitation.token_hash == token_hash
        )
    )
    if (
        invitation is None
        or ensure_utc(invitation.expires_at) <= now
        or invitation.email != user.email
    ):
        db.rollback()
        raise InvalidInvitationError("Invitation is invalid, expired, or mismatched.")

    existing = db.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.workspace_id == invitation.workspace_id,
            WorkspaceMembership.user_id == user.id,
        )
    )
    if existing is not None:
        existing.role = invitation.role
        existing.status = MembershipStatus.ACTIVE.value
        membership = existing
    else:
        membership = WorkspaceMembership(
            workspace_id=invitation.workspace_id,
            user_id=user.id,
            role=invitation.role,
            status=MembershipStatus.ACTIVE.value,
        )
        db.add(membership)
        db.flush()

    record_audit_log(
        db,
        workspace_id=invitation.workspace_id,
        actor_id=user.id,
        action="workspace.invitation_accepted",
        resource_type="workspace_membership",
        resource_id=membership.id,
        details={"role": membership.role},
    )
    db.commit()
    db.refresh(membership)
    return membership


def update_member_role(
    db: Session,
    *,
    workspace_id: str,
    actor_membership: WorkspaceMembership,
    target_user_id: str,
    new_role: WorkspaceRole,
) -> WorkspaceMembership:
    """Update a workspace member's role while protecting the last owner."""
    target = db.scalar(
        select(WorkspaceMembership).where(
            WorkspaceMembership.workspace_id == workspace_id,
            WorkspaceMembership.user_id == target_user_id,
        )
    )
    if target is None:
        raise WorkspaceNotFoundError("Workspace member not found.")

    if (
        target.role == WorkspaceRole.OWNER.value
        or new_role == WorkspaceRole.OWNER
    ) and actor_membership.role != WorkspaceRole.OWNER.value:
        raise WorkspacePermissionError("Only workspace owners can modify owner roles.")

    if (
        target.role == WorkspaceRole.OWNER.value
        and new_role != WorkspaceRole.OWNER
    ):
        owner_count = db.scalar(
            select(func.count(WorkspaceMembership.id)).where(
                WorkspaceMembership.workspace_id == workspace_id,
                WorkspaceMembership.role == WorkspaceRole.OWNER.value,
                WorkspaceMembership.status == MembershipStatus.ACTIVE.value,
            )
        )
        if owner_count is not None and owner_count <= 1:
            raise WorkspacePermissionError("Workspace must retain at least one owner.")

    old_role = target.role
    target.role = new_role.value
    record_audit_log(
        db,
        workspace_id=workspace_id,
        actor_id=actor_membership.user_id,
        action="workspace.member_role_updated",
        resource_type="workspace_membership",
        resource_id=target.id,
        details={"old_role": old_role, "new_role": new_role.value},
    )
    db.commit()
    db.refresh(target)
    return target


def list_audit_logs(db: Session, *, workspace_id: str) -> list[AuditLog]:
    """Return recent audit logs scoped strictly to a workspace."""
    stmt = (
        select(AuditLog)
        .where(AuditLog.workspace_id == workspace_id)
        .order_by(AuditLog.created_at.desc())
        .limit(200)
    )
    return list(db.scalars(stmt).all())
