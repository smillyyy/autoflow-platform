from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.channels.profile_schema import validate_profile_override
from app.modules.identity.dependencies import get_current_user
from app.modules.identity.models import User
from app.modules.workspaces.dependencies import (
    WorkspaceContext,
    get_workspace_context,
    require_workspace_roles,
)
from app.modules.workspaces.models import WorkspaceRole
from app.modules.workspaces.schemas import (
    AuditLogResponse,
    WorkspaceCreateRequest,
    WorkspaceInvitationAcceptRequest,
    WorkspaceInvitationCreateRequest,
    WorkspaceInvitationResponse,
    WorkspaceMemberResponse,
    WorkspaceMembershipUpdateRequest,
    WorkspaceResponse,
    WorkspaceSettingsUpdateRequest,
)
from app.modules.workspaces.service import (
    InvalidInvitationError,
    WorkspaceConflictError,
    WorkspaceNotFoundError,
    WorkspacePermissionError,
    accept_invitation,
    create_invitation,
    create_workspace,
    list_audit_logs,
    list_user_workspaces,
    list_workspace_members,
    record_audit_log,
    update_member_role,
)

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])

_ADMIN_ROLES = (WorkspaceRole.OWNER, WorkspaceRole.ADMIN)


@router.post(
    "",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_workspace(
    payload: WorkspaceCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceResponse:
    """Create a new workspace owned by the authenticated user."""
    try:
        workspace = create_workspace(db, payload=payload, creator=current_user)
    except WorkspaceConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return WorkspaceResponse.model_validate(workspace)


@router.get("", response_model=list[WorkspaceResponse])
def read_my_workspaces(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[WorkspaceResponse]:
    """List all active workspaces the current user belongs to."""
    workspaces = list_user_workspaces(db, user_id=current_user.id)
    return [WorkspaceResponse.model_validate(w) for w in workspaces]


@router.post("/invitations/accept", response_model=dict[str, str])
def accept_workspace_invitation(
    payload: WorkspaceInvitationAcceptRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    """Consume a single-use invitation token matching the signed-in user's email."""
    try:
        membership = accept_invitation(db, raw_token=payload.token, user=current_user)
    except InvalidInvitationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    return {
        "workspace_id": membership.workspace_id,
        "role": membership.role,
        "status": membership.status,
    }


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def read_workspace(
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
) -> WorkspaceResponse:
    """Return workspace details for an authorized active member."""
    return WorkspaceResponse.model_validate(ctx.workspace)


@router.patch("/{workspace_id}/settings", response_model=WorkspaceResponse)
def update_workspace_settings(
    payload: WorkspaceSettingsUpdateRequest,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace_roles(*_ADMIN_ROLES))],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceResponse:
    """Update workspace-level profile defaults."""
    try:
        validated_defaults = validate_profile_override(payload.profile_defaults)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    ctx.workspace.settings_json = validated_defaults
    record_audit_log(
        db,
        workspace_id=ctx.workspace.id,
        actor_id=ctx.user.id,
        action="workspace.settings_updated",
        resource_type="workspace",
        resource_id=ctx.workspace.id,
        details={"keys": sorted(validated_defaults.keys())},
    )
    db.commit()
    db.refresh(ctx.workspace)
    return WorkspaceResponse.model_validate(ctx.workspace)


@router.get("/{workspace_id}/members", response_model=list[WorkspaceMemberResponse])
def read_workspace_members(
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    db: Annotated[Session, Depends(get_db)],
) -> list[WorkspaceMemberResponse]:
    """List members of the active workspace."""
    return list_workspace_members(db, workspace_id=ctx.workspace.id)


@router.post(
    "/{workspace_id}/invitations",
    response_model=WorkspaceInvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
def invite_workspace_member(
    payload: WorkspaceInvitationCreateRequest,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace_roles(*_ADMIN_ROLES))],
    db: Annotated[Session, Depends(get_db)],
) -> WorkspaceInvitationResponse:
    """Create a workspace invitation (email dispatch pending)."""
    try:
        invitation, _raw_token = create_invitation(
            db,
            workspace_id=ctx.workspace.id,
            actor_membership=ctx.membership,
            payload=payload,
        )
    except WorkspacePermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except WorkspaceConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return WorkspaceInvitationResponse.model_validate(invitation)


@router.patch(
    "/{workspace_id}/members/{member_user_id}",
    response_model=dict[str, str],
)
def change_member_role(
    member_user_id: str,
    payload: WorkspaceMembershipUpdateRequest,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace_roles(*_ADMIN_ROLES))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    """Update a workspace member's role."""
    try:
        membership = update_member_role(
            db,
            workspace_id=ctx.workspace.id,
            actor_membership=ctx.membership,
            target_user_id=member_user_id,
            new_role=payload.role,
        )
    except WorkspaceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except WorkspacePermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    return {
        "user_id": membership.user_id,
        "role": membership.role,
        "status": membership.status,
    }


@router.get("/{workspace_id}/audit-logs", response_model=list[AuditLogResponse])
def read_workspace_audit_logs(
    ctx: Annotated[WorkspaceContext, Depends(require_workspace_roles(*_ADMIN_ROLES))],
    db: Annotated[Session, Depends(get_db)],
) -> list[AuditLogResponse]:
    """Return recent audit log entries for the workspace."""
    logs = list_audit_logs(db, workspace_id=ctx.workspace.id)
    return [AuditLogResponse.model_validate(entry) for entry in logs]
