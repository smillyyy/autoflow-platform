from fastapi import FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.database import engine

settings = get_settings()

app = FastAPI(
    title=f"{settings.app_name} Platform API",
    description="Backend API for the Autoflow autonomous content platform",
    version="0.1.0",
)


def check_database() -> bool:
    try:
        with engine.connect() as connection:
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
    return {
        "message": "Welcome to Autoflow Platform API",
        "docs": "/docs",
    }
