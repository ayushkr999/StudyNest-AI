"""Health check routes for Render and uptime monitoring."""

from datetime import datetime, timezone
from fastapi import APIRouter

from app.ai.vector_store import is_pinecone_configured
from app.config.database import is_db_connected
from app.config.settings import settings

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check() -> dict:
    """Return service health status compatible with Render and E2E suite."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "StudyNest AI FastAPI Backend (MVC)",
        "environment": settings.runtime_env,
        "database": "connected" if is_db_connected() else "disconnected",
        "pinecone_configured": is_pinecone_configured(),
    }
