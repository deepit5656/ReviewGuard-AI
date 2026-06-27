"""Prediction API routes — single review prediction and CSV batch upload."""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from backend.api.dependencies import get_analysis_service, get_optional_user
from backend.models.schemas import BatchAnalysisResponse, PredictRequest, PredictResponse
from backend.services.analysis_service import AnalysisService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Prediction"])

# 10 MB file upload limit
MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/predict", response_model=PredictResponse)
async def predict_single(
    body: PredictRequest,
    current_user: Optional[dict] = Depends(get_optional_user),
    service: AnalysisService = Depends(get_analysis_service),
) -> PredictResponse:
    """
    Analyse a single product review.

    Returns prediction (FAKE/GENUINE), confidence, Trust Score,
    sentiment, and a full XAI explanation.

    Authentication is optional — results are persisted only for logged-in users.
    """
    user_id = str(current_user["_id"]) if current_user else None
    try:
        return await service.predict_single(
            review_text=body.review_text,
            rating=body.rating,
            user_id=user_id,
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"ML model unavailable: {e}. Please run training first.",
        )
    except Exception as e:
        logger.exception("Prediction failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post("/upload", response_model=BatchAnalysisResponse)
async def upload_csv(
    file: UploadFile = File(..., description="CSV file containing product reviews"),
    current_user: Optional[dict] = Depends(get_optional_user),
    service: AnalysisService = Depends(get_analysis_service),
) -> BatchAnalysisResponse:
    """
    Upload a CSV file for batch fake review detection.

    The CSV must contain a text column (auto-detected).
    Optionally include a 'rating' column for sentiment-rating consistency analysis.

    Returns aggregate statistics plus a list of suspicious reviews.
    """
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only CSV files are accepted",
        )

    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum allowed size is {MAX_FILE_SIZE // 1024 // 1024} MB",
        )

    user_id = str(current_user["_id"]) if current_user else None
    try:
        return await service.analyse_batch(file_bytes, file.filename, user_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.exception("Batch analysis failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
