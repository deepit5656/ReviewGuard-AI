"""
Inference pipeline for ReviewGuard-AI.

Loads trained model artifacts from disk at startup and provides a unified
predict() interface that:
  1. Preprocesses the review text
  2. Runs TF-IDF vectorisation + LinearSVC classification
  3. Computes sentiment (VADER)
  4. Generates XAI explanation
  5. Computes Trust Score
  6. Returns a structured PredictionOutput

All components are initialised once and reused across requests (stateless).
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.pipeline import Pipeline

from backend.ml.duplicate_detector import DuplicateResult
from backend.ml.explainer import Explanation, ReviewExplainer
from backend.ml.preprocessor import PreprocessedText, TextPreprocessor
from backend.ml.sentiment import SentimentResult, SentimentAnalyser
from backend.ml.trust_scorer import TrustScorer
from backend.utils.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class PredictionOutput:
    prediction: str                # "FAKE" | "GENUINE"
    confidence: float              # Probability of predicted class
    trust_score: float             # 0–100
    trust_label: str               # "High Trust" | ...
    sentiment: SentimentResult
    explanation: Explanation
    preprocessed: PreprocessedText
    word_count: int


class InferencePipeline:
    """
    Singleton inference pipeline loaded from joblib artifacts.
    Raises RuntimeError if artifacts are not found — training must run first.
    """

    def __init__(self) -> None:
        self._preprocessor = TextPreprocessor()
        self._sentiment = SentimentAnalyser()
        self._trust_scorer = TrustScorer()
        self._pipeline: Optional[Pipeline] = None
        self._explainer: Optional[ReviewExplainer] = None
        self._is_loaded = False

    def load(self, artifacts_dir: Optional[Path] = None) -> None:
        """Load trained model artifacts from disk."""
        if artifacts_dir is None:
            artifacts_dir = get_settings().artifacts_path

        model_path = artifacts_dir / "svm_pipeline.joblib"
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model artifact not found at {model_path}. "
                "Please run `python training/train.py` first."
            )

        logger.info("Loading model from %s", model_path)
        self._pipeline = joblib.load(model_path)

        # Build explainer using the fitted vectorizer and calibrated classifier
        # The pipeline structure: [("tfidf", TfidfVectorizer), ("clf", CalibratedClassifierCV)]
        vectorizer = self._pipeline.named_steps["tfidf"]
        calibrated = self._pipeline.named_steps["clf"]
        # CalibratedClassifierCV wraps the LinearSVC — access base estimator
        if hasattr(calibrated, "calibrated_classifiers_") and calibrated.calibrated_classifiers_:
            first_cc = calibrated.calibrated_classifiers_[0]
            base_clf = first_cc.estimator if hasattr(first_cc, "estimator") else getattr(first_cc, "base_estimator", None)
        else:
            base_clf = calibrated.estimator if hasattr(calibrated, "estimator") else calibrated
            
        self._explainer = ReviewExplainer(vectorizer=vectorizer, classifier=base_clf)

        self._is_loaded = True
        logger.info("Inference pipeline ready")

    @property
    def is_loaded(self) -> bool:
        return self._is_loaded

    def predict(
        self,
        review_text: str,
        rating: Optional[float] = None,
        duplicate_similarity: float = 0.0,
    ) -> PredictionOutput:
        """
        Run the full inference pipeline on a single review.

        Args:
            review_text: Raw user-supplied review string
            rating: Optional star rating (1–5) for sentiment-rating consistency check
            duplicate_similarity: Pre-computed similarity score (from DuplicateDetector)
        """
        if not self._is_loaded:
            raise RuntimeError("Pipeline not loaded — call load() first")

        # Step 1: Preprocess
        preprocessed = self._preprocessor.preprocess(review_text)

        # Step 2: Predict with calibrated probability
        proba = self._pipeline.predict_proba([preprocessed.cleaned])[0]
        classes = self._pipeline.classes_  # e.g. ["CG", "OR"] or ["FAKE", "GENUINE"]

        # Map internal class labels to our standard labels
        label_map = {
            "CG": "FAKE", "OR": "GENUINE",
            "FAKE": "FAKE", "GENUINE": "GENUINE",
            "0": "FAKE", "1": "GENUINE",
        }

        # Determine prediction and confidence
        pred_idx = int(np.argmax(proba))
        raw_label = str(classes[pred_idx])
        prediction = label_map.get(raw_label, raw_label)
        confidence = float(proba[pred_idx])

        # Step 3: Sentiment
        sentiment = self._sentiment.analyse(review_text, rating)

        # Step 4: Explain
        explanation = self._explainer.explain(
            preprocessed=preprocessed,
            prediction=prediction,
            confidence=confidence,
            rating_mismatch=sentiment.rating_mismatch,
        )

        # Step 5: Trust score
        trust_score = self._trust_scorer.compute(
            prediction=prediction,
            confidence=confidence,
            preprocessed=preprocessed,
            sentiment=sentiment,
            duplicate_similarity=duplicate_similarity,
        )

        return PredictionOutput(
            prediction=prediction,
            confidence=round(confidence, 4),
            trust_score=trust_score,
            trust_label=TrustScorer.label(trust_score),
            sentiment=sentiment,
            explanation=explanation,
            preprocessed=preprocessed,
            word_count=preprocessed.word_count,
        )


# ── Module-level singleton ────────────────────────────────────────────────────
_pipeline_instance: Optional[InferencePipeline] = None


def get_inference_pipeline() -> InferencePipeline:
    """Return the module-level InferencePipeline singleton."""
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = InferencePipeline()
    return _pipeline_instance
