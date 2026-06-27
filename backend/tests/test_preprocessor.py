"""Tests for the TextPreprocessor module."""
from __future__ import annotations

import pytest
from backend.ml.preprocessor import TextPreprocessor


@pytest.fixture
def preprocessor() -> TextPreprocessor:
    return TextPreprocessor()


def test_basic_cleaning(preprocessor: TextPreprocessor) -> None:
    result = preprocessor.preprocess("This is a GREAT product!! I love it.")
    assert result.cleaned  # not empty
    assert "great" in result.cleaned or "product" in result.cleaned


def test_stopword_removal(preprocessor: TextPreprocessor) -> None:
    result = preprocessor.preprocess("This is the best product I have ever used")
    tokens = result.tokens
    stopwords_in_result = [t for t in tokens if t in {"this", "is", "the", "i", "have"}]
    assert len(stopwords_in_result) == 0


def test_exclamation_count(preprocessor: TextPreprocessor) -> None:
    result = preprocessor.preprocess("Amazing! Best ever! Buy now! Wow!")
    assert result.exclamation_count == 4


def test_short_review_flag(preprocessor: TextPreprocessor) -> None:
    result = preprocessor.preprocess("Great product.")
    assert any("short" in f.lower() for f in result.suspicious_pattern_flags)


def test_promo_keyword_detection(preprocessor: TextPreprocessor) -> None:
    text = "This is an amazing, fantastic, incredible product. Absolutely perfect!"
    result = preprocessor.preprocess(text)
    assert result.promo_keyword_count >= 3


def test_empty_text(preprocessor: TextPreprocessor) -> None:
    result = preprocessor.preprocess("")
    assert result.word_count == 0
    assert result.cleaned == ""
    assert any("empty" in f.lower() for f in result.suspicious_pattern_flags)


def test_repeated_word_ratio(preprocessor: TextPreprocessor) -> None:
    text = "buy buy buy buy buy great great great great"
    result = preprocessor.preprocess(text)
    assert result.repeated_word_ratio > 0.3


def test_caps_ratio(preprocessor: TextPreprocessor) -> None:
    result = preprocessor.preprocess("THIS IS ALL CAPS TEXT THAT LOOKS SPAMMY")
    assert result.caps_ratio > 0.5


def test_clean_for_vectorizer(preprocessor: TextPreprocessor) -> None:
    cleaned = preprocessor.clean_for_vectorizer("The best product I've ever bought!!!")
    assert isinstance(cleaned, str)
    assert len(cleaned) > 0
