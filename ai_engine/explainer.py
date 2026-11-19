"""
Explainable AI for the achievement classifier.

For a linear model on TF-IDF features, the contribution of each word to the
predicted class score is weight * tfidf_value. This is the exact linear SHAP
attribution (with a zero baseline), so no extra library is needed.
"""

import os
import sys
from typing import Dict, Any

import numpy as np

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from ai_engine.classifier import load_model


def explain_prediction(text: str, top_n: int = 8) -> Dict[str, Any]:
    if not text or not text.strip():
        return {"predicted_category": "Other", "confidence": 0.0, "top_contributions": [],
                "explanation_summary": "No text available to explain."}

    pipeline = load_model()
    tfidf = pipeline.named_steps["tfidf"]
    clf = pipeline.named_steps["clf"]

    vec = tfidf.transform([text])
    feature_names = tfidf.get_feature_names_out()
    probs = clf.predict_proba(vec)[0]
    class_idx = int(np.argmax(probs))
    pred_class = str(clf.classes_[class_idx])
    weights = clf.coef_[class_idx]

    contributions = []
    for idx in vec.indices:
        impact = float(weights[idx] * vec[0, idx])
        contributions.append({"token": str(feature_names[idx]), "impact": round(impact, 4), "is_positive": impact > 0})
    contributions.sort(key=lambda c: abs(c["impact"]), reverse=True)

    positive = [c for c in contributions if c["is_positive"]][:3]
    if positive:
        terms = ", ".join(f"'{c['token']}'" for c in positive)
        summary = f"Predicted '{pred_class}' mainly because the text contains {terms}."
    else:
        summary = f"Predicted '{pred_class}' with weak evidence: few known keywords were found."

    return {
        "predicted_category": pred_class,
        "confidence": round(float(probs[class_idx]), 4),
        "top_contributions": contributions[:top_n],
        "explanation_summary": summary,
    }


if __name__ == "__main__":
    res = explain_prediction("Completed 6-month software engineering internship at Microsoft developing microservices")
    print(res["explanation_summary"])
    for c in res["top_contributions"]:
        print(f"  {c['token']:<25} {c['impact']:+.4f}")
