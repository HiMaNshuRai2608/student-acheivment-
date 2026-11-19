"""Notifications page (faculty gets new submissions, students get approve / reject results)."""

import streamlit as st

from backend.database import get_notifications, clear_all_notifications
from frontend.session import current_user


def render():
    user = current_user()
    st.title("Notifications")

    notes = get_notifications(user["id"])
    if st.button("Mark all as read"):
        clear_all_notifications(user["id"])
        st.rerun()

    if not notes:
        st.info("No notifications.")
    for n in notes:
        new = "🔵 " if n["status"] == "Unread" else ""
        st.write(f"{new}**{n['title']}** - {n['message']}")
        st.caption(f"{n['sender_name']} | {n['created_at']}")
