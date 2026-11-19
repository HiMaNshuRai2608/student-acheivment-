"""
AI-Powered Student Achievement Intelligence Platform
Run:  py -m streamlit run frontend/app.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st

st.set_page_config(page_title="Student Achievement Platform", page_icon="🎓", layout="wide")

from backend.database import init_database, get_unread_notification_count
from frontend.styles import apply_custom_styles
from frontend.session import current_user, sign_out
from frontend.views import (login_view, submit_view, profile_view, opportunities_view,
                            notifications_view, faculty_view, dashboard_view)

apply_custom_styles()
init_database()

user = current_user()

# Not logged in -> show only the login page
if not user:
    st.navigation([st.Page(login_view.render, title="Login", url_path="login")], position="hidden").run()
    st.stop()

unread = get_unread_notification_count(user["id"])
notif_title = f"Notifications ({unread})" if unread else "Notifications"

if user["role"] == "student":
    pages = [
        st.Page(submit_view.render, title="Submit Achievement", url_path="submit"),
        st.Page(profile_view.render, title="My Profile", url_path="profile"),
        st.Page(opportunities_view.render, title="Opportunities", url_path="opportunities"),
        st.Page(notifications_view.render, title=notif_title, url_path="notifications"),
    ]
else:  # faculty and admin
    pages = [
        st.Page(faculty_view.render, title="Verify Achievements", url_path="verify"),
        st.Page(dashboard_view.render, title="Analytics Dashboard", url_path="dashboard"),
        st.Page(notifications_view.render, title=notif_title, url_path="notifications"),
    ]

nav = st.navigation(pages)

with st.sidebar:
    st.write("---")
    st.write(f"Logged in as **{user['full_name']}** ({user['role']})")
    if st.button("Logout"):
        sign_out()
        st.rerun()

nav.run()
