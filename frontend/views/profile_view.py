"""
Student Profile Generation page.
Builds the student's profile from their achievements: summary, category counts,
achievement list and a downloadable CSV. Skills are used for recommendations.
"""

import pandas as pd
import streamlit as st

from backend.database import get_achievements, update_user_profile, get_user_by_id
from frontend.session import current_user


def render():
    user = current_user()
    st.title("My Profile")

    achievements = get_achievements(student_id=user["id"])
    df = pd.DataFrame(achievements)
    verified = df[df["status"] == "Approved"] if not df.empty else df

    st.write(f"**Name:** {user['full_name']}")
    st.write(f"**Department:** {user['department']}  |  **Year:** {user.get('year') or '-'}")

    # Skills (used by the opportunity recommender)
    skills = st.text_input("My skills (comma separated)", user.get("skills") or "")
    if st.button("Save skills"):
        update_user_profile(user["id"], user["full_name"], user["email"], user["department"],
                            user.get("year") or "", skills=skills)
        new = get_user_by_id(user["id"])
        new.pop("password_hash", None)
        st.session_state["user"] = new
        st.success("Skills saved.")

    st.write("---")
    c1, c2, c3 = st.columns(3)
    c1.metric("Total achievements", len(df))
    c2.metric("Verified", len(verified))
    c3.metric("Pending", int((df["status"] == "Pending").sum()) if not df.empty else 0)

    if df.empty:
        st.info("No achievements yet. Go to Submit Achievement to add one.")
        return

    # Auto-generated profile summary
    top = verified["category"].value_counts() if not verified.empty else df["category"].value_counts()
    summary = (f"{user['full_name']} has {len(df)} achievements, {len(verified)} of them verified by faculty. "
               f"Strongest area: {top.index[0]}.")
    st.subheader("Profile summary")
    st.write(summary)

    st.subheader("Achievements by category")
    st.bar_chart(df["category"].value_counts())

    st.subheader("All my achievements")
    table = df[["title", "category", "organization", "issue_date", "position", "status", "remarks"]]
    st.dataframe(table, hide_index=True)

    st.download_button("Download profile (CSV)", table.to_csv(index=False), file_name="my_profile.csv")
