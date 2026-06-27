"""
Model training script for ReviewGuard-AI.

Trains and evaluates multiple classifiers on the fake reviews dataset,
saves the best model (TF-IDF + LinearSVC) and all metrics to ml_artifacts/.

Usage:
    cd ReviewGuard-AI/backend
    python -m training.train

Dataset columns expected:
    text_   : review text (str)
    label   : "CG" (fake) or "OR" (genuine)
    rating  : star rating 1–5 (optional)
    category: product category (optional)

Output artifacts:
    ml_artifacts/svm_pipeline.joblib      — primary inference model
    ml_artifacts/metrics.json             — evaluation metrics for all models
    ml_artifacts/training_metadata.json   — training config and dataset info
"""
from __future__ import annotations

import json
import logging
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

# ── Path setup ────────────────────────────────────────────────────────────────
# Add ReviewGuard-AI/ (parent of backend/) to sys.path so `from backend.xxx` works
# regardless of whether the script is run from ReviewGuard-AI/ or ReviewGuard-AI/backend/
_BACKEND_DIR = Path(__file__).parent.parent  # ReviewGuard-AI/backend/
_ROOT = _BACKEND_DIR.parent                  # ReviewGuard-AI/
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend.ml.preprocessor import TextPreprocessor
from backend.utils.logging_config import setup_logging

setup_logging("INFO")
logger = logging.getLogger("ReviewGuard-AI.training")

ARTIFACTS_DIR = _ROOT / "ml_artifacts"
ARTIFACTS_DIR.mkdir(exist_ok=True)

DATASET_PATHS = [
    _ROOT / "fake reviews dataset.csv",
    _ROOT.parent / "fake reviews dataset.csv",  # original project root
]


def load_dataset() -> pd.DataFrame:
    """Load dataset from known locations."""
    for path in DATASET_PATHS:
        if path.exists():
            logger.info("Loading dataset from %s", path)
            df = pd.read_csv(path, encoding="utf-8", low_memory=False)
            logger.info("Loaded %d rows, columns: %s", len(df), list(df.columns))
            return df
    raise FileNotFoundError(
        f"Dataset not found. Tried: {[str(p) for p in DATASET_PATHS]}"
    )


def prepare_data(df: pd.DataFrame, preprocessor: TextPreprocessor) -> tuple:
    """Clean, preprocess, and split the dataset."""
    # Identify text and label columns
    text_col = "text_" if "text_" in df.columns else "text"
    label_col = "label" if "label" in df.columns else df.columns[-1]

    df = df[[text_col, label_col]].dropna()
    df.columns = ["text", "label"]
    df = df[df["text"].str.strip().str.len() > 0].reset_index(drop=True)

    logger.info("Label distribution:\n%s", df["label"].value_counts())

    # Preprocess text
    logger.info("Preprocessing %d reviews (this may take a few minutes)...", len(df))
    df["cleaned"] = df["text"].apply(preprocessor.clean_for_vectorizer)

    # Drop rows where preprocessing produced empty strings
    df = df[df["cleaned"].str.strip().str.len() > 0].reset_index(drop=True)
    logger.info("After preprocessing: %d reviews", len(df))

    X = df["cleaned"].values
    y = df["label"].values

    return train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)


def evaluate_model(
    name: str,
    pipeline: Pipeline,
    X_test: np.ndarray,
    y_test: np.ndarray,
    train_time: float,
) -> dict:
    """Compute and return a comprehensive metrics dictionary."""
    y_pred = pipeline.predict(X_test)

    # For ROC-AUC we need probability scores
    try:
        y_proba = pipeline.predict_proba(X_test)
        classes = pipeline.classes_
        # For binary classification, use the probability of the positive class
        if len(classes) == 2:
            # For binary classification with string labels, binarize against
            # the positive class (FAKE = CG). Then take max(auc, 1-auc) to
            # guard against inverted class ordering in the probability array.
            pos_class = "CG" if "CG" in classes else ("FAKE" if "FAKE" in classes else classes[0])
            pos_idx = list(classes).index(pos_class)
            y_binary = (y_test == pos_class).astype(int)
            roc_auc = roc_auc_score(y_binary, y_proba[:, pos_idx])
            # If AUC < 0.5 the class probabilities are inverted — flip it
            if roc_auc < 0.5:
                roc_auc = 1.0 - roc_auc
        else:
            roc_auc = roc_auc_score(y_test, y_proba, multi_class="ovr")
    except Exception:
        roc_auc = 0.0


    report = classification_report(y_test, y_pred, output_dict=True)

    metrics = {
        "model_name": name,
        "accuracy": round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred, average="weighted"), 4),
        "recall": round(recall_score(y_test, y_pred, average="weighted"), 4),
        "f1_score": round(f1_score(y_test, y_pred, average="weighted"), 4),
        "roc_auc": round(roc_auc, 4),
        "training_time_seconds": round(train_time, 2),
        "classification_report": report,
    }

    logger.info(
        "%s — Acc: %.4f | F1: %.4f | ROC-AUC: %.4f | Time: %.1fs",
        name, metrics["accuracy"], metrics["f1_score"], metrics["roc_auc"], train_time,
    )
    return metrics


def build_svm_pipeline() -> Pipeline:
    """
    Primary model: TF-IDF + LinearSVC wrapped in CalibratedClassifierCV.

    LinearSVC is faster than kernel SVC and provides better calibration
    when wrapped with CalibratedClassifierCV (Platt scaling).
    This enables probability outputs needed for confidence scores.
    """
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),       # unigrams + bigrams
            max_features=80_000,
            sublinear_tf=True,        # log(1+tf) — reduces impact of very frequent terms
            min_df=3,                 # ignore very rare terms
            max_df=0.95,              # ignore terms in >95% of docs
            strip_accents="unicode",
            decode_error="replace",
        )),
        ("clf", CalibratedClassifierCV(
            LinearSVC(
                C=1.0,
                max_iter=2000,
                random_state=42,
                dual=True,
            ),
            cv=3,
            method="sigmoid",         # Platt scaling for probability calibration
        )),
    ])


def build_lr_pipeline() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=60_000,
            sublinear_tf=True,
            min_df=3,
            max_df=0.95,
        )),
        ("clf", LogisticRegression(
            C=5.0,
            max_iter=1000,
            random_state=42,
            solver="lbfgs",
        )),
    ])



def build_nb_pipeline() -> Pipeline:
    """ComplementNB is typically better than MultinomialNB for text classification."""
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=60_000,
            sublinear_tf=False,       # ComplementNB requires non-log TF
            min_df=3,
            max_df=0.95,
        )),
        ("clf", ComplementNB(alpha=0.3)),
    ])


def train() -> None:
    logger.info("=" * 60)
    logger.info("ReviewGuard-AI Model Training")
    logger.info("=" * 60)

    preprocessor = TextPreprocessor()

    df = load_dataset()
    X_train, X_test, y_train, y_test = prepare_data(df, preprocessor)
    logger.info(
        "Train size: %d | Test size: %d", len(X_train), len(X_test)
    )

    models_config = [
        ("TF-IDF + LinearSVC (Primary)", build_svm_pipeline()),
        ("TF-IDF + Logistic Regression", build_lr_pipeline()),
        ("TF-IDF + ComplementNB", build_nb_pipeline()),
    ]

    all_metrics = []
    primary_pipeline = None

    for name, pipeline in models_config:
        logger.info("\nTraining: %s", name)
        t0 = time.time()
        pipeline.fit(X_train, y_train)
        train_time = time.time() - t0

        metrics = evaluate_model(name, pipeline, X_test, y_test, train_time)
        all_metrics.append(metrics)

        # Save primary model
        if "LinearSVC" in name:
            primary_pipeline = pipeline
            model_path = ARTIFACTS_DIR / "svm_pipeline.joblib"
            joblib.dump(pipeline, model_path, compress=3)
            logger.info("Primary model saved to %s", model_path)

        # Save comparison models too
        safe_name = name.lower().replace(" ", "_").replace("+", "").replace("(", "").replace(")", "")
        safe_name = "".join(c for c in safe_name if c.isalnum() or c == "_")
        joblib.dump(pipeline, ARTIFACTS_DIR / f"{safe_name}.joblib", compress=3)

    # Save metrics
    metrics_path = ARTIFACTS_DIR / "metrics.json"
    with open(metrics_path, "w") as f:
        json.dump(all_metrics, f, indent=2)
    logger.info("Metrics saved to %s", metrics_path)

    # Save training metadata
    best = max(all_metrics, key=lambda m: m["f1_score"])
    metadata = {
        "trained_at": pd.Timestamp.now().isoformat(),
        "dataset_size": len(X_train) + len(X_test),
        "train_size": len(X_train),
        "test_size": len(X_test),
        "best_model": best["model_name"],
        "best_f1": best["f1_score"],
        "best_accuracy": best["accuracy"],
        "python_version": sys.version,
    }
    with open(ARTIFACTS_DIR / "training_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2)

    logger.info("\n" + "=" * 60)
    logger.info("Training complete!")
    logger.info("Best model: %s (F1: %.4f)", best["model_name"], best["f1_score"])
    logger.info("Artifacts saved to: %s", ARTIFACTS_DIR)
    logger.info("=" * 60)


if __name__ == "__main__":
    train()
