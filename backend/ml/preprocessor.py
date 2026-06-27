"""
Text preprocessing pipeline for ReviewGuard-AI.

Implements a production-grade, reusable preprocessor that:
  - Normalises text (lowercase, punctuation, whitespace)
  - Removes stopwords with NLTK
  - Lemmatises tokens (WordNetLemmatizer — better than stemming for XAI)
  - Extracts suspicious linguistic patterns as binary features
  - Caches the stopword set for performance

This replaces the fragmented, in-notebook preprocessing from the original project.
"""
from __future__ import annotations

import re
import string
import logging
from dataclasses import dataclass, field
from functools import lru_cache
from typing import List

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

logger = logging.getLogger(__name__)

# Download required NLTK assets once (no-op if already downloaded)
for _pkg in ["punkt", "punkt_tab", "stopwords", "wordnet", "omw-1.4", "averaged_perceptron_tagger"]:
    try:
        nltk.download(_pkg, quiet=True)
    except Exception:
        pass


@lru_cache(maxsize=1)
def _get_stopwords() -> frozenset:
    return frozenset(stopwords.words("english"))


# Promotional / spammy keyword dictionary
PROMO_KEYWORDS = frozenset([
    "amazing", "incredible", "awesome", "fantastic", "wonderful",
    "perfect", "best", "love", "great", "excellent", "outstanding",
    "superb", "phenomenal", "unbelievable", "extraordinary", "fabulous",
    "must buy", "highly recommend", "five stars", "10/10", "must have",
    "life changing", "game changer",
])

# Generic filler phrases common in fake reviews
GENERIC_PHRASES = [
    r"i (highly )?recommend",
    r"(best|great|amazing) (product|purchase|buy)",
    r"(exactly|just) (as|what) (described|expected|advertised)",
    r"fast (shipping|delivery|arrived)",
    r"would (definitely|certainly) buy again",
    r"five stars?",
    r"could not be (happier|more pleased)",
]
GENERIC_PHRASE_RE = re.compile("|".join(GENERIC_PHRASES), re.IGNORECASE)


@dataclass
class PreprocessedText:
    """Container for a preprocessed review and its extracted features."""
    cleaned: str                        # for ML vectorisation
    tokens: List[str]                   # lemmatised tokens
    word_count: int
    avg_word_length: float
    exclamation_count: int
    caps_ratio: float
    promo_keyword_count: int
    generic_phrase_count: int
    repeated_word_ratio: float
    punctuation_density: float
    digit_ratio: float
    suspicious_pattern_flags: List[str] = field(default_factory=list)


class TextPreprocessor:
    """
    Stateless text preprocessor — safe to use across threads.
    Call `preprocess(text)` to get a PreprocessedText object.
    """

    def __init__(self) -> None:
        self._lemmatizer = WordNetLemmatizer()
        self._stopwords = _get_stopwords()

    def preprocess(self, text: str) -> PreprocessedText:
        """Full preprocessing pipeline — returns a rich PreprocessedText."""
        if not text or not text.strip():
            return self._empty_result()

        original = text.strip()

        # ── Feature extraction on raw text (before cleaning) ─────────────────
        exclamation_count = original.count("!")
        caps_ratio = self._caps_ratio(original)
        promo_count = self._count_promo_keywords(original)
        generic_count = len(GENERIC_PHRASE_RE.findall(original))
        digit_ratio = self._digit_ratio(original)

        # ── Normalise text ────────────────────────────────────────────────────
        text_lower = original.lower()
        no_punct = text_lower.translate(str.maketrans("", "", string.punctuation))
        no_digits = re.sub(r"\d+", "", no_punct)
        no_extra_spaces = re.sub(r"\s+", " ", no_digits).strip()

        # ── Tokenise ──────────────────────────────────────────────────────────
        tokens = word_tokenize(no_extra_spaces)

        # ── Remove stopwords + lemmatise ──────────────────────────────────────
        clean_tokens = [
            self._lemmatizer.lemmatize(tok)
            for tok in tokens
            if tok not in self._stopwords and len(tok) > 1
        ]

        cleaned = " ".join(clean_tokens)
        word_count = len(clean_tokens)

        # ── Structural features ───────────────────────────────────────────────
        avg_word_len = (
            sum(len(t) for t in clean_tokens) / word_count if word_count else 0.0
        )
        repeated_ratio = self._repeated_word_ratio(clean_tokens)
        punct_density = self._punctuation_density(original)

        # ── Flag suspicious patterns ──────────────────────────────────────────
        flags = self._extract_flags(
            original, exclamation_count, caps_ratio,
            promo_count, generic_count, repeated_ratio, word_count
        )

        return PreprocessedText(
            cleaned=cleaned,
            tokens=clean_tokens,
            word_count=word_count,
            avg_word_length=round(avg_word_len, 2),
            exclamation_count=exclamation_count,
            caps_ratio=round(caps_ratio, 3),
            promo_keyword_count=promo_count,
            generic_phrase_count=generic_count,
            repeated_word_ratio=round(repeated_ratio, 3),
            punctuation_density=round(punct_density, 3),
            digit_ratio=round(digit_ratio, 3),
            suspicious_pattern_flags=flags,
        )

    def clean_for_vectorizer(self, text: str) -> str:
        """Lightweight cleaning for training — returns cleaned string only."""
        return self.preprocess(text).cleaned

    # ── Private helpers ───────────────────────────────────────────────────────

    def _caps_ratio(self, text: str) -> float:
        alpha_chars = [c for c in text if c.isalpha()]
        if not alpha_chars:
            return 0.0
        return sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)

    def _digit_ratio(self, text: str) -> float:
        if not text:
            return 0.0
        return sum(1 for c in text if c.isdigit()) / len(text)

    def _count_promo_keywords(self, text: str) -> int:
        text_lower = text.lower()
        return sum(1 for kw in PROMO_KEYWORDS if kw in text_lower)

    def _repeated_word_ratio(self, tokens: List[str]) -> float:
        if not tokens:
            return 0.0
        unique = len(set(tokens))
        return 1.0 - (unique / len(tokens))

    def _punctuation_density(self, text: str) -> float:
        if not text:
            return 0.0
        return sum(1 for c in text if c in string.punctuation) / len(text)

    def _extract_flags(
        self,
        text: str,
        exclamation_count: int,
        caps_ratio: float,
        promo_count: int,
        generic_count: int,
        repeated_ratio: float,
        word_count: int,
    ) -> List[str]:
        flags = []
        if exclamation_count >= 3:
            flags.append("Excessive exclamation marks")
        if caps_ratio > 0.3:
            flags.append("Unusually high proportion of capital letters")
        if promo_count >= 3:
            flags.append("Heavy use of promotional / superlative language")
        if generic_count >= 2:
            flags.append("Multiple generic review phrases detected")
        if repeated_ratio > 0.4:
            flags.append("High word repetition (low lexical diversity)")
        if word_count < 15:
            flags.append("Very short review — lacks detail")
        if word_count > 500:
            flags.append("Unusually long review — possible padding")
        return flags

    def _empty_result(self) -> PreprocessedText:
        return PreprocessedText(
            cleaned="",
            tokens=[],
            word_count=0,
            avg_word_length=0.0,
            exclamation_count=0,
            caps_ratio=0.0,
            promo_keyword_count=0,
            generic_phrase_count=0,
            repeated_word_ratio=0.0,
            punctuation_density=0.0,
            digit_ratio=0.0,
            suspicious_pattern_flags=["Empty review text"],
        )
