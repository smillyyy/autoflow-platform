from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.channels.schemas import (
    BrandCreateRequest,
    BrandResponse,
    ChannelCreateRequest,
    ChannelProfileCreateRequest,
    ChannelProfileVersionResponse,
    ChannelResponse,
    ProjectCreateRequest,
    ProjectResponse,
    ResolvedProfileResponse,
)
from app.modules.channels.service import (
    ChannelConflictError,
    ChannelResourceNotFoundError,
    activate_channel_profile_version,
    create_brand,
    create_channel,
    create_channel_profile_version,
    create_project,
    get_channel,
    get_project,
    list_brands,
    list_channel_profile_versions,
    list_channel_projects,
    list_channels,
    resolve_channel_profile,
)
from app.modules.workspaces.dependencies import (
    WorkspaceContext,
    get_workspace_context,
    require_workspace_roles,
)
from app.modules.workspaces.models import WorkspaceRole

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["Channels & Profiles"])

_ADMIN_ROLES = (WorkspaceRole.OWNER, WorkspaceRole.ADMIN)
_OPERATOR_ROLES = (WorkspaceRole.OWNER, WorkspaceRole.ADMIN, WorkspaceRole.OPERATOR)


@router.post(
    "/brands",
    response_model=BrandResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_workspace_brand(
    payload: BrandCreateRequest,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace_roles(*_ADMIN_ROLES))],
    db: Annotated[Session, Depends(get_db)],
) -> BrandResponse:
    """Create a reusable brand inside the active workspace."""
    try:
        brand = create_brand(
            db,
            workspace_id=ctx.workspace.id,
            actor_id=ctx.user.id,
            payload=payload,
        )
    except ChannelConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    return BrandResponse.model_validate(brand)


@router.get("/brands", response_model=list[BrandResponse])
def get_workspace_brands(
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    db: Annotated[Session, Depends(get_db)],
) -> list[BrandResponse]:
    """List brands in the active workspace."""
    return [
        BrandResponse.model_validate(item)
        for item in list_brands(db, workspace_id=ctx.workspace.id)
    ]


@router.post(
    "/channels",
    response_model=ChannelResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_workspace_channel(
    payload: ChannelCreateRequest,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace_roles(*_ADMIN_ROLES))],
    db: Annotated[Session, Depends(get_db)],
) -> ChannelResponse:
    """Create an isolated publishing channel with initial profile v1."""
    try:
        channel = create_channel(
            db,
            workspace_id=ctx.workspace.id,
            actor_id=ctx.user.id,
            payload=payload,
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except ChannelConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    return ChannelResponse.model_validate(channel)


@router.get("/channels", response_model=list[ChannelResponse])
def get_workspace_channels(
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    db: Annotated[Session, Depends(get_db)],
) -> list[ChannelResponse]:
    """List all channels owned by the active workspace."""
    return [
        ChannelResponse.model_validate(item)
        for item in list_channels(db, workspace_id=ctx.workspace.id)
    ]


@router.get("/channels/{channel_id}", response_model=ChannelResponse)
def read_workspace_channel(
    channel_id: str,
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    db: Annotated[Session, Depends(get_db)],
) -> ChannelResponse:
    """Fetch a single workspace-scoped channel."""
    try:
        channel = get_channel(
            db, workspace_id=ctx.workspace.id, channel_id=channel_id
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return ChannelResponse.model_validate(channel)


@router.post(
    "/channels/{channel_id}/profiles",
    response_model=ChannelProfileVersionResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_channel_profile_version(
    channel_id: str,
    payload: ChannelProfileCreateRequest,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace_roles(*_ADMIN_ROLES))],
    db: Annotated[Session, Depends(get_db)],
) -> ChannelProfileVersionResponse:
    """Create a new immutable version of a channel's production profile."""
    try:
        version_record = create_channel_profile_version(
            db,
            workspace_id=ctx.workspace.id,
            channel_id=channel_id,
            actor_id=ctx.user.id,
            payload=payload,
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return ChannelProfileVersionResponse.model_validate(version_record)


@router.get(
    "/channels/{channel_id}/profiles",
    response_model=list[ChannelProfileVersionResponse],
)
def read_channel_profile_versions(
    channel_id: str,
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    db: Annotated[Session, Depends(get_db)],
) -> list[ChannelProfileVersionResponse]:
    """List immutable profile versions for a channel."""
    try:
        versions = list_channel_profile_versions(
            db, workspace_id=ctx.workspace.id, channel_id=channel_id
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return [ChannelProfileVersionResponse.model_validate(v) for v in versions]


@router.post(
    "/channels/{channel_id}/profiles/{version}/activate",
    response_model=ChannelProfileVersionResponse,
)
def activate_profile_version(
    channel_id: str,
    version: int,
    ctx: Annotated[WorkspaceContext, Depends(require_workspace_roles(*_ADMIN_ROLES))],
    db: Annotated[Session, Depends(get_db)],
) -> ChannelProfileVersionResponse:
    """Activate or roll back a channel to a specific historical profile version."""
    try:
        activated = activate_channel_profile_version(
            db,
            workspace_id=ctx.workspace.id,
            channel_id=channel_id,
            version=version,
            actor_id=ctx.user.id,
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return ChannelProfileVersionResponse.model_validate(activated)


@router.get(
    "/channels/{channel_id}/resolved-profile",
    response_model=ResolvedProfileResponse,
)
def read_resolved_channel_profile(
    channel_id: str,
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    db: Annotated[Session, Depends(get_db)],
) -> ResolvedProfileResponse:
    """Compute effective channel profile via deterministic layer inheritance."""
    try:
        return resolve_channel_profile(
            db, workspace=ctx.workspace, channel_id=channel_id
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except ChannelConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc


@router.post(
    "/channels/{channel_id}/projects",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_channel_project(
    channel_id: str,
    payload: ProjectCreateRequest,
    ctx: Annotated[
        WorkspaceContext, Depends(require_workspace_roles(*_OPERATOR_ROLES))
    ],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectResponse:
    """Create a project pinning the active channel profile snapshot."""
    try:
        project = create_project(
            db,
            workspace=ctx.workspace,
            channel_id=channel_id,
            actor_id=ctx.user.id,
            payload=payload,
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except ChannelConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(exc)
        ) from exc
    return ProjectResponse.model_validate(project)


@router.get("/channels/{channel_id}/projects", response_model=list[ProjectResponse])
def read_channel_projects(
    channel_id: str,
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    db: Annotated[Session, Depends(get_db)],
) -> list[ProjectResponse]:
    """List projects under a channel in the active workspace."""
    try:
        projects = list_channel_projects(
            db, workspace_id=ctx.workspace.id, channel_id=channel_id
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return [ProjectResponse.model_validate(p) for p in projects]


@router.get("/projects/{project_id}", response_model=ProjectResponse)
def read_project(
    project_id: str,
    ctx: Annotated[WorkspaceContext, Depends(get_workspace_context)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectResponse:
    """Fetch a single workspace project with its pinned profile snapshot."""
    try:
        project = get_project(
            db, workspace_id=ctx.workspace.id, project_id=project_id
        )
    except ChannelResourceNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return ProjectResponse.model_validate(project)
