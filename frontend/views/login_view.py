"""Login and sign up page."""

import re
import streamlit as st

from backend.database import authenticate_user, register_user, DEPARTMENTS, get_user_by_id
from frontend.styles import hide_sidebar
from frontend.session import sign_in


def login_form():
    st.subheader("Login")
    with st.form("login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        clicked = st.form_submit_button("Login", type="primary")
    if clicked:
        u = authenticate_user(username, password)
        if u:
            sign_in(u)
            st.rerun()
        else:
            st.error("Wrong username or password")

    st.write("Don't have an account?")
    if st.button("Sign up"):
        st.session_state["show_signup"] = True
        st.rerun()


def signup_form():
    st.subheader("Sign up")
    with st.form("signup"):
        full_name = st.text_input("Full name")
        username = st.text_input("Username")
        email = st.text_input("Email")
        role = st.selectbox("Role", ["Student", "Faculty"])
        dept = st.selectbox("Department", DEPARTMENTS[:-1])
        year = st.text_input("Year (e.g. 3rd Year)")
        pw1 = st.text_input("Password", type="password")
        pw2 = st.text_input("Confirm password", type="password")
        clicked = st.form_submit_button("Create account", type="primary")

    if clicked:
        if not all([full_name.strip(), username.strip(), email.strip(), pw1]):
            st.error("Please fill all fields")
        elif not re.fullmatch(r"[A-Za-z0-9_.]{3,30}", username.strip()):
            st.error("Username can have only letters, numbers, dot and underscore (3-30 characters)")
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()):
            st.error("Enter a valid email")
        elif len(pw1) < 6:
            st.error("Password must be at least 6 characters")
        elif pw1 != pw2:
            st.error("Passwords do not match")
        else:
            uid = register_user(username, pw1, full_name, email, role.lower(), dept, year)
            if uid:
                sign_in(get_user_by_id(uid))
                st.rerun()
            else:
                st.error("Username or email already exists")

    st.write("Already have an account?")
    if st.button("Back to login"):
        st.session_state["show_signup"] = False
        st.rerun()


def render():
    hide_sidebar()
    st.title("Student Achievement Management System")
    st.write("Upload your certificates, get them verified by faculty and track your achievements.")
    if st.session_state.get("show_signup"):
        signup_form()
    else:
        login_form()
