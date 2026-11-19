"""
Opportunity Recommendation page.
Ranks hackathons / internships / scholarships by cosine similarity with
the student's skills and achievements.
"""

import streamlit as st

from backend.database import get_achievements, get_opportunities
from ai_engine.recommender import recommend_opportunities
from frontend.session import current_user


def render():
    user = current_user()
    st.title("Recommended Opportunities")

    skills = [s.strip() for s in (user.get("skills") or "").split(",") if s.strip()]
    st.write("Based on your skills: " + (", ".join(skills) if skills else "none added (add them in My Profile)"))

    profile = {"skills": skills, "achievements": get_achievements(student_id=user["id"])}
    recs = recommend_opportunities(profile, top_k=10, opportunities=get_opportunities())

    if not recs:
        st.info("No open opportunities right now.")
        return

    for r in recs:
        with st.container(border=True):
            st.subheader(f"{r['title']}  ({r['match_score']:.0f}% match)")
            st.write(f"**{r['organization']}** | {r['category']} | Deadline: {r['deadline']}")
            st.write(r["description"])
            st.write(f"Skills needed: {r['required_skills']}")
            if r.get("apply_url"):
                st.link_button("Apply", r["apply_url"])
