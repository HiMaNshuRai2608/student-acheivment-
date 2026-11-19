"""
Root application entry point for Streamlit Cloud and cloud deployment.
Allows deployment platforms to use either 'app.py' or 'frontend/app.py' seamlessly.
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import frontend.app
