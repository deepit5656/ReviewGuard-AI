"""
Trust Score calculator for ReviewGuard-AI.

The Trust Score (0–100) is a multi-signal composite metric designed to give
a holistic credibility assessment beyond a binary FAKE/GENUINE prediction.

Signal weights (total = 100 points):
  ┌──────────────────────────────────────────┬────────┐
  │ Signal                                   │ Weight │
  ├──────────────────────────────────────────┼────────┤
  │ Model confidence (genuine probability)   │   40   │
  │ Sentiment-rating consistency             │   20   │
  │ Review length quality                    │   15   │
  │ Lexical quality (promo/generic/repeat)   │   15   │
  │ No suspicious flags                      │   10   │
  └──────────────────────────────────────────┴────────┘

A score of 80+ indicates a high-trust genuine review.
A score below 40 indicates a very likely fake review.
"""
from __future__ import annotations

import logging
from typing import Optional

from backend.ml.preprocessor import PreprocessedText
from backend.ml.sentiment import SentimentResult
from backend.utils.helpers import clamp

logger = logging.getLogger(__name__)


class TrustScorer:
    """
    Computes a deterministic Trust Score given model output and extracted features.
    Stateless — no models loaded, no side effects.
    """

    # Score thresholds for UI labelling
    HIGH_TRUST = 75.0
    MEDIUM_TRUST = 50.0
    LOW_TRUST = 30.0

    def compute(
        self,
        prediction: str,
        confidence: float,
        preprocessed: PreprocessedText,
        sentiment: SentimentResult,
        duplicate_similarity: float = 0.0,
    ) -> float:
        """
        Compute and return Trust Score in [0, 100].

        Args:
            prediction: "FAKE" or "GENUINE"
            confidence: Model probability for the predicted class (0.0–1.0)
            preprocessed: Output from TextPreprocessor.preprocess()
            sentiment: Output from SentimentAnalyser.analyse()
            duplicate_similarity: Max cosine similarity to any other review (0.0–1.0)
        """
        score = 0.0

        # ── Signal 1: Model confidence toward GENUINE (max 40 pts) ───────────
        genuine_prob = confidence if prediction == "GENUINE" else (1.0 - confidence)
        score += genuine_prob * 40.0

        # ── Signal 2: Sentiment-rating consistency (max 20 pts) ──────────────
        if sentiment.rating_mismatch:
            if sentiment.mismatch_severity == "strong":
                score += 0.0
            else:  # mild
                score += 10.0
        else:
            score += 20.0

        # ── Signal 3: Review length quality (max 15 pts) ──────────────────────
        wc = preprocessed.word_count
        if 30 <= wc <= 300:
            score += 15.0
        elif 15 <= wc < 30 or 300 < wc <= 500:
            score += 8.0
        elif wc > 500:
            score += 4.0
        else:
            score += 0.0  # Very short (<15 words)

        # ── Signal 4: Lexical quality (max 15 pts) ────────────────────────────
        lexical_deductions = 0.0
        lexical_deductions += min(preprocessed.promo_keyword_count * 1.5, 6.0)
        lexical_deductions += min(preprocessed.generic_phrase_count * 2.0, 6.0)
        lexical_deductions += preprocessed.repeated_word_ratio * 6.0
        score += max(0.0, 15.0 - lexical_deductions)

        # ── Signal 5: Suspicious flags (max 10 pts) ───────────────────────────
        n_flags = len(preprocessed.suspicious_pattern_flags)
        score += max(0.0, 10.0 - n_flags * 3.0)

        # ── Duplicate penalty (up to -15 pts) ─────────────────────────────────
        if duplicate_similarity > 0.85:
            score -= 15.0
        elif duplicate_similarity > 0.7:
            score -= 8.0
        elif duplicate_similarity > 0.5:
            score -= 3.0

        return round(clamp(score), 1)

    @staticmethod
    def label(score: float) -> str:
        """Return a human-readable trust label for UI display."""
        if score >= TrustScorer.HIGH_TRUST:
            return "High Trust"
        if score >= TrustScorer.MEDIUM_TRUST:
            return "Moderate Trust"
        if score >= TrustScorer.LOW_TRUST:
            return "Low Trust"
        return "Very Low Trust"
