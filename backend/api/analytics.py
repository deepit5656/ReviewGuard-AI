"""Analytics and model comparison API routes."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from backend.api.dependencies import get_analysis_repo, get_optional_user
from backend.database.repositories.analysis_repository import AnalysisRepository
from backend.models.schemas import DashboardStats, ModelComparisonResponse
from backend.utils.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardStats)
async def get_dashboard(
    current_user: Optional[dict] = Depends(get_optional_user),
    repo: AnalysisRepository = Depends(get_analysis_repo),
) -> DashboardStats:
    """
    Return aggregate dashboard statistics.
    Authenticated users see only their own stats; anonymous users see global stats.
    """
    user_id = str(current_user["_id"]) if current_user else None
    stats = await repo.get_dashboard_stats(user_id)

    total = stats["total_analyses"]
    fake = stats["total_fake"]
    genuine = stats["total_genuine"]
    denom = fake + genuine or 1

    return DashboardStats(
        total_analyses=total,
        total_fake=fake,
        total_genuine=genuine,
        avg_trust_score=stats["avg_trust_score"],
        avg_confidence=stats["avg_confidence"],
        fake_percentage=round(fake / denom * 100, 1),
        genuine_percentage=round(genuine / denom * 100, 1),
    )


@router.get("/models", response_model=ModelComparisonResponse)
async def get_model_comparison() -> ModelComparisonResponse:
    """Return model evaluation metrics from the last training run."""
    settings = get_settings()
    metrics_path = settings.artifacts_path / "metrics.json"
    metadata_path = settings.artifacts_path / "training_metadata.json"

    if not metrics_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model metrics not found. Please run the training script first.",
        )

    with open(metrics_path) as f:
        raw_metrics = json.load(f)

    trained_at = None
    if metadata_path.exists():
        with open(metadata_path) as f:
            meta = json.load(f)
            trained_at = meta.get("trained_at")

    models = []
    for m in raw_metrics:
        models.append({
            "model_name": m["model_name"],
            "accuracy": m["accuracy"],
            "precision": m["precision"],
            "recall": m["recall"],
            "f1_score": m["f1_score"],
            "roc_auc": m["roc_auc"],
            "training_time_seconds": m["training_time_seconds"],
        })

    best = max(models, key=lambda x: x["f1_score"])

    return ModelComparisonResponse(
        models=models,
        best_model=best["model_name"],
        trained_at=trained_at,
    )
