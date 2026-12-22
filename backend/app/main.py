from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings, get_settings
from app.core.database import get_engine
from app.modules.channels.router import router as channels_router
from app.modules.identity.router import router as auth_router
from app.modules.workspaces.router import router as workspaces_router

settings = get_settings()

app = FastAPI(
    title=f"{settings.app_name} Platform API",
    description="Backend API for the Autoflow autonomous content platform",
    version="0.1.0",
)

app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(workspaces_router, prefix=settings.api_v1_prefix)
app.include_router(channels_router, prefix=settings.api_v1_prefix)


def check_database() -> bool:
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False


@app.get("/healthz", tags=["system"])
def health_check() -> dict[str, str]:
    """Liveness probe: confirms that the API process is responding."""
    return {"status": "healthy", "service": "autoflow-api"}


@app.get("/readyz", tags=["system"])
def readiness_check() -> dict[str, str]:
    """Readiness probe: confirms that required database access is available."""
    if not check_database():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"status": "not_ready", "dependency": "database"},
        )
    return {"status": "ready", "database": "available"}


@app.get("/", tags=["system"])
def root() -> dict[str, str]:
    """Root API metadata endpoint."""
    return {
        "message": "Welcome to Autoflow Platform API",
        "docs": "/docs",
    }


@app.get(f"{settings.api_v1_prefix}/system/capabilities")
def system_capabilities(
    current_settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, object]:
    """Report non-secret runtime feature readiness flags."""
    return {
        "app_name": current_settings.app_name,
        "environment": current_settings.app_env,
        "auth_email_dispatch": "pending",
        "features": {
            "scheduler_enabled": current_settings.scheduler_enabled,
            "email_notifications_enabled": (
                current_settings.email_notifications_enabled
            ),
            "remote_access_mode": current_settings.remote_access_mode,
            "ai_copilot_enabled": current_settings.ai_copilot_enabled,
        },
    }
