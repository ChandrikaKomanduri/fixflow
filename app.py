"""FixFlow: Streamlit entry point. Run with `streamlit run app.py`."""

import logging

import streamlit as st

from components.header import render_header
from components.navigation import build_pages
from components.sidebar import render_sidebar
from components.styles import inject_css
from config.settings import ConfigError, supabase_publishable_key, supabase_url
from services.auth_service import current_profile

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

profile = current_profile()
st.set_page_config(
    page_title="FixFlow · XIME Chennai",
    page_icon=":material/build:",
    # Admin tables need room; student screens read better narrow (and on phones).
    layout="wide" if profile and profile.is_admin else "centered",
    initial_sidebar_state="auto",
)
inject_css()
render_header()

try:
    supabase_url()
    supabase_publishable_key()
except ConfigError as exc:
    st.error(f"FixFlow is not configured yet. {exc}", icon=":material/settings:")
    st.stop()

navigation = st.navigation(build_pages(), position="hidden")
render_sidebar()
navigation.run()
