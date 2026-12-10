"""Student home: summary counts, search/filter, and the student's own complaints."""

import streamlit as st

from components.complaint_card import complaint_card
from components.count_tiles import count_tiles
from components.navigation import PAGES, guard, handle_backend_error, show_flash
from config.constants import PRIMARY_COLOUR, STATUS_AWAITING, STATUS_COLOURS, STATUSES
from services import complaint_service
from services.errors import FixFlowError
from utils.formatters import escape_md, parse_complaint_id

profile = guard("student")
show_flash()

st.subheader(f"Welcome, {escape_md(profile.name)}")
st.caption(f"Room {profile.room_number or '—'} · Your maintenance complaints")

if st.button("Submit New Complaint", type="primary", icon=":material/add_circle:", width="stretch"):
    st.switch_page(PAGES["submit_complaint"].path)

try:
    with st.spinner("Loading your complaints…"):
        complaints = complaint_service.list_my_complaints()
except FixFlowError as exc:
    handle_backend_error(exc, "Couldn't load your complaints. ")
    st.stop()

if not complaints:
    st.info("No complaints yet. Submit your first complaint to get started.", icon=":material/inbox:")
    st.stop()

# --- Summary counts ---------------------------------------------------------------------------
counts = {status: 0 for status in STATUSES}
for c in complaints:
    counts[c["status"]] = counts.get(c["status"], 0) + 1
count_tiles(
    [("Total", len(complaints), PRIMARY_COLOUR)]
    + [(status, counts[status], STATUS_COLOURS[status][0]) for status in STATUSES]
)

waiting = counts[STATUS_AWAITING]
if waiting:
    st.warning(
        f"**{waiting} complaint{'s' if waiting > 1 else ''} awaiting your confirmation.** "
        "The hostel office says the repair is done. Please check and confirm.",
        icon=":material/notification_important:",
    )

# --- Search and filter -----------------------------------------------------------------------
col_search, col_status = st.columns([3, 2])
with col_search:
    query = st.text_input(
        "Search", placeholder="Complaint ID (e.g. FF-0007) or words in the description",
        key="student_search",
    )
with col_status:
    status_filter = st.selectbox("Status", ["All statuses"] + STATUSES, key="student_status_filter")

query = query.strip()
wanted_number = parse_complaint_id(query) if query else None
results = [
    c for c in complaints
    if (status_filter == "All statuses" or c["status"] == status_filter)
    and (
        not query
        or (wanted_number is not None and c["complaint_number"] == wanted_number)
        or query.lower() in c["description"].lower()
    )
]

# --- List ---------------------------------------------------------------------------------------
st.markdown(f"**Showing {len(results)} of {len(complaints)} complaint{'s' if len(complaints) != 1 else ''}**")
if not results:
    st.info("No complaints match your search or filter.", icon=":material/search_off:")

    def _clear_filters():
        st.session_state["student_search"] = ""
        st.session_state["student_status_filter"] = "All statuses"

    st.button("Clear search and filter", on_click=_clear_filters, icon=":material/filter_alt_off:")
else:
    # Items needing the student's action first, then newest first (already sorted by the query).
    for complaint in sorted(results, key=lambda c: c["status"] != STATUS_AWAITING):
        complaint_card(complaint)
