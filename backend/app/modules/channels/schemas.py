from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.channels.profile_schema import (
    ChannelProfileConfig,
    validate_profile_override,
)
from app.modules.workspaces.schemas import SlugStr


class BrandCreateRequest(BaseModel):
    """Payload to create a workspace-scoped brand."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    slug: SlugStr
    defaults: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_defaults(self) -> "BrandCreateRequest":
        validate_profile_override(self.defaults)
        return self


class BrandResponse(BaseModel):
    """Public representation of a workspace brand."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    name: str
    slug: str
    defaults_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ChannelCreateRequest(BaseModel):
    """Payload to create a publishing channel and optional initial profile."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    slug: SlugStr
    niche: str = Field(default="general", min_length=1, max_length=80)
    brand_id: str | None = Field(default=None, min_length=1, max_length=36)
    initial_profile: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_initial_profile(self) -> "ChannelCreateRequest":
        if self.initial_profile is not None:
            validate_profile_override(self.initial_profile)
        return self


class ChannelResponse(BaseModel):
    """Public representation of a publishing channel."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    brand_id: str | None
    name: str
    slug: str
    niche: str
    active_profile_version: int | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ChannelProfileCreateRequest(BaseModel):
    """Payload to create a new immutable channel profile version."""

    model_config = ConfigDict(extra="forbid")

    profile: dict[str, Any]
    change_summary: str = Field(default="", max_length=255)
    activate: bool = True

    @model_validator(mode="after")
    def validate_profile(self) -> "ChannelProfileCreateRequest":
        validate_profile_override(self.profile)
        return self


class ChannelProfileVersionResponse(BaseModel):
    """Stored immutable version of a channel production profile."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    channel_id: str
    version: int
    is_active: bool
    change_summary: str
    profile_json: dict[str, Any]
    created_by_id: str
    created_at: datetime


class ResolvedProfileResponse(BaseModel):
    """Deterministically resolved configuration across inheritance layers."""

    workspace_id: str
    channel_id: str
    brand_id: str | None
    active_profile_version: int
    resolved: ChannelProfileConfig


class ProjectCreateRequest(BaseModel):
    """Payload to create a channel project pinning the active profile version."""

    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=2, max_length=160)
    slug: SlugStr
    raw_idea: str = Field(default="", max_length=5000)
    overrides: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_overrides(self) -> "ProjectCreateRequest":
        validate_profile_override(self.overrides)
        return self


class ProjectResponse(BaseModel):
    """Public representation of a production project with pinned profile snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    channel_id: str
    title: str
    slug: str
    raw_idea: str
    pinned_profile_version: int
    overrides_json: dict[str, Any]
    resolved_snapshot_json: dict[str, Any]
    status: str
    created_by_id: str
    created_at: datetime
    updated_at: datetime
