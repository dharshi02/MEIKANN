"""
Train and evaluate MEIKANN's scam detection ML models.
Produces:
  - backend/ml/model.joblib (binary + multiclass pipelines + metadata)
  - backend/ml/metrics.json (cross-validation evaluation metrics)
"""

import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, Pipeline

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from data.training_data import RAW_SAMPLES

MODEL_PATH = os.path.join(BASE_DIR, "ml", "model.joblib")
METRICS_PATH = os.path.join(BASE_DIR, "ml", "metrics.json")


def preprocess_text(text: str) -> str:
    """Normalize text while preserving multilingual scripts (Tamil, Hindi, English) and scam cues."""
    if not text:
        return ""
    s = text.lower().strip()
    # Replace full URLs with descriptive cue tokens plus keep domain text
    def _url_repl(match):
        url = match.group(0)
        return f" __url__ {url} "

    s = re.sub(r"https?://\S+|www\.\S+", _url_repl, s)
    # Normalize currency expressions
    s = re.sub(r"(?:rs\.?|inr|₹)\s*[\d,]+(?:\.\d+)?", " __money__ ", s)
    s = re.sub(r"\$\s*[\d,]+(?:\.\d+)?", " __money__ ", s)
    # Normalize 10+ digit phone numbers
    s = re.sub(r"(?:\+?\d[\d\s\-]{8,14}\d)", " __phone__ ", s)
    # Normalize 4-8 digit codes
    s = re.sub(r"\b\d{4,8}\b", " __code__ ", s)
    # Collapse whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s


def build_feature_union() -> FeatureUnion:
    """Combine word n-grams and character n-grams for robust English, Tamil, Hindi & URL analysis."""
    return FeatureUnion([
        (
            "word_tfidf",
            TfidfVectorizer(
                ngram_range=(1, 3),
                sublinear_tf=True,
                min_df=1,
                max_features=12000,
                token_pattern=r"(?u)\b\w+\b",
            ),
        ),
        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 5),
                sublinear_tf=True,
                min_df=1,
                max_features=20000,
            ),
        ),
    ])


def build_binary_pipeline() -> Pipeline:
    return Pipeline([
        ("features", build_feature_union()),
        (
            "clf",
            LogisticRegression(
                C=3.0,
                max_iter=2000,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ])


def build_multiclass_pipeline() -> Pipeline:
    return Pipeline([
        ("features", build_feature_union()),
        (
            "clf",
            LogisticRegression(
                C=3.5,
                max_iter=2000,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ])


def train_and_save():
    texts_raw = [t for _, t in RAW_SAMPLES]
    texts = [preprocess_text(t) for t in texts_raw]
    categories = [c for c, _ in RAW_SAMPLES]
    binary_labels = np.array([0 if c == "genuine" else 1 for c in categories])

    skf_bin = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    bin_model_cv = build_binary_pipeline()
    bin_preds_cv = cross_val_predict(bin_model_cv, texts, binary_labels, cv=skf_bin)

    bin_metrics = {
        "accuracy": round(float(accuracy_score(binary_labels, bin_preds_cv)), 4),
        "precision": round(float(precision_score(binary_labels, bin_preds_cv, zero_division=0)), 4),
        "recall": round(float(recall_score(binary_labels, bin_preds_cv, zero_division=0)), 4),
        "f1": round(float(f1_score(binary_labels, bin_preds_cv, zero_division=0)), 4),
    }

    skf_multi = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    multi_model_cv = build_multiclass_pipeline()
    multi_preds_cv = cross_val_predict(multi_model_cv, texts, categories, cv=skf_multi)

    multi_metrics = {
        "accuracy": round(float(accuracy_score(categories, multi_preds_cv)), 4),
        "macro_f1": round(float(f1_score(categories, multi_preds_cv, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(categories, multi_preds_cv, average="weighted", zero_division=0)), 4),
        "report": classification_report(categories, multi_preds_cv, output_dict=True, zero_division=0),
    }

    # Fit final models on full dataset
    binary_pipeline = build_binary_pipeline()
    binary_pipeline.fit(texts, binary_labels)

    multiclass_pipeline = build_multiclass_pipeline()
    multiclass_pipeline.fit(texts, categories)

    class_counts = dict(Counter(categories))
    artifact = {
        "binary_model": binary_pipeline,
        "multiclass_model": multiclass_pipeline,
        "classes": list(multiclass_pipeline.classes_),
        "version": "1.0.0",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "sample_count": len(RAW_SAMPLES),
        "class_counts": class_counts,
        "note": "Experimental TF-IDF + LogisticRegression classifier trained on curated English, Tamil, and Hindi scam/genuine samples. Scores are model-based assessments, not guaranteed fraud probabilities.",
    }

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)

    metrics_payload = {
        "version": "1.0.0",
        "trained_at": artifact["trained_at"],
        "sample_count": len(RAW_SAMPLES),
        "class_counts": class_counts,
        "binary_cv_5fold": bin_metrics,
        "multiclass_cv_5fold": multi_metrics,
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    print(f"Saved model to {MODEL_PATH}")
    print(f"Samples: {len(RAW_SAMPLES)} | Classes: {len(class_counts)}")
    print(f"Binary 5-fold CV: {bin_metrics}")
    print(f"Multiclass 5-fold CV accuracy={multi_metrics['accuracy']}, macro_f1={multi_metrics['macro_f1']}, weighted_f1={multi_metrics['weighted_f1']}")


if __name__ == "__main__":
    train_and_save()
