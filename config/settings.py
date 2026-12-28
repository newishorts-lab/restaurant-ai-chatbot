
"""Shared application settings."""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = PROJECT_ROOT / "database" / "restaurant.db"


def get_setting(name, default=""):
    """Read a setting from environment variables or Streamlit secrets."""
    value = os.environ.get(name)

    if value:
        return value

    try:
        import streamlit as st
        return str(st.secrets.get(name, default))
    except Exception:
        return default


# Groq AI configuration
GROQ_API_KEY = get_setting("GROQ_API_KEY")
GROQ_API_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = get_setting("GROQ_MODEL")
