"""Health check endpoint."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from backend.database.connection import get_db
from backend.ml.inference import get_inference_pipeline
from backend.models.schemas import HealthResponse
from backend.utils.config import get_settings

router = APIRouter(prefix="/api", tags=["System"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    System health check — verifies database connectivity and model availability.
    Used by monitoring, load balancers, and the frontend status indicator.
    """
    settings = get_settings()
    pipeline = get_inference_pipeline()

    # Check DB connectivity
    db_status = "disconnected"
    try:
        db = get_db()
        await db.command("ping")
        db_status = "connected"
    except Exception:
        db_status = "error"

    return HealthResponse(
        status="ok" if db_status == "connected" and pipeline.is_loaded else "degraded",
        version=settings.app_version,
        database=db_status,
        model_loaded=pipeline.is_loaded,
        timestamp=datetime.now(timezone.utc),
    )
