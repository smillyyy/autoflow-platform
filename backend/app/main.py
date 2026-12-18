from typing import Annotated

from fastapi import Depends, FastAPI

from app.core.config import Settings, get_settings
from app.modules.channels.router import router as channels_router
from app.modules.identity.router import router as auth_router
from app.modules.workspaces.router import router as workspaces_router

settings = get_settings()

app = FastAPI(
    title="Autoflow Platform API",
    description="Backend API for the Autoflow automation platform",
    version="0.1.0",
)

app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(workspaces_router, prefix=settings.api_v1_prefix)
app.include_router(channels_router, prefix=settings.api_v1_prefix)


@app.get("/healthz")
def health_check() -> dict[str, str]:
    """Liveness endpoint for health probes."""
    return {
        "status": "healthy",
        "service": "autoflow-api",
    }


@app.get("/")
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
