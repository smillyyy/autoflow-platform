from copy import deepcopy
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

_FORBIDDEN_SECRET_KEYS = {
    "api_key",
    "apikey",
    "secret",
    "password",
    "oauth_token",
    "refresh_token",
    "access_token",
    "private_key",
}


def _assert_no_secret_keys(data: dict[str, Any]) -> None:
    """Reject credential-like keys inside creative profile configuration."""
    for key, value in data.items():
        if key.lower() in _FORBIDDEN_SECRET_KEYS:
            raise ValueError(
                f"Key '{key}' is not permitted inside creative profiles; "
                "use encrypted credential references instead."
            )
        if isinstance(value, dict):
            _assert_no_secret_keys(value)


class ChannelIdentitySection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    niche: str = Field(default="general", min_length=1, max_length=80)
    sub_niche: str = Field(default="", max_length=80)
    target_audience: str = Field(default="general audience", max_length=160)
    language: str = Field(default="en", min_length=2, max_length=16)
    region: str = Field(default="global", max_length=32)


class EditorialSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tone: str = Field(default="informative", max_length=60)
    hook_style: str = Field(default="curiosity_question", max_length=60)
    pacing: Literal["slow", "balanced", "fast"] = "balanced"
    cta_strategy: str = Field(default="subscribe_end", max_length=80)
    target_duration_seconds: int = Field(default=60, ge=15, le=7200)
    prompt_template_id: str | None = Field(default=None, max_length=80)


class VisualSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    aspect_ratio: Literal["16:9", "9:16", "1:1"] = "16:9"
    resolution: Literal["1280x720", "1920x1080", "1080x1920", "1080x1080"] = (
        "1920x1080"
    )
    fps: int = Field(default=30, ge=24, le=60)
    primary_color: str = Field(default="#111827", max_length=20)
    accent_color: str = Field(default="#3B82F6", max_length=20)
    typography: str = Field(default="Inter", max_length=60)
    thumbnail_style: str = Field(default="clean_bold_title", max_length=80)
    subtitle_enabled: bool = True


class AudioSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    voice_provider: Literal["kokoro_onnx", "piper", "elevenlabs", "edge_tts"] = (
        "kokoro_onnx"
    )
    voice_id: str = Field(default="default", max_length=80)
    narration_speed: float = Field(default=1.0, ge=0.5, le=2.0)
    background_music_enabled: bool = True


class ProductionSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    renderer: Literal["ffmpeg", "blender", "remotion", "hybrid"] = "ffmpeg"
    fallback_renderer: Literal["ffmpeg", "none"] = "ffmpeg"
    max_concurrency: int = Field(default=1, ge=1, le=4)
    pipeline_template_id: str = Field(default="standard_video_v1", max_length=80)
    scene_style: str = Field(default="stock_montage", max_length=80)


class AssetsSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    allowed_sources: list[
        Literal["local", "pixabay", "pexels", "unsplash", "wikimedia"]
    ] = Field(default_factory=lambda: ["local", "pixabay"])
    require_commercial_license: bool = True
    refresh_schedule_cron: str | None = Field(default=None, max_length=64)


class QualitySection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_predicted_retention_score: int = Field(default=60, ge=0, le=100)
    require_av_sync_check: bool = True
    require_subtitle_check: bool = True


class PublishingSection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    youtube_credential_ref: str | None = Field(default=None, max_length=80)
    default_visibility: Literal["private", "unlisted", "public"] = "private"
    timezone: str = Field(default="UTC", max_length=64)
    schedule_cron: str | None = Field(default=None, max_length=64)


class AutonomySection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: Literal["manual", "assisted", "autonomous"] = "manual"
    require_publish_approval: bool = True
    max_daily_runs: int = Field(default=1, ge=1, le=50)
    max_cost_usd: float = Field(default=0.0, ge=0.0, le=1000.0)


class ChannelProfileConfig(BaseModel):
    """Strict, validated Channel Production Profile schema (ADR-0002)."""

    model_config = ConfigDict(extra="forbid")

    identity: ChannelIdentitySection = Field(default_factory=ChannelIdentitySection)
    editorial: EditorialSection = Field(default_factory=EditorialSection)
    visual: VisualSection = Field(default_factory=VisualSection)
    audio: AudioSection = Field(default_factory=AudioSection)
    production: ProductionSection = Field(default_factory=ProductionSection)
    assets: AssetsSection = Field(default_factory=AssetsSection)
    quality: QualitySection = Field(default_factory=QualitySection)
    publishing: PublishingSection = Field(default_factory=PublishingSection)
    autonomy: AutonomySection = Field(default_factory=AutonomySection)

    @model_validator(mode="before")
    @classmethod
    def reject_embedded_secrets(cls, data: object) -> object:
        if isinstance(data, dict):
            _assert_no_secret_keys(data)
        return data


PLATFORM_SAFE_DEFAULTS: dict[str, Any] = ChannelProfileConfig().model_dump()


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Deterministically merge nested dictionaries without mutating inputs."""
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = deepcopy(value)
    return merged


def validate_profile_override(raw_override: dict[str, Any]) -> dict[str, Any]:
    """Validate partial overrides by merging against platform defaults."""
    _assert_no_secret_keys(raw_override)
    merged = _deep_merge(PLATFORM_SAFE_DEFAULTS, raw_override)
    ChannelProfileConfig.model_validate(merged)
    return deepcopy(raw_override)


def resolve_channel_profile_layers(
    *,
    workspace_defaults: dict[str, Any] | None = None,
    brand_defaults: dict[str, Any] | None = None,
    channel_profile: dict[str, Any] | None = None,
    project_overrides: dict[str, Any] | None = None,
) -> ChannelProfileConfig:
    """Resolve configuration in deterministic ADR-0002 inheritance order.

    Order: platform -> workspace -> brand -> channel profile -> project/run overrides.
    """
    resolved = deepcopy(PLATFORM_SAFE_DEFAULTS)
    for layer in (
        workspace_defaults,
        brand_defaults,
        channel_profile,
        project_overrides,
    ):
        if layer:
            resolved = _deep_merge(resolved, layer)
    return ChannelProfileConfig.model_validate(resolved)
