"""Small CSS fixes: solid (not dashed) borders on buttons and the file uploader."""

import streamlit as st

CSS = """
<style>
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button { border-style: solid !important; }
[data-testid="stFileUploaderDropzone"] { border: 1px solid #c7c7c7 !important; border-style: solid !important; }
</style>
"""

HIDE_SIDEBAR = """
<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display: none !important; }
</style>
"""


def apply_custom_styles():
    st.markdown(CSS, unsafe_allow_html=True)


def hide_sidebar():
    st.markdown(HIDE_SIDEBAR, unsafe_allow_html=True)
