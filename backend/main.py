"""
ReviewGuard-AI FastAPI application entrypoint.

Startup sequence:
  1. Configure logging
  2. Connect to MongoDB and create indexes
  3. Load ML inference pipeline from disk
  4. Register all API routers
  5. Configure CORS for frontend communication
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api import analytics, auth, health, history, predict
from backend.database.connection import close_db, connect_db, get_database
from backend.database.repositories.analysis_repository import AnalysisRepository
from backend.database.repositories.user_repository import UserRepository
from backend.ml.inference import get_inference_pipeline
from backend.utils.config import get_settings
from backend.utils.logging_config import setup_logging

# ── Logging must be configured before anything else ──────────────────────────
setup_logging("INFO")
logger = logging.getLogger("ReviewGuard-AI.main")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle: startup and shutdown."""
    settings = get_settings()
    logger.info("Starting ReviewGuard-AI v%s", settings.app_version)

    # Database
    await connect_db()
    db = get_database()
    await UserRepository(db).create_indexes()
    await AnalysisRepository(db).create_indexes()
    logger.info("Database indexes verified")

    # ML model
    pipeline = get_inference_pipeline()
    try:
        pipeline.load()
        logger.info("ML pipeline loaded successfully")
    except FileNotFoundError as e:
        logger.warning(
            "ML model not found — %s. "
            "Prediction endpoints will return 503 until training is run.",
            e,
        )

    yield

    # Shutdown
    await close_db()
    logger.info("ReviewGuard-AI shutdown complete")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="ReviewGuard-AI API",
        description=(
            "AI-powered fake review detection platform. "
            "Provides real-time review authenticity analysis with explainable AI, "
            "sentiment analysis, duplicate detection, and Trust Scores."
        ),
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url, "http://localhost:3000", "http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(predict.router)
    app.include_router(analytics.router)
    app.include_router(history.router)

    # ── Global exception handler ──────────────────────────────────────────────
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception on %s %s", request.method, request.url)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred"},
        )

    @app.get("/", include_in_schema=False)
    async def root() -> dict:
        return {
            "name": "ReviewGuard-AI API",
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    s = get_settings()
    uvicorn.run(
        "backend.main:app",
        host=s.backend_host,
        port=s.backend_port,
        reload=s.debug,
        log_level="info",
    )
