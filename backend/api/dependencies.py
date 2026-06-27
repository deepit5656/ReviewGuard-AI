"""
Shared FastAPI dependencies — injected into routes via Depends().
Centralises auth, DB, repo, and service creation to avoid boilerplate.
"""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase

from backend.database.connection import get_db
from backend.database.repositories.analysis_repository import AnalysisRepository
from backend.database.repositories.user_repository import UserRepository
from backend.ml.inference import InferencePipeline, get_inference_pipeline
from backend.services.analysis_service import AnalysisService
from backend.services.auth_service import AuthService, decode_token


# ── Database-backed repositories ──────────────────────────────────────────────

def get_user_repo(db: AsyncIOMotorDatabase = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_analysis_repo(db: AsyncIOMotorDatabase = Depends(get_db)) -> AnalysisRepository:
    return AnalysisRepository(db)


# ── Services ──────────────────────────────────────────────────────────────────

def get_auth_service(repo: UserRepository = Depends(get_user_repo)) -> AuthService:
    return AuthService(repo)


def get_analysis_service(
    pipeline: InferencePipeline = Depends(get_inference_pipeline),
    analysis_repo: AnalysisRepository = Depends(get_analysis_repo),
) -> AnalysisService:
    return AnalysisService(pipeline, analysis_repo)


# ── Auth guards ───────────────────────────────────────────────────────────────

async def get_current_user(
    authorization: Optional[str] = Header(None),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    """Strict auth guard — raises 401 if token is missing or invalid."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization.split(" ", 1)[1]
    user = await auth_service.get_current_user(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired or invalid",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_optional_user(
    authorization: Optional[str] = Header(None),
    auth_service: AuthService = Depends(get_auth_service),
) -> Optional[dict]:
    """Soft auth guard — returns None if no token, raises 401 if token is invalid."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.split(" ", 1)[1]
    return await auth_service.get_current_user(token)
