from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "Autoflow"
    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "sqlite:///./autoflow.db"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret_key: SecretStr = SecretStr("dev-only-change-me")
    jwt_issuer: str = "autoflow"
    jwt_audience: str = "autoflow-api"
    access_token_ttl_seconds: int = 600

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.access_token_ttl_seconds <= 0:
            raise ValueError("access_token_ttl_seconds must be positive")

        if self.app_env == "production":
            secret = self.jwt_secret_key.get_secret_value()
            if secret == "dev-only-change-me" or len(secret) < 32:
                raise ValueError(
                    "Production requires a JWT secret of at least 32 characters"
                )
            if not self.database_url.startswith(("postgresql://", "postgresql+")):
                raise ValueError("Production requires PostgreSQL")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
