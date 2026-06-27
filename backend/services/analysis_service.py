"""
Analysis service — orchestrates the ML pipeline for single reviews and CSV batches.
This is the core business logic layer; it knows about ML, databases, and schemas,
but the API routes should not need to know any of those details.
"""
from __future__ import annotations

import io
import logging
from typing import List, Optional

import pandas as pd

from backend.database.repositories.analysis_repository import AnalysisRepository
from backend.ml.duplicate_detector import DuplicateDetector
from backend.ml.inference import InferencePipeline
from backend.models.schemas import (
    BatchAnalysisResponse,
    PredictResponse,
    SuspiciousReviewSummary,
)
from backend.utils.helpers import safe_divide, truncate

logger = logging.getLogger(__name__)


class AnalysisService:
    def __init__(
        self,
        pipeline: InferencePipeline,
        analysis_repo: AnalysisRepository,
    ) -> None:
        self._pipeline = pipeline
        self._repo = analysis_repo
        self._dup_detector = DuplicateDetector()

    async def predict_single(
        self,
        review_text: str,
        rating: Optional[float],
        user_id: Optional[str],
    ) -> PredictResponse:
        """Run inference on a single review and persist the result."""
        output = self._pipeline.predict(review_text, rating=rating)

        explanation_dict = {
            "top_fake_keywords": output.explanation.top_fake_keywords,
            "top_genuine_keywords": output.explanation.top_genuine_keywords,
            "reasons": output.explanation.reasons,
            "suspicious_flags": output.explanation.suspicious_flags,
            "rating_sentiment_mismatch": output.explanation.rating_sentiment_mismatch,
        }

        # Persist to DB
        saved = await self._repo.save_single(
            user_id=user_id,
            result={
                "review_text": truncate(review_text, 1000),
                "prediction": output.prediction,
                "confidence": output.confidence,
                "trust_score": output.trust_score,
                "sentiment": output.sentiment.label,
                "explanation": explanation_dict,
                "suspicious_flags": [f["flag"] for f in output.explanation.suspicious_flags],
            },
        )

        return PredictResponse(
            prediction=output.prediction,
            confidence=output.confidence,
            trust_score=output.trust_score,
            sentiment=output.sentiment.label,
            sentiment_score=output.sentiment.compound,
            explanation=explanation_dict,
            review_text=review_text,
            word_count=output.word_count,
            analysis_id=saved.get("_id"),
        )

    async def analyse_batch(
        self,
        file_bytes: bytes,
        filename: str,
        user_id: Optional[str],
    ) -> BatchAnalysisResponse:
        """Analyse a CSV file of reviews."""
        try:
            df = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8", low_memory=False)
        except Exception:
            df = pd.read_csv(io.BytesIO(file_bytes), encoding="latin-1", low_memory=False)

        # Find text column
        text_col = self._find_text_column(df)
        rating_col = self._find_rating_column(df)

        texts: List[str] = df[text_col].astype(str).fillna("").tolist()
        ratings: List[Optional[float]] = []
        if rating_col:
            ratings = pd.to_numeric(df[rating_col], errors="coerce").tolist()
        else:
            ratings = [None] * len(texts)

        logger.info("Batch analysis: %d reviews from %s", len(texts), filename)

        # Duplicate detection across all reviews
        dup_results, dup_clusters = self._dup_detector.detect_batch(texts)

        # Run inference on each review
        predictions = []
        for i, (text, rating) in enumerate(zip(texts, ratings)):
            dup_sim = dup_results[i].max_similarity if i < len(dup_results) else 0.0
            try:
                output = self._pipeline.predict(
                    text,
                    rating=float(rating) if rating and not pd.isna(rating) else None,
                    duplicate_similarity=dup_sim,
                )
                predictions.append(output)
            except Exception as e:
                logger.warning("Failed to predict row %d: %s", i, e)
                predictions.append(None)

        # Aggregate metrics
        valid_preds = [p for p in predictions if p is not None]
        total = len(texts)
        fake_count = sum(1 for p in valid_preds if p.prediction == "FAKE")
        genuine_count = sum(1 for p in valid_preds if p.prediction == "GENUINE")

        sentiment_dist = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0}
        rating_dist: dict[str, int] = {}
        confidence_list = []
        trust_list = []

        suspicious: List[SuspiciousReviewSummary] = []

        for i, pred in enumerate(predictions):
            if pred is None:
                continue
            sentiment_dist[pred.sentiment.label] = (
                sentiment_dist.get(pred.sentiment.label, 0) + 1
            )
            confidence_list.append(pred.confidence)
            trust_list.append(pred.trust_score)

            if rating_col and i < len(ratings) and ratings[i] is not None:
                r = str(int(ratings[i])) if not pd.isna(ratings[i]) else "N/A"
                rating_dist[r] = rating_dist.get(r, 0) + 1

            if pred.prediction == "FAKE" or pred.trust_score < 40:
                suspicious.append(SuspiciousReviewSummary(
                    row_index=i,
                    review_text=truncate(texts[i], 150),
                    prediction=pred.prediction,
                    confidence=round(pred.confidence, 3),
                    trust_score=pred.trust_score,
                    flags=[f["flag"] for f in pred.explanation.suspicious_flags[:3]],
                ))

        avg_trust = round(safe_divide(sum(trust_list), len(trust_list)), 1)
        avg_confidence = round(safe_divide(sum(confidence_list), len(confidence_list)), 3)

        batch_result = {
            "filename": filename,
            "total_reviews": total,
            "fake_count": fake_count,
            "genuine_count": genuine_count,
            "avg_trust_score": avg_trust,
            "sentiment_distribution": sentiment_dist,
            "rating_distribution": rating_dist,
            "suspicious_reviews": [s.model_dump() for s in suspicious[:50]],
        }
        saved = await self._repo.save_batch(user_id, batch_result)

        return BatchAnalysisResponse(
            filename=filename,
            total_reviews=total,
            fake_count=fake_count,
            genuine_count=genuine_count,
            fake_percentage=round(safe_divide(fake_count * 100, total), 1),
            genuine_percentage=round(safe_divide(genuine_count * 100, total), 1),
            avg_trust_score=avg_trust,
            avg_confidence=avg_confidence,
            sentiment_distribution=sentiment_dist,
            rating_distribution=rating_dist,
            confidence_distribution=[round(c, 3) for c in confidence_list],
            trust_score_distribution=[round(t, 1) for t in trust_list],
            duplicate_clusters=dup_clusters,
            suspicious_reviews=suspicious[:50],
            analysis_id=saved.get("_id"),
        )

    @staticmethod
    def _find_text_column(df: pd.DataFrame) -> str:
        candidates = ["text_", "text", "review", "review_text", "content", "body", "comment"]
        for col in candidates:
            if col in df.columns:
                return col
        # Fallback: pick the longest string column
        str_cols = df.select_dtypes(include="object").columns.tolist()
        if not str_cols:
            raise ValueError("No text column found in uploaded CSV")
        return max(str_cols, key=lambda c: df[c].astype(str).str.len().mean())

    @staticmethod
    def _find_rating_column(df: pd.DataFrame) -> Optional[str]:
        candidates = ["rating", "stars", "score", "rate"]
        for col in candidates:
            if col in df.columns:
                return col
        return None
