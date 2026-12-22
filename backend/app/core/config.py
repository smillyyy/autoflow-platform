from functools import lru_cache
from ipaddress import ip_network
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_DEV_SECRET = "CHANGE_ME_FOR_LOCAL_DEVELOPMENT_ONLY"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or `.env`."""

    app_name: str = "Autoflow"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite:///./autoflow_dev.db"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: SecretStr = SecretStr(_DEFAULT_DEV_SECRET)
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "autoflow-api"
    jwt_audience: str = "autoflow-clients"
    access_token_expire_minutes: int = Field(default=10, ge=1, le=60)
    refresh_token_expire_days: int = Field(default=14, ge=1, le=90)
    email_verification_expire_minutes: int = Field(default=60, ge=5, le=1440)
    password_reset_expire_minutes: int = Field(default=30, ge=5, le=120)

    rate_limit_backend: Literal["memory", "redis"] = "memory"
    trusted_proxy_cidrs: list[str] = Field(default_factory=list)
    auth_rate_limit_max_attempts: int = Field(default=10, ge=1, le=1000)
    auth_rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)

    # Autonomous scheduling & triggers (planned)
    scheduler_enabled: bool = False

    # Email & progress notifications (planned)
    email_notifications_enabled: bool = False
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_from_email: str | None = None

    # Secure remote access / private mesh (planned)
    remote_access_mode: Literal["disabled", "tailscale", "custom_mesh"] = "disabled"

    # In-GUI AI Copilot (planned)
    ai_copilot_enabled: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("trusted_proxy_cidrs", mode="before")
    @classmethod
    def parse_trusted_proxy_cidrs(cls, value: object) -> list[str]:
        """Accept comma-separated or list CIDR definitions and validate syntax."""
        if value is None or value == "":
            return []
        raw_items = (
            [item.strip() for item in value.split(",") if item.strip()]
            if isinstance(value, str)
            else list(value)
        )
        for cidr in raw_items:
            ip_network(cidr, strict=False)
        return raw_items

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """Validate the signing secret, rate limiter and production database."""
        if self.app_env in {"staging", "production"}:
            secret = self.jwt_secret_key.get_secret_value()
            if secret == _DEFAULT_DEV_SECRET or len(secret) < 32:
                raise ValueError(
                    "JWT_SECRET_KEY must be set to a strong secret (>=32 chars) "
                    "in staging/production."
                )
            if self.rate_limit_backend != "redis":
                raise ValueError(
                    "RATE_LIMIT_BACKEND must be 'redis' in staging/production."
                )
        if self.rate_limit_backend == "redis" and not self.redis_url.strip():
            raise ValueError("REDIS_URL must be configured when using Redis backend.")
        if self.app_env == "production" and not self.database_url.startswith(
            ("postgresql://", "postgresql+")
        ):
            raise ValueError("Production requires PostgreSQL")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
