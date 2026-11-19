"""
Faculty verification page.
Faculty see pending submissions with the AI results and approve or reject them.
The student gets a notification either way.
"""

import os

import pandas as pd
import streamlit as st

from ai_engine.ocr_engine import resolve_path
from backend.database import get_achievements, update_achievement_status, CATEGORIES
from frontend.session import current_user


def render():
    user = current_user()
    st.title("Verify Achievements")

    pending = get_achievements(status="Pending")
    st.write(f"{len(pending)} submission(s) waiting for verification.")

    for a in pending:
        label = f"{a['title']}  -  {a['student_name']} ({a['department']})"
        with st.expander(label):
            if a.get("duplicate_warning"):
                st.warning("Duplicate warning: " + a["duplicate_warning"])

            left, right = st.columns(2)
            with left:
                path = resolve_path(a.get("file_path") or "")
                if path and os.path.exists(path) and path.lower().endswith((".png", ".jpg", ".jpeg")):
                    st.image(path, caption="Uploaded certificate")
                elif path and os.path.exists(path):
                    st.write("PDF certificate uploaded.")
                else:
                    st.write("No file uploaded (details typed by student).")
                st.write("**Text from certificate:**")
                st.caption(a.get("extracted_text") or "-")

            with right:
                st.write(f"**Organization:** {a['organization'] or '-'}")
                st.write(f"**Date:** {a['issue_date'] or '-'}")
                st.write(f"**Position:** {a['position'] or '-'}")
                st.write(f"**Certificate ID:** {a['certificate_id'] or '-'}")
                st.write(f"**AI predicted:** {a['predicted_category']} ({(a['confidence'] or 0) * 100:.0f}%)")

                category = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(a["category"]),
                                        key=f"cat{a['id']}")
                remark = st.text_input("Remark", key=f"rem{a['id']}")
                b1, b2 = st.columns(2)
                if b1.button("Approve", key=f"app{a['id']}", type="primary"):
                    update_achievement_status(a["id"], "Approved", user["full_name"], remark or "Verified", category)
                    st.rerun()
                if b2.button("Reject", key=f"rej{a['id']}"):
                    update_achievement_status(a["id"], "Rejected", user["full_name"], remark or "Could not verify")
                    st.rerun()

    st.write("---")
    st.subheader("Already reviewed")
    reviewed = [a for a in get_achievements() if a["status"] != "Pending"]
    if reviewed:
        df = pd.DataFrame(reviewed)[["student_name", "title", "category", "status", "verified_by", "remarks"]]
        st.dataframe(df, hide_index=True)
