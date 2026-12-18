from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.channels.models import (
    Brand,
    Channel,
    ChannelProfileVersion,
    Project,
    ProjectStatus,
)
from app.modules.channels.profile_schema import (
    PLATFORM_SAFE_DEFAULTS,
    resolve_channel_profile_layers,
    validate_profile_override,
)
from app.modules.channels.schemas import (
    BrandCreateRequest,
    ChannelCreateRequest,
    ChannelProfileCreateRequest,
    ProjectCreateRequest,
    ResolvedProfileResponse,
)
from app.modules.workspaces.models import Workspace
from app.modules.workspaces.service import record_audit_log


class ChannelResourceNotFoundError(Exception):
    """Raised when a brand, channel, profile, or project is not in workspace."""


class ChannelConflictError(Exception):
    """Raised on duplicate slugs or invalid channel state."""


def create_brand(
    db: Session,
    *,
    workspace_id: str,
    actor_id: str,
    payload: BrandCreateRequest,
) -> Brand:
    """Create a workspace-scoped brand with validated default overrides."""
    brand = Brand(
        workspace_id=workspace_id,
        name=payload.name.strip(),
        slug=payload.slug,
        defaults_json=payload.defaults,
    )
    db.add(brand)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ChannelConflictError(
            "Brand slug already exists in this workspace."
        ) from exc

    record_audit_log(
        db,
        workspace_id=workspace_id,
        actor_id=actor_id,
        action="brand.created",
        resource_type="brand",
        resource_id=brand.id,
        details={"slug": brand.slug},
    )
    db.commit()
    db.refresh(brand)
    return brand


def list_brands(db: Session, *, workspace_id: str) -> list[Brand]:
    """List brands belonging to a workspace."""
    stmt = (
        select(Brand)
        .where(Brand.workspace_id == workspace_id)
        .order_by(Brand.created_at.asc())
    )
    return list(db.scalars(stmt).all())


def create_channel(
    db: Session,
    *,
    workspace_id: str,
    actor_id: str,
    payload: ChannelCreateRequest,
) -> Channel:
    """Create an isolated channel and initialize profile version 1."""
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise ChannelResourceNotFoundError("Workspace not found.")

    brand_defaults: dict[str, Any] | None = None
    if payload.brand_id is not None:
        brand = db.scalar(
            select(Brand).where(
                Brand.id == payload.brand_id,
                Brand.workspace_id == workspace_id,
            )
        )
        if brand is None:
            raise ChannelResourceNotFoundError("Brand not found in this workspace.")
        brand_defaults = brand.defaults_json

    channel = Channel(
        workspace_id=workspace_id,
        brand_id=payload.brand_id,
        name=payload.name.strip(),
        slug=payload.slug,
        niche=payload.niche.strip(),
        active_profile_version=1,
        is_active=True,
    )
    db.add(channel)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ChannelConflictError(
            "Channel slug already exists in this workspace."
        ) from exc

    initial_profile_data: dict[str, Any] = (
        validate_profile_override(payload.initial_profile)
        if payload.initial_profile is not None
        else {"identity": {"niche": channel.niche}}
    )
    # Seed initial version from platform-safe defaults merged with initial profile.
    seeded_config = resolve_channel_profile_layers(
        workspace_defaults=workspace.settings_json or None,
        brand_defaults=brand_defaults,
        channel_profile=initial_profile_data,
    ).model_dump()

    profile_v1 = ChannelProfileVersion(
        workspace_id=workspace_id,
        channel_id=channel.id,
        version=1,
        is_active=True,
        change_summary="Initial channel profile",
        profile_json=seeded_config,
        created_by_id=actor_id,
    )
    db.add(profile_v1)
    record_audit_log(
        db,
        workspace_id=workspace_id,
        actor_id=actor_id,
        action="channel.created",
        resource_type="channel",
        resource_id=channel.id,
        details={"slug": channel.slug, "initial_profile_version": 1},
    )
    db.commit()
    db.refresh(channel)
    return channel


def list_channels(db: Session, *, workspace_id: str) -> list[Channel]:
    """List channels belonging to a workspace."""
    stmt = (
        select(Channel)
        .where(Channel.workspace_id == workspace_id)
        .order_by(Channel.created_at.asc())
    )
    return list(db.scalars(stmt).all())


def get_channel(db: Session, *, workspace_id: str, channel_id: str) -> Channel:
    """Fetch a workspace-scoped channel or raise not found."""
    channel = db.scalar(
        select(Channel).where(
            Channel.id == channel_id,
            Channel.workspace_id == workspace_id,
        )
    )
    if channel is None:
        raise ChannelResourceNotFoundError("Channel not found.")
    return channel


def create_channel_profile_version(
    db: Session,
    *,
    workspace_id: str,
    channel_id: str,
    actor_id: str,
    payload: ChannelProfileCreateRequest,
) -> ChannelProfileVersion:
    """Create the next immutable profile version for a channel."""
    channel = get_channel(db, workspace_id=workspace_id, channel_id=channel_id)
    max_version = db.scalar(
        select(func.max(ChannelProfileVersion.version)).where(
            ChannelProfileVersion.channel_id == channel.id,
            ChannelProfileVersion.workspace_id == workspace_id,
        )
    )
    next_version = (max_version or 0) + 1

    if payload.activate:
        db.execute(
            update(ChannelProfileVersion)
            .where(
                ChannelProfileVersion.channel_id == channel.id,
                ChannelProfileVersion.workspace_id == workspace_id,
                ChannelProfileVersion.is_active.is_(True),
            )
            .values(is_active=False)
        )
        channel.active_profile_version = next_version

    version_record = ChannelProfileVersion(
        workspace_id=workspace_id,
        channel_id=channel.id,
        version=next_version,
        is_active=payload.activate,
        change_summary=payload.change_summary.strip(),
        profile_json=payload.profile,
        created_by_id=actor_id,
    )
    db.add(version_record)
    db.flush()
    record_audit_log(
        db,
        workspace_id=workspace_id,
        actor_id=actor_id,
        action="channel_profile.version_created",
        resource_type="channel_profile_version",
        resource_id=version_record.id,
        details={
            "channel_id": channel.id,
            "version": next_version,
            "activated": payload.activate,
        },
    )
    db.commit()
    db.refresh(version_record)
    return version_record


def list_channel_profile_versions(
    db: Session,
    *,
    workspace_id: str,
    channel_id: str,
) -> list[ChannelProfileVersion]:
    """List all historical profile versions for a workspace channel."""
    get_channel(db, workspace_id=workspace_id, channel_id=channel_id)
    stmt = (
        select(ChannelProfileVersion)
        .where(
            ChannelProfileVersion.channel_id == channel_id,
            ChannelProfileVersion.workspace_id == workspace_id,
        )
        .order_by(ChannelProfileVersion.version.desc())
    )
    return list(db.scalars(stmt).all())


def activate_channel_profile_version(
    db: Session,
    *,
    workspace_id: str,
    channel_id: str,
    version: int,
    actor_id: str,
) -> ChannelProfileVersion:
    """Activate or roll back to a specific existing profile version."""
    channel = get_channel(db, workspace_id=workspace_id, channel_id=channel_id)
    target = db.scalar(
        select(ChannelProfileVersion).where(
            ChannelProfileVersion.channel_id == channel.id,
            ChannelProfileVersion.workspace_id == workspace_id,
            ChannelProfileVersion.version == version,
        )
    )
    if target is None:
        raise ChannelResourceNotFoundError("Channel profile version not found.")

    db.execute(
        update(ChannelProfileVersion)
        .where(
            ChannelProfileVersion.channel_id == channel.id,
            ChannelProfileVersion.workspace_id == workspace_id,
            ChannelProfileVersion.is_active.is_(True),
        )
        .values(is_active=False)
    )
    target.is_active = True
    channel.active_profile_version = target.version

    record_audit_log(
        db,
        workspace_id=workspace_id,
        actor_id=actor_id,
        action="channel_profile.activated",
        resource_type="channel_profile_version",
        resource_id=target.id,
        details={"channel_id": channel.id, "version": target.version},
    )
    db.commit()
    db.refresh(target)
    return target


def resolve_channel_profile(
    db: Session,
    *,
    workspace: Workspace,
    channel_id: str,
    project_overrides: dict[str, Any] | None = None,
) -> ResolvedProfileResponse:
    """Resolve deterministic channel configuration across all inheritance layers."""
    channel = get_channel(db, workspace_id=workspace.id, channel_id=channel_id)
    if channel.active_profile_version is None:
        raise ChannelConflictError("Channel has no active profile version.")

    profile_version = db.scalar(
        select(ChannelProfileVersion).where(
            ChannelProfileVersion.channel_id == channel.id,
            ChannelProfileVersion.workspace_id == workspace.id,
            ChannelProfileVersion.version == channel.active_profile_version,
        )
    )
    if profile_version is None:
        raise ChannelResourceNotFoundError("Active channel profile version not found.")

    brand_defaults: dict[str, Any] | None = None
    if channel.brand_id is not None:
        brand = db.scalar(
            select(Brand).where(
                Brand.id == channel.brand_id,
                Brand.workspace_id == workspace.id,
            )
        )
        if brand is not None:
            brand_defaults = brand.defaults_json

    resolved = resolve_channel_profile_layers(
        workspace_defaults=workspace.settings_json or None,
        brand_defaults=brand_defaults,
        channel_profile=profile_version.profile_json,
        project_overrides=project_overrides,
    )
    return ResolvedProfileResponse(
        workspace_id=workspace.id,
        channel_id=channel.id,
        brand_id=channel.brand_id,
        active_profile_version=profile_version.version,
        resolved=resolved,
    )


def create_project(
    db: Session,
    *,
    workspace: Workspace,
    channel_id: str,
    actor_id: str,
    payload: ProjectCreateRequest,
) -> Project:
    """Create a project pinning the active profile version and resolved snapshot."""
    resolved = resolve_channel_profile(
        db,
        workspace=workspace,
        channel_id=channel_id,
        project_overrides=payload.overrides,
    )
    project = Project(
        workspace_id=workspace.id,
        channel_id=channel_id,
        title=payload.title.strip(),
        slug=payload.slug,
        raw_idea=payload.raw_idea.strip(),
        pinned_profile_version=resolved.active_profile_version,
        overrides_json=payload.overrides,
        resolved_snapshot_json=resolved.resolved.model_dump(),
        status=ProjectStatus.DRAFT.value,
        created_by_id=actor_id,
    )
    db.add(project)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise ChannelConflictError(
            "Project slug already exists in this workspace."
        ) from exc

    record_audit_log(
        db,
        workspace_id=workspace.id,
        actor_id=actor_id,
        action="project.created",
        resource_type="project",
        resource_id=project.id,
        details={
            "channel_id": channel_id,
            "pinned_profile_version": project.pinned_profile_version,
        },
    )
    db.commit()
    db.refresh(project)
    return project


def list_channel_projects(
    db: Session,
    *,
    workspace_id: str,
    channel_id: str,
) -> list[Project]:
    """List projects belonging to a specific channel inside a workspace."""
    get_channel(db, workspace_id=workspace_id, channel_id=channel_id)
    stmt = (
        select(Project)
        .where(
            Project.workspace_id == workspace_id,
            Project.channel_id == channel_id,
        )
        .order_by(Project.created_at.desc())
    )
    return list(db.scalars(stmt).all())


def get_project(
    db: Session,
    *,
    workspace_id: str,
    project_id: str,
) -> Project:
    """Fetch a workspace-scoped project."""
    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.workspace_id == workspace_id,
        )
    )
    if project is None:
        raise ChannelResourceNotFoundError("Project not found.")
    return project
