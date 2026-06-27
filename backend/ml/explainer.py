"""
Explainable AI module for ReviewGuard-AI.

Extracts human-readable explanations from the trained TF-IDF + LinearSVC model.

Approach:
  LinearSVC learns a weight vector W in TF-IDF feature space.
  For a given review, the features with the highest positive weights are the
  tokens that push the model toward predicting FAKE, and vice versa.

  We extract the top-N contributing tokens from the review's TF-IDF vector
  and cross-reference with the model's learned coefficients.

This avoids the dependency on LIME (which has compatibility issues with
recent scikit-learn) while being fully interpretable and fast.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC

from backend.ml.preprocessor import PreprocessedText

logger = logging.getLogger(__name__)


@dataclass
class Explanation:
    """Rich explanation output for a single prediction."""
    top_fake_keywords: List[str]         # Tokens pushing toward FAKE
    top_genuine_keywords: List[str]      # Tokens pushing toward GENUINE
    reasons: List[str]                   # Human-readable explanation sentences
    suspicious_flags: List[dict]         # Structured flags with severity
    rating_sentiment_mismatch: bool


class ReviewExplainer:
    """
    Generates model-driven + rule-based explanations for predictions.
    Must be initialised with the fitted vectorizer and classifier.
    """

    def __init__(
        self,
        vectorizer: TfidfVectorizer,
        classifier: LinearSVC,
        top_n: int = 8,
    ) -> None:
        self._vectorizer = vectorizer
        self._classifier = classifier
        self._top_n = top_n

        # Extract feature-level coefficients from LinearSVC
        # Shape: (1, n_features) for binary classification
        self._coef = classifier.coef_[0]  # positive = FAKE direction
        self._feature_names = np.array(vectorizer.get_feature_names_out())
        logger.info("ReviewExplainer initialised with %d features", len(self._feature_names))

    def explain(
        self,
        preprocessed: PreprocessedText,
        prediction: str,
        confidence: float,
        rating_mismatch: bool,
    ) -> Explanation:
        """
        Generate a full explanation for a single prediction.

        Args:
            preprocessed: Output from TextPreprocessor.preprocess()
            prediction: "FAKE" or "GENUINE"
            confidence: Model confidence 0.0–1.0
            rating_mismatch: Whether rating vs. sentiment mismatch was detected
        """
        fake_kws, genuine_kws = self._extract_keywords(preprocessed.cleaned)
        reasons = self._generate_reasons(preprocessed, prediction, confidence, rating_mismatch)
        flags = self._format_flags(preprocessed.suspicious_pattern_flags, rating_mismatch)

        return Explanation(
            top_fake_keywords=fake_kws,
            top_genuine_keywords=genuine_kws,
            reasons=reasons,
            suspicious_flags=flags,
            rating_sentiment_mismatch=rating_mismatch,
        )

    # ── Private ───────────────────────────────────────────────────────────────

    def _extract_keywords(self, cleaned_text: str) -> Tuple[List[str], List[str]]:
        """
        Find which tokens in this review most strongly influence the prediction.
        Uses the dot product of the review's TF-IDF vector with model coefficients.
        """
        if not cleaned_text.strip():
            return [], []

        try:
            tfidf_vec = self._vectorizer.transform([cleaned_text])
            # Element-wise contribution: weight_i × tfidf_score_i
            contributions = np.array(tfidf_vec.toarray()[0]) * self._coef

            # Get vocab indices present in this document
            nonzero_indices = tfidf_vec.nonzero()[1]
            if len(nonzero_indices) == 0:
                return [], []

            doc_contributions = contributions[nonzero_indices]
            doc_features = self._feature_names[nonzero_indices]

            # Sort by contribution value
            sorted_idx = np.argsort(doc_contributions)

            # Positive contribution → FAKE; Negative → GENUINE
            fake_indices = sorted_idx[-self._top_n:][::-1]
            genuine_indices = sorted_idx[: self._top_n]

            fake_kws = [
                doc_features[i]
                for i in fake_indices
                if doc_contributions[i] > 0
            ]
            genuine_kws = [
                doc_features[i]
                for i in genuine_indices
                if doc_contributions[i] < 0
            ]

            return fake_kws[: self._top_n], genuine_kws[: self._top_n]

        except Exception as e:
            logger.warning("Keyword extraction failed: %s", e)
            return [], []

    def _generate_reasons(
        self,
        preprocessed: PreprocessedText,
        prediction: str,
        confidence: float,
        rating_mismatch: bool,
    ) -> List[str]:
        """Compose human-readable reason sentences."""
        reasons: List[str] = []

        if prediction == "FAKE":
            if confidence > 0.85:
                reasons.append(
                    f"The model is highly confident ({confidence:.0%}) this review is computer-generated."
                )
            elif confidence > 0.65:
                reasons.append(
                    f"The model predicts this is a fake review with {confidence:.0%} confidence."
                )

            if preprocessed.promo_keyword_count >= 3:
                reasons.append(
                    f"Contains {preprocessed.promo_keyword_count} promotional or superlative words, "
                    "a pattern strongly associated with AI-generated fake reviews."
                )
            if preprocessed.generic_phrase_count >= 2:
                reasons.append(
                    "Multiple generic review phrases detected (e.g. 'highly recommend', 'fast shipping'), "
                    "which are frequently copy-pasted in fake reviews."
                )
            if preprocessed.repeated_word_ratio > 0.4:
                reasons.append(
                    f"Word repetition rate is high ({preprocessed.repeated_word_ratio:.0%}), "
                    "suggesting low lexical diversity typical of generated text."
                )
            if preprocessed.exclamation_count >= 3:
                reasons.append(
                    f"Uses {preprocessed.exclamation_count} exclamation marks — "
                    "excessive punctuation is a common fake review signal."
                )
            if preprocessed.word_count < 15:
                reasons.append(
                    "Very short review with little specific detail — "
                    "genuine reviews tend to describe actual usage experiences."
                )
        else:
            reasons.append(
                f"The model predicts this is a genuine review ({confidence:.0%} confidence)."
            )
            if preprocessed.word_count > 50:
                reasons.append(
                    "Review is detailed and substantial, consistent with authentic user feedback."
                )
            if preprocessed.repeated_word_ratio < 0.2:
                reasons.append("Good lexical diversity — text appears naturally written.")

        if rating_mismatch:
            reasons.append(
                "⚠️ Rating-sentiment mismatch detected: the star rating contradicts the emotional "
                "tone of the review text, which is a known fake review indicator."
            )

        return reasons

    def _format_flags(
        self, raw_flags: List[str], rating_mismatch: bool
    ) -> List[dict]:
        severity_map = {
            "Excessive exclamation marks": "medium",
            "Unusually high proportion of capital letters": "medium",
            "Heavy use of promotional / superlative language": "high",
            "Multiple generic review phrases detected": "high",
            "High word repetition (low lexical diversity)": "high",
            "Very short review — lacks detail": "medium",
            "Unusually long review — possible padding": "low",
            "Empty review text": "high",
        }

        flags = [
            {
                "flag": f,
                "description": f,
                "severity": severity_map.get(f, "low"),
            }
            for f in raw_flags
        ]

        if rating_mismatch:
            flags.append({
                "flag": "Rating-sentiment mismatch",
                "description": "Star rating is inconsistent with the emotional tone of the text",
                "severity": "high",
            })

        return flags
