"""Keeps the logged-in user in Streamlit's session state."""

import streamlit as st


def current_user():
    return st.session_state.get("user")


def sign_in(user):
    user = dict(user)
    user.pop("password_hash", None)
    st.session_state.clear()
    st.session_state["user"] = user


def sign_out():
    st.session_state.clear()
