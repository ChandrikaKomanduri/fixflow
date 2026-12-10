"""Student home. Placeholder for T2 (routing check); full dashboard arrives in T5."""

import streamlit as st

from components.navigation import PAGES, guard, show_flash
from utils.formatters import escape_md

profile = guard("student")
show_flash()

st.subheader(f"Welcome, {escape_md(profile.name)}")
st.caption(f"Room {profile.room_number or '—'}")
if st.button("Submit New Complaint", type="primary", icon=":material/add_circle:", width="stretch"):
    st.switch_page(PAGES["submit_complaint"].path)
st.info("No complaints yet. Submit your first complaint to get started.", icon=":material/inbox:")
st.caption("Your complaint list and tracking are added in an upcoming task.")
