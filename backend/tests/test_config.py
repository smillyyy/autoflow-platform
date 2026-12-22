import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_development_settings_have_safe_defaults():
    settings = Settings(_env_file=None)
    assert settings.app_env == "development"
    assert settings.access_token_expire_minutes == 10


def test_production_rejects_placeholder_secret():
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(
            _env_file=None,
            app_env="production",
            rate_limit_backend="redis",
            database_url="postgresql+psycopg://user:pass@localhost/db",
        )


def test_production_requires_postgresql():
    with pytest.raises(ValidationError, match="PostgreSQL"):
        Settings(
            _env_file=None,
            app_env="production",
            rate_limit_backend="redis",
            database_url="sqlite:///./autoflow.db",
            jwt_secret_key="a" * 40,
        )


def test_production_accepts_valid_database_and_secret():
    settings = Settings(
        _env_file=None,
        app_env="production",
        rate_limit_backend="redis",
        database_url="postgresql+psycopg://user:pass@localhost/db",
        jwt_secret_key="a" * 40,
    )
    assert settings.app_env == "production"
