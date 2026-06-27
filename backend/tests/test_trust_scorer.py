"""Tests for TrustScorer and SentimentAnalyser."""
from __future__ import annotations

import pytest
from backend.ml.preprocessor import TextPreprocessor
from backend.ml.sentiment import SentimentAnalyser
from backend.ml.trust_scorer import TrustScorer


@pytest.fixture
def scorer() -> TrustScorer:
    return TrustScorer()


@pytest.fixture
def preprocessor() -> TextPreprocessor:
    return TextPreprocessor()


@pytest.fixture
def sentiment_analyser() -> SentimentAnalyser:
    return SentimentAnalyser()


class TestTrustScorer:
    def test_genuine_high_quality_review_gets_high_score(
        self, scorer: TrustScorer, preprocessor: TextPreprocessor, sentiment_analyser: SentimentAnalyser
    ) -> None:
        text = (
            "I purchased this laptop for work and have been using it daily for three months. "
            "The battery lasts about 8 hours, which is perfect for my commute. "
            "The keyboard feels premium and typing is comfortable over long sessions. "
            "Performance is smooth for my tasks — video editing and document work. "
            "The only downside is that the webcam is mediocre in low light."
        )
        preprocessed = preprocessor.preprocess(text)
        sentiment = sentiment_analyser.analyse(text, rating=4.0)
        score = scorer.compute("GENUINE", 0.90, preprocessed, sentiment)
        assert score >= 60, f"Expected high trust score, got {score}"

    def test_fake_review_gets_low_score(
        self, scorer: TrustScorer, preprocessor: TextPreprocessor, sentiment_analyser: SentimentAnalyser
    ) -> None:
        text = "Amazing! Best product ever! Highly recommend! Five stars! Must buy!"
        preprocessed = preprocessor.preprocess(text)
        sentiment = sentiment_analyser.analyse(text, rating=5.0)
        score = scorer.compute("FAKE", 0.92, preprocessed, sentiment)
        assert score < 40, f"Expected low trust score, got {score}"

    def test_rating_mismatch_reduces_score(
        self, scorer: TrustScorer, preprocessor: TextPreprocessor, sentiment_analyser: SentimentAnalyser
    ) -> None:
        text = "Terrible product. Broke after one day. Very disappointed."
        preprocessed = preprocessor.preprocess(text)
        # Negative text with 5-star rating — strong mismatch
        sentiment_mismatch = sentiment_analyser.analyse(text, rating=5.0)
        sentiment_ok = sentiment_analyser.analyse(text, rating=1.0)
        score_mismatch = scorer.compute("GENUINE", 0.6, preprocessed, sentiment_mismatch)
        score_ok = scorer.compute("GENUINE", 0.6, preprocessed, sentiment_ok)
        assert score_mismatch < score_ok

    def test_score_is_clamped_to_0_100(
        self, scorer: TrustScorer, preprocessor: TextPreprocessor, sentiment_analyser: SentimentAnalyser
    ) -> None:
        text = "ok"
        preprocessed = preprocessor.preprocess(text)
        sentiment = sentiment_analyser.analyse(text)
        score = scorer.compute("FAKE", 1.0, preprocessed, sentiment, duplicate_similarity=1.0)
        assert 0.0 <= score <= 100.0

    def test_label_high_trust(self, scorer: TrustScorer) -> None:
        assert TrustScorer.label(80) == "High Trust"

    def test_label_very_low_trust(self, scorer: TrustScorer) -> None:
        assert TrustScorer.label(15) == "Very Low Trust"


class TestSentimentAnalyser:
    def test_positive_review(self, sentiment_analyser: SentimentAnalyser) -> None:
        result = sentiment_analyser.analyse("This product is absolutely wonderful! Love it!")
        assert result.label == "POSITIVE"
        assert result.compound > 0

    def test_negative_review(self, sentiment_analyser: SentimentAnalyser) -> None:
        result = sentiment_analyser.analyse("Terrible quality. Broke after one day. Waste of money.")
        assert result.label == "NEGATIVE"
        assert result.compound < 0

    def test_rating_mismatch_detection(self, sentiment_analyser: SentimentAnalyser) -> None:
        # Negative text, 5-star rating
        result = sentiment_analyser.analyse(
            "Horrible product, broke immediately, very disappointing.", rating=5.0
        )
        assert result.rating_mismatch is True
        assert result.mismatch_severity in ("mild", "strong")

    def test_consistent_rating_no_mismatch(self, sentiment_analyser: SentimentAnalyser) -> None:
        result = sentiment_analyser.analyse("Great product! Love it!", rating=5.0)
        assert result.rating_mismatch is False
