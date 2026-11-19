"""
Duplicate detection.

Two checks:
1. Exact certificate-ID match against every non-rejected record (any student) - catches
   the same certificate being submitted twice or by two different students.
2. Semantic similarity against the student's own records - Sentence Transformers
   (all-MiniLM-L6-v2) when installed, otherwise character n-gram TF-IDF cosine similarity.
"""

from typing import List, Dict, Any, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_SENTENCE_MODEL = None
_TRIED_LOADING_MODEL = False

EMPTY_IDS = {"", "N/A", "NA", "NONE", "-"}


def get_sentence_transformer():
    global _SENTENCE_MODEL, _TRIED_LOADING_MODEL
    if not _TRIED_LOADING_MODEL:
        _TRIED_LOADING_MODEL = True
        try:
            from sentence_transformers import SentenceTransformer
            _SENTENCE_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception:
            _SENTENCE_MODEL = None
    return _SENTENCE_MODEL


def similarity_backend() -> str:
    return "Sentence Transformers (all-MiniLM-L6-v2)" if get_sentence_transformer() else "Character n-gram TF-IDF"


def compute_similarity(text1: str, text2: str) -> float:
    """Semantic similarity between two texts, 0.0 to 1.0."""
    if not text1 or not text2:
        return 0.0
    model = get_sentence_transformer()
    if model is not None:
        try:
            emb = model.encode([text1, text2])
            return float(np.clip(cosine_similarity([emb[0]], [emb[1]])[0][0], 0.0, 1.0))
        except Exception:
            pass
    vec = TfidfVectorizer(ngram_range=(2, 4), analyzer="char_wb", lowercase=True)
    m = vec.fit_transform([text1, text2])
    return float(np.clip(cosine_similarity(m[0:1], m[1:2])[0][0], 0.0, 1.0))


def detect_duplicates(
    candidate_text: str,
    candidate_title: str,
    existing_records: List[Dict[str, Any]],
    similarity_threshold: float = 0.78,
    candidate_cert_id: Optional[str] = None,
    student_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    existing_records may contain records of all students. Certificate-ID matching
    uses all of them; semantic matching uses only the given student's records
    (or all records when student_id is None).
    """
    result = {"is_duplicate": False, "max_similarity": 0.0, "similarity_percentage": 0.0,
              "matched_record": None, "match_type": None, "warning": None}
    if not existing_records:
        return result

    # Non-rejected records, verified ones first so warnings point at the strongest match
    records = sorted((r for r in existing_records if r.get("status") != "Rejected"),
                     key=lambda r: r.get("status") != "Approved")

    cid = (candidate_cert_id or "").strip().upper()
    if cid not in EMPTY_IDS:
        for r in records:
            if (r.get("certificate_id") or "").strip().upper() == cid:
                owner = "you" if student_id is not None and r.get("student_id") == student_id else r.get("student_name", "another student")
                result.update({
                    "is_duplicate": True, "max_similarity": 1.0, "similarity_percentage": 100.0,
                    "matched_record": r, "match_type": "certificate_id",
                    "warning": (f"Certificate ID {candidate_cert_id} is already used in '{r.get('title')}' "
                                f"submitted by {owner} (status: {r.get('status')})."),
                })
                return result

    own = [r for r in records if student_id is None or r.get("student_id") == student_id]
    best_sim, best = 0.0, None
    for r in own:
        sim = max(compute_similarity(candidate_title, r.get("title", "")),
                  compute_similarity(candidate_text, r.get("extracted_text") or r.get("title", "")))
        if sim > best_sim:
            best_sim, best = sim, r

    result["max_similarity"] = round(best_sim, 4)
    result["similarity_percentage"] = round(best_sim * 100, 1)
    if best is not None and best_sim >= similarity_threshold:
        result.update({
            "is_duplicate": True, "matched_record": best, "match_type": "semantic",
            "warning": (f"{best_sim * 100:.1f}% similar to your existing achievement "
                        f"'{best.get('title')}' (status: {best.get('status')})."),
        })
    return result


if __name__ == "__main__":
    a = "Participated in Smart India Hackathon 2026 Ministry of Education"
    b = "Certificate of participation in SIH 2026 organized by AICTE"
    print(f"Similarity: {compute_similarity(a, b):.2%} using {similarity_backend()}")
