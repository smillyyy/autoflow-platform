from fastapi import FastAPI

app = FastAPI(
    title="Autoflow Platform API",
    description="Backend API for the Autoflow automation platform",
    version="0.1.0",
)


@app.get("/healthz")
def health_check():
    return {
        "status": "healthy",
        "service": "autoflow-api",
    }


@app.get("/")
def root():
    return {
        "message": "Welcome to Autoflow Platform API",
        "docs": "/docs",
    }
