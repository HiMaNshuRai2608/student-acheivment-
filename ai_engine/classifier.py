"""
Supervised achievement classifier.

TF-IDF (word 1-2 grams) + linear model, benchmarked with stratified 5-fold
cross-validation across Logistic Regression, LinearSVC and Multinomial Naive Bayes.
Logistic Regression is deployed because it gives calibrated class probabilities
(needed for confidence scores and explanations).

The model can be retrained with faculty-approved records from the database, so it
keeps learning from verified institutional data.
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold, cross_validate, cross_val_predict
from sklearn.metrics import confusion_matrix, classification_report

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_PATH = os.path.join(BASE_DIR, "datasets", "achievements_train.csv")
MODEL_PATH = os.path.join(BASE_DIR, "models", "achievement_classifier.pkl")
METRICS_PATH = os.path.join(BASE_DIR, "models", "model_metrics.json")
BENCHMARK_PATH = os.path.join(BASE_DIR, "models", "model_comparison.json")

CATEGORIES = [
    "Hackathon", "Competition", "Research Publication", "Patent",
    "Certification", "Internship", "Project", "Sports",
    "Leadership", "Extracurricular", "Other",
]

PRIMARY_ALGORITHM = "Logistic Regression"

_model_cache: Dict[str, Any] = {"mtime": None, "pipeline": None}


def _vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
        max_features=4000,
        stop_words="english",
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9_\-]+\b",
    )


def _algorithms() -> Dict[str, Any]:
    return {
        "Logistic Regression": LogisticRegression(C=8.0, max_iter=2000, class_weight="balanced", random_state=42),
        "Linear SVM": LinearSVC(C=1.0, max_iter=5000, random_state=42),
        "Naive Bayes": MultinomialNB(alpha=0.1),
    }


def load_training_data(extra_samples: Optional[List[Dict[str, str]]] = None) -> pd.DataFrame:
    df = pd.read_csv(DATASET_PATH, encoding="utf-8-sig")[["text", "category"]]
    df["source"] = "dataset"
    if extra_samples:
        extra = pd.DataFrame(extra_samples)[["text", "category"]]
        extra["source"] = "verified"
        df = pd.concat([df, extra], ignore_index=True)
    df["text"] = df["text"].fillna("").astype(str)
    df = df[df["category"].isin(CATEGORIES) & (df["text"].str.strip() != "")]
    return df.drop_duplicates(subset=["text"]).reset_index(drop=True)


def benchmark_and_train_models(extra_samples: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
    """
    Benchmarks all algorithms with stratified 5-fold CV, then fits the primary
    model on all data and saves it. Returns the metrics report.
    """
    df = load_training_data(extra_samples)
    X, y = df["text"], df["category"]
    min_class = int(y.value_counts().min())
    cv = StratifiedKFold(n_splits=max(2, min(5, min_class)), shuffle=True, random_state=42)

    comparison = {}
    for name, clf in _algorithms().items():
        pipe = Pipeline([("tfidf", _vectorizer()), ("clf", clf)])
        scores = cross_validate(pipe, X, y, cv=cv, scoring=["accuracy", "f1_macro", "precision_macro", "recall_macro"])
        comparison[name] = {
            "accuracy": round(float(scores["test_accuracy"].mean()) * 100, 2),
            "accuracy_std": round(float(scores["test_accuracy"].std()) * 100, 2),
            "f1_macro": round(float(scores["test_f1_macro"].mean()) * 100, 2),
            "precision_macro": round(float(scores["test_precision_macro"].mean()) * 100, 2),
            "recall_macro": round(float(scores["test_recall_macro"].mean()) * 100, 2),
        }

    primary = Pipeline([("tfidf", _vectorizer()), ("clf", _algorithms()[PRIMARY_ALGORITHM])])
    y_pred = cross_val_predict(clone(primary), X, y, cv=cv)
    report = classification_report(y, y_pred, labels=CATEGORIES, output_dict=True, zero_division=0)
    cm = confusion_matrix(y, y_pred, labels=CATEGORIES).tolist()

    primary.fit(X, y)
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(primary, MODEL_PATH)
    _model_cache["mtime"] = None  # force reload

    metrics = {
        "algorithm": PRIMARY_ALGORITHM,
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "evaluation": f"Stratified {cv.get_n_splits()}-fold cross-validation",
        "total_samples": int(len(df)),
        "dataset_samples": int((df["source"] == "dataset").sum()),
        "verified_samples": int((df["source"] == "verified").sum()),
        "class_counts": {c: int((y == c).sum()) for c in CATEGORIES},
        "categories": CATEGORIES,
        "algorithms": comparison,
        "confusion_matrix": cm,
        "per_class": {c: {"precision": round(report[c]["precision"] * 100, 1),
                          "recall": round(report[c]["recall"] * 100, 1),
                          "f1": round(report[c]["f1-score"] * 100, 1),
                          "support": int(report[c]["support"])} for c in CATEGORIES},
    }
    with open(BENCHMARK_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    best = comparison[PRIMARY_ALGORITHM]
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "algorithm": PRIMARY_ALGORITHM,
            "accuracy": round(best["accuracy"] / 100, 4),
            "f1_macro": round(best["f1_macro"] / 100, 4),
            "precision_macro": round(best["precision_macro"] / 100, 4),
            "recall_macro": round(best["recall_macro"] / 100, 4),
            "sample_count": int(len(df)),
            "trained_at": metrics["trained_at"],
        }, f, indent=2)
    return metrics


def load_model() -> Pipeline:
    """Loads the trained pipeline (cached in memory, reloaded when the file changes)."""
    if not os.path.exists(MODEL_PATH):
        benchmark_and_train_models()
    mtime = os.path.getmtime(MODEL_PATH)
    if _model_cache["pipeline"] is None or _model_cache["mtime"] != mtime:
        try:
            _model_cache["pipeline"] = joblib.load(MODEL_PATH)
        except Exception:
            # Self-heal on Python/scikit-learn version difference in cloud deployment
            benchmark_and_train_models()
            _model_cache["pipeline"] = joblib.load(MODEL_PATH)
        _model_cache["mtime"] = mtime
    return _model_cache["pipeline"]


def get_benchmarks() -> Dict[str, Any]:
    """Returns the saved metrics report, training the model first if needed."""
    if os.path.exists(BENCHMARK_PATH):
        with open(BENCHMARK_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "per_class" in data:
            return data
    return benchmark_and_train_models()


def predict_achievement_category(text: str, confidence_threshold: float = 0.35) -> Dict[str, Any]:
    """Predicts the category with a confidence score and the top class probabilities."""
    if not text or not text.strip():
        return {"predicted_category": "Other", "confidence": 0.0, "confidence_percentage": 0.0,
                "low_confidence": True, "top_probabilities": {}}

    pipeline = load_model()
    probs = pipeline.predict_proba([text])[0]
    classes = pipeline.classes_
    order = np.argsort(probs)[::-1]
    top_conf = float(probs[order[0]])
    return {
        "predicted_category": str(classes[order[0]]),
        "confidence": round(top_conf, 4),
        "confidence_percentage": round(top_conf * 100, 1),
        "low_confidence": top_conf < confidence_threshold,
        "top_probabilities": {str(classes[i]): round(float(probs[i]), 4) for i in order[:4]},
    }


if __name__ == "__main__":
    m = benchmark_and_train_models()
    for name, r in m["algorithms"].items():
        print(f"{name:<22} acc={r['accuracy']:.1f}% (+/-{r['accuracy_std']:.1f})  macroF1={r['f1_macro']:.1f}%")
