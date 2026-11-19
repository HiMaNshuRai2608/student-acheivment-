"""
Content-based opportunity recommender.

The student's profile (skills + titles/categories/text of non-rejected achievements)
and every opportunity are embedded with TF-IDF; opportunities are ranked by cosine
similarity. The overlapping terms are returned as a short "why recommended" reason.
"""

import os
from datetime import date, datetime
from typing import List, Dict, Any, Optional

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPP_PATH = os.path.join(BASE_DIR, "datasets", "opportunities.csv")


def load_opportunities() -> pd.DataFrame:
    if os.path.exists(OPP_PATH):
        return pd.read_csv(OPP_PATH)
    return pd.DataFrame(columns=["id", "title", "category", "organization", "description",
                                 "required_skills", "eligibility", "deadline", "apply_url"])


def days_left(deadline: str, today: Optional[date] = None) -> Optional[int]:
    try:
        d = datetime.strptime(str(deadline)[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None
    return (d - (today or date.today())).days


def build_profile_text(skills: List[str], achievements: List[Dict[str, Any]]) -> str:
    parts = list(skills or [])
    for a in achievements or []:
        if a.get("status") == "Rejected":
            continue
        parts += [a.get("title", ""), a.get("category", ""), a.get("extracted_text", "") or ""]
    return " ".join(p for p in parts if p)


def recommend_opportunities(student_profile: Dict[str, Any], top_k: int = 6,
                            opportunities: Optional[List[Dict[str, Any]]] = None,
                            include_expired: bool = False) -> List[Dict[str, Any]]:
    df = pd.DataFrame(opportunities) if opportunities is not None else load_opportunities()
    if df.empty:
        return []
    if not include_expired:
        left = df["deadline"].apply(days_left)
        df = df[left.isna() | (left >= 0)].reset_index(drop=True)
        if df.empty:
            return []

    student_text = build_profile_text(student_profile.get("skills", []), student_profile.get("achievements", []))
    if not student_text.strip():
        student_text = "student projects programming"

    corpus = (df["title"].fillna("") + " " + df["category"].fillna("") + " " +
              df["description"].fillna("") + " " + df["required_skills"].fillna("") + " " +
              df["required_skills"].fillna("")).tolist()  # skills counted twice: they matter most

    vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
    m = vec.fit_transform([student_text] + corpus)
    scores = cosine_similarity(m[0:1], m[1:])[0]
    terms = vec.get_feature_names_out()
    student_vec = m[0].toarray()[0]

    recs = []
    for idx in np.argsort(scores)[::-1][:top_k]:
        raw = float(scores[idx])
        overlap = student_vec * m[idx + 1].toarray()[0]
        top_terms = [terms[i] for i in np.argsort(overlap)[::-1][:4] if overlap[i] > 0]
        row = df.iloc[idx].to_dict()
        row["similarity"] = round(raw, 4)
        # Map cosine similarity (typically 0-0.4 for short texts) onto an intuitive 0-100 match scale
        row["match_score"] = round(min(99.0, max(35.0, 35 + raw * 160)), 1)
        row["match_reasons"] = top_terms
        row["days_left"] = days_left(row.get("deadline"))
        recs.append(row)
    return recs


if __name__ == "__main__":
    profile = {"skills": ["Python", "Machine Learning", "Hackathons"],
               "achievements": [{"title": "Smart India Hackathon 2026 Winner", "category": "Hackathon", "status": "Approved"}]}
    for r in recommend_opportunities(profile, top_k=3, include_expired=True):
        print(f"[{r['match_score']}%] {r['title']}  why: {', '.join(r['match_reasons'])}")
