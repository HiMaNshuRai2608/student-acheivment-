"""
Analytics Dashboard for faculty / department.
Shows totals, charts by category / department / status, top students
and the accuracy of the ML model.
"""

import streamlit as st

from backend.database import get_platform_analytics
from ai_engine.classifier import get_benchmarks


def render():
    st.title("Analytics Dashboard")

    data = get_platform_analytics()
    df = data["df_achievements"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Students", data["total_students"])
    c2.metric("Achievements", data["total_achievements"])
    c3.metric("Verified", data["verified_count"])
    c4.metric("Pending", data["pending_count"])

    if df.empty:
        st.info("No achievements yet.")
        return

    left, right = st.columns(2)
    with left:
        st.subheader("Achievements by category")
        st.bar_chart(df["category"].value_counts())
    with right:
        st.subheader("Achievements by department")
        st.bar_chart(df["department"].value_counts())

    st.subheader("Status")
    st.bar_chart(df["status"].value_counts(), horizontal=True)

    st.subheader("Top students (by verified achievements)")
    verified = df[df["status"] == "Approved"]
    top = verified.groupby(["student_name", "department"]).size().reset_index(name="verified achievements")
    st.dataframe(top.sort_values("verified achievements", ascending=False), hide_index=True)

    st.subheader("ML model")
    m = get_benchmarks()["algorithms"]
    st.write("Accuracy of each algorithm (5-fold cross-validation). Logistic Regression is used in the app.")
    st.dataframe([{"Algorithm": k, "Accuracy %": v["accuracy"], "F1 %": v["f1_macro"]} for k, v in m.items()],
                 hide_index=True)

    st.download_button("Download all achievements (CSV)", df.drop(columns=["extracted_text"]).to_csv(index=False),
                       file_name="achievements_report.csv")
