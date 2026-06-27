"""
Sentiment analysis module using VADER (Valence Aware Dictionary and sEntiment Reasoner).

VADER is ideal for product reviews because it:
  - Is trained on social media / short informal text
  - Handles capitalization, punctuation emphasis, and emoticons natively
  - Runs in microseconds (no model loading latency)
  - Returns a compound score in [-1, 1] suitable for trust scoring

Additionally provides rating-sentiment consistency detection:
  - A 5-star review with negative sentiment is a strong fake signal
  - A 1-star review with positive sentiment is equally suspicious
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer

logger = logging.getLogger(__name__)

# Download VADER lexicon once
try:
    nltk.download("vader_lexicon", quiet=True)
except Exception:
    pass


@dataclass
class SentimentResult:
    label: str          # "POSITIVE" | "NEGATIVE" | "NEUTRAL"
    compound: float     # VADER compound score -1.0 to +1.0
    positive: float
    negative: float
    neutral: float
    rating_mismatch: bool
    mismatch_severity: str  # "none" | "mild" | "strong"


class SentimentAnalyser:
    """
    Wrapper around VADER with rating consistency analysis.
    Thread-safe — the underlying SIA is read-only after construction.
    """

    _POSITIVE_THRESHOLD = 0.05
    _NEGATIVE_THRESHOLD = -0.05

    def __init__(self) -> None:
        self._sia = SentimentIntensityAnalyzer()

    def analyse(self, text: str, rating: Optional[float] = None) -> SentimentResult:
        """
        Analyse sentiment of `text` and optionally check consistency with `rating`.

        Args:
            text: Raw review text (no preprocessing needed — VADER prefers raw text)
            rating: Numeric star rating 1–5, or None if unavailable
        """
        scores = self._sia.polarity_scores(text)
        compound = scores["compound"]

        label = self._compound_to_label(compound)
        rating_mismatch, mismatch_severity = self._check_rating_consistency(
            label, compound, rating
        )

        return SentimentResult(
            label=label,
            compound=round(compound, 4),
            positive=round(scores["pos"], 4),
            negative=round(scores["neg"], 4),
            neutral=round(scores["neu"], 4),
            rating_mismatch=rating_mismatch,
            mismatch_severity=mismatch_severity,
        )

    def _compound_to_label(self, compound: float) -> str:
        if compound >= self._POSITIVE_THRESHOLD:
            return "POSITIVE"
        if compound <= self._NEGATIVE_THRESHOLD:
            return "NEGATIVE"
        return "NEUTRAL"

    def _check_rating_consistency(
        self,
        sentiment_label: str,
        compound: float,
        rating: Optional[float],
    ) -> tuple[bool, str]:
        """
        Detect mismatches between star rating and text sentiment.
        Returns (is_mismatch, severity).
        """
        if rating is None:
            return False, "none"

        # Strong mismatch: 4-5 stars + clearly negative, or 1-2 stars + clearly positive
        if rating >= 4.0 and compound <= -0.3:
            return True, "strong"
        if rating <= 2.0 and compound >= 0.3:
            return True, "strong"

        # Mild mismatch: moderate inconsistency
        if rating >= 4.0 and compound <= -0.05:
            return True, "mild"
        if rating <= 2.0 and compound >= 0.05:
            return True, "mild"

        return False, "none"
