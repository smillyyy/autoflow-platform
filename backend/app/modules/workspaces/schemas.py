import re
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.modules.identity.schemas import NormalizedEmail
from app.modules.workspaces.models import WorkspaceRole

_SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _normalize_slug(value: str) -> str:
    cleaned = value.strip().lower()
    if not cleaned or len(cleaned) > 80 or not _SLUG_PATTERN.match(cleaned):
        raise ValueError(
            "Slug must be lowercase alphanumeric with single hyphens (max 80 chars)."
        )
    return cleaned


SlugStr = Annotated[str, AfterValidator(_normalize_slug)]


class WorkspaceCreateRequest(BaseModel):
    """Payload to create a new tenant workspace."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    slug: SlugStr


class WorkspaceSettingsUpdateRequest(BaseModel):
    """Payload to update workspace-level profile defaults."""

    model_config = ConfigDict(extra="forbid")

    profile_defaults: dict[str, object] = Field(default_factory=dict)


class WorkspaceResponse(BaseModel):
    """Public workspace representation."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    status: str
    settings_json: dict[str, object]
    created_by_id: str
    created_at: datetime
    updated_at: datetime


class WorkspaceMemberResponse(BaseModel):
    """Workspace membership entry with user identity summary."""

    id: str
    workspace_id: str
    user_id: str
    email: str
    full_name: str
    role: str
    status: str
    created_at: datetime


class WorkspaceMembershipUpdateRequest(BaseModel):
    """Payload to update an existing member's workspace role."""

    model_config = ConfigDict(extra="forbid")

    role: WorkspaceRole


class WorkspaceInvitationCreateRequest(BaseModel):
    """Payload to invite a user by email to a workspace."""

    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    role: WorkspaceRole = WorkspaceRole.OPERATOR


class WorkspaceInvitationResponse(BaseModel):
    """Invitation metadata returned after creation (token hash omitted)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    email: str
    role: str
    expires_at: datetime
    accepted_at: datetime | None
    created_at: datetime


class WorkspaceInvitationAcceptRequest(BaseModel):
    """Payload to accept a single-use workspace invitation token."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=16, max_length=256)


class AuditLogResponse(BaseModel):
    """Workspace audit log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    actor_id: str
    action: str
    resource_type: str
    resource_id: str
    details_json: dict[str, object]
    created_at: datetime
