"""Study Copilot FastAPI application."""

from fastapi import FastAPI

from app.config import Settings

settings = Settings()
app = FastAPI(title="Study Copilot", version=settings.APP_VERSION)


@app.get("/health")
@app.get("/healthz")
def health() -> dict[str, str]:
    """Health check for local verification and Render health checks."""
    return {"status": "ok", "version": settings.APP_VERSION}
