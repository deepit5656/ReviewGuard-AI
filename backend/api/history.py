"""History API routes — paginated prediction history."""
from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.api.dependencies import get_analysis_repo, get_current_user, get_optional_user
from backend.database.repositories.analysis_repository import AnalysisRepository
from backend.models.schemas import PaginatedHistory

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/history", tags=["History"])


@router.get("", response_model=PaginatedHistory)
async def get_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    analysis_type: Optional[str] = Query(None, pattern="^(single|batch)$"),
    current_user: Optional[dict] = Depends(get_optional_user),
    repo: AnalysisRepository = Depends(get_analysis_repo),
) -> PaginatedHistory:
    """
    Return paginated analysis history.
    Authenticated users see only their own history.
    """
    user_id = str(current_user["_id"]) if current_user else None
    result = await repo.get_history(
        user_id=user_id,
        page=page,
        page_size=page_size,
        analysis_type=analysis_type,
    )
    return PaginatedHistory(**result)


@router.get("/{analysis_id}")
async def get_analysis_detail(
    analysis_id: str,
    repo: AnalysisRepository = Depends(get_analysis_repo),
) -> dict:
    """Return full detail for a single analysis record."""
    doc = await repo.get_by_id(analysis_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis {analysis_id} not found",
        )
    return doc


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_analysis(
    analysis_id: str,
    current_user: dict = Depends(get_current_user),
    repo: AnalysisRepository = Depends(get_analysis_repo),
) -> None:
    """Delete an analysis record (authenticated users only)."""
    deleted = await repo.delete_by_id(analysis_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis {analysis_id} not found",
        )
