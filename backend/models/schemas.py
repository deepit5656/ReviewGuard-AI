"""
Pydantic v2 schemas for all ReviewGuard-AI API request/response contracts.
Using strict validation and serialization aliases where needed for
camelCase JSON compatibility with the frontend.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# ── Auth ─────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    created_at: datetime


# ── Prediction ───────────────────────────────────────────────────────────────

class PredictRequest(BaseModel):
    review_text: str = Field(..., min_length=10, max_length=5000)
    rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    product_category: Optional[str] = None

    @field_validator("review_text")
    @classmethod
    def strip_review(cls, v: str) -> str:
        return v.strip()


class SuspiciousFlag(BaseModel):
    flag: str
    description: str
    severity: str  # "low" | "medium" | "high"


class ExplanationResponse(BaseModel):
    top_fake_keywords: List[str]
    top_genuine_keywords: List[str]
    reasons: List[str]
    suspicious_flags: List[SuspiciousFlag]
    rating_sentiment_mismatch: bool


class PredictResponse(BaseModel):
    prediction: str              # "FAKE" | "GENUINE"
    confidence: float            # 0.0 – 1.0
    trust_score: float           # 0 – 100
    sentiment: str               # "POSITIVE" | "NEGATIVE" | "NEUTRAL"
    sentiment_score: float       # -1.0 – 1.0
    explanation: ExplanationResponse
    review_text: str
    word_count: int
    analysis_id: Optional[str] = None


# ── Batch Upload ──────────────────────────────────────────────────────────────

class SuspiciousReviewSummary(BaseModel):
    row_index: int
    review_text: str
    prediction: str
    confidence: float
    trust_score: float
    flags: List[str]


class BatchAnalysisResponse(BaseModel):
    filename: str
    total_reviews: int
    fake_count: int
    genuine_count: int
    fake_percentage: float
    genuine_percentage: float
    avg_trust_score: float
    avg_confidence: float
    sentiment_distribution: dict[str, int]
    rating_distribution: dict[str, int]
    confidence_distribution: List[float]
    trust_score_distribution: List[float]
    duplicate_clusters: int
    suspicious_reviews: List[SuspiciousReviewSummary]
    analysis_id: Optional[str] = None


# ── Analytics Dashboard ───────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_analyses: int
    total_fake: int
    total_genuine: int
    avg_trust_score: float
    avg_confidence: float
    fake_percentage: float
    genuine_percentage: float


class ModelMetric(BaseModel):
    model_name: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: float
    training_time_seconds: float


class ModelComparisonResponse(BaseModel):
    models: List[ModelMetric]
    best_model: str
    trained_at: Optional[str] = None


# ── History ───────────────────────────────────────────────────────────────────

class HistoryItem(BaseModel):
    id: str
    type: str                    # "single" | "batch"
    review_text: Optional[str] = None
    filename: Optional[str] = None
    prediction: Optional[str] = None
    trust_score: Optional[float] = None
    total_reviews: Optional[int] = None
    created_at: datetime


class PaginatedHistory(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    pages: int


# ── Health ────────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    model_loaded: bool
    timestamp: datetime
