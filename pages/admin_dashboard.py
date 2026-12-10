"""Admin home. Placeholder for T2 (routing check); full dashboard arrives in T6."""

import streamlit as st

from components.navigation import guard, show_flash
from utils.formatters import escape_md

profile = guard("admin")
show_flash()

st.subheader("All complaints")
st.caption(f"Logged in as {escape_md(profile.name)} (administrator)")
st.info("The complaint management dashboard is added in upcoming tasks.", icon=":material/dashboard:")
