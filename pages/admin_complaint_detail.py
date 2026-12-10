"""Admin complaint detail. Placeholder for T6 (row navigation check); full page arrives in T7."""

import streamlit as st

from components.navigation import PAGES, guard
from utils.formatters import format_complaint_id, parse_complaint_id

guard("admin")

number = parse_complaint_id(st.query_params.get("id", "") or "")
st.page_link(PAGES["admin_dashboard"].path, label="Back to all complaints", icon=":material/arrow_back:")
st.subheader(format_complaint_id(number) if number else "Complaint")
st.info("Complaint management (AI review, classification, technician, status) is added in the next task.",
        icon=":material/construction:")
