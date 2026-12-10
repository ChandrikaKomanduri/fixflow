"""Student home. Placeholder for T2 (routing check); full dashboard arrives in T5."""

import streamlit as st

from components.navigation import guard, show_flash
from utils.formatters import escape_md

profile = guard("student")
show_flash()

st.subheader(f"Welcome, {escape_md(profile.name)}")
st.caption(f"Room {profile.room_number or '—'}")
st.info("No complaints yet. Submit your first complaint to get started.", icon=":material/inbox:")
st.caption("Complaint submission and tracking are added in upcoming tasks.")
