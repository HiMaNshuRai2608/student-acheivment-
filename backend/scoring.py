"""
Portfolio scoring.

Each faculty-approved achievement earns points by category, multiplied by how well
the student placed. The portfolio score is the sum, capped at 100.
"""

import re
from typing import Iterable, Dict, Any

CATEGORY_POINTS = {
    "Patent": 30,
    "Research Publication": 25,
    "Hackathon": 20,
    "Competition": 18,
    "Internship": 18,
    "Project": 15,
    "Leadership": 15,
    "Certification": 12,
    "Sports": 12,
    "Extracurricular": 10,
    "Other": 8,
}

POSITION_MULTIPLIERS = [
    (r"\b(1st|first|winner|champion|gold|president|inventor|first author)\b", 1.5),
    (r"\b(2nd|second|runner|silver)\b", 1.3),
    (r"\b(3rd|third|bronze)\b", 1.2),
    (r"\b(finalist|mention|lead|captain|head|elite|distinction)\b", 1.1),
]


def position_multiplier(position: str) -> float:
    text = (position or "").lower()
    for pattern, mult in POSITION_MULTIPLIERS:
        if re.search(pattern, text):
            return mult
    return 1.0


def achievement_points(category: str, position: str) -> int:
    return round(CATEGORY_POINTS.get(category, 8) * position_multiplier(position))


def portfolio_score(achievements: Iterable[Dict[str, Any]]) -> int:
    total = sum(achievement_points(a.get("category"), a.get("position"))
                for a in achievements if a.get("status") == "Approved")
    return int(min(100, total))
