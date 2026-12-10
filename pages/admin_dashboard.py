"""Admin dashboard: counts, needs-attention summary, filters, and all complaints."""

from datetime import datetime

import pandas as pd
import streamlit as st

from components.count_tiles import count_tiles
from components.navigation import PAGES, guard, handle_backend_error, show_flash
from config.constants import (
    CATEGORIES, PRIMARY_COLOUR, PRIORITIES, PRIORITY_COLOURS, STATUS_COLOURS, STATUS_REOPENED,
    STATUS_SUBMITTED, STATUSES,
)
from services import complaint_service
from services.errors import FixFlowError
from utils import filters as flt
from utils.formatters import IST, escape_md, format_complaint_id, to_ist, truncate

profile = guard("admin")
show_flash()

st.subheader("All complaints")
st.caption(f"Logged in as {escape_md(profile.name)} · Hostel administrator")

try:
    with st.spinner("Loading complaints…"):
        complaints = complaint_service.list_all_complaints()
except FixFlowError as exc:
    handle_backend_error(exc, "Couldn't load complaints. ")
    st.stop()

if not complaints:
    st.info("No complaints have been submitted yet. New complaints from students will appear here.",
            icon=":material/inbox:")
    st.stop()

# --- Counts (all complaints, not affected by filters) ------------------------------------------
status_counts = {s: 0 for s in STATUSES}
priority_counts = {p: 0 for p in PRIORITIES}
unclassified = 0
for c in complaints:
    status_counts[c["status"]] += 1
    if c["admin_approved_priority"]:
        priority_counts[c["admin_approved_priority"]] += 1
    else:
        unclassified += 1

st.markdown("**By status**")
count_tiles([("Total", len(complaints), PRIMARY_COLOUR)]
            + [(s, status_counts[s], STATUS_COLOURS[s][0]) for s in STATUSES])
st.markdown("**By priority**")
count_tiles([(p, priority_counts[p], PRIORITY_COLOURS[p][0]) for p in reversed(PRIORITIES)]
            + [(flt.NOT_CLASSIFIED, unclassified, "#8A94A3")])

# --- Needs attention --------------------------------------------------------------------------------
open_new = [c for c in complaints if c["status"] in (STATUS_SUBMITTED, STATUS_REOPENED)]
safety_new = [c for c in open_new if c["safety_flag"]]
ai_down = [c for c in open_new if c["ai_status"] in ("Unavailable", "Error", "Pending")]
notes = []
if open_new:
    notes.append(f"**{len(open_new)}** new or reopened complaint{'s' if len(open_new) != 1 else ''} "
                 "waiting for classification and a technician")
if safety_new:
    notes.append(f"**{len(safety_new)}** of them mention safety-related words: review these first")
if ai_down:
    notes.append(f"**{len(ai_down)}** need manual classification (AI unavailable)")
if notes:
    (st.error if safety_new else st.warning)(
        "Needs attention: " + "; ".join(notes) + ".", icon=":material/priority_high:")

# --- Filters --------------------------------------------------------------------------------------
_DEFAULTS = {
    "adm_search": "", "adm_status": flt.ALL, "adm_category": flt.ALL, "adm_priority": flt.ALL,
    "adm_date_preset": flt.DATE_PRESETS[0], "adm_sort": flt.SORT_OPTIONS[0],
}
for key, value in _DEFAULTS.items():
    st.session_state.setdefault(key, value)


def _reset_filters():
    for k, v in _DEFAULTS.items():
        st.session_state[k] = v
    st.session_state.pop("adm_custom_range", None)


with st.container(border=True):
    st.markdown("**Search and filter**")
    search = st.text_input("Search", placeholder="Complaint ID (FF-0007), room (B-205) or words in the description",
                           key="adm_search")
    c1, c2, c3 = st.columns(3)
    status = c1.selectbox("Status", [flt.ALL] + STATUSES, key="adm_status")
    category = c2.selectbox("Category (approved)", [flt.ALL] + CATEGORIES, key="adm_category")
    priority = c3.selectbox("Priority (approved)", [flt.ALL] + list(reversed(PRIORITIES)) + [flt.NOT_CLASSIFIED],
                            key="adm_priority")
    c4, c5, c6 = st.columns(3)
    preset = c4.selectbox("Date submitted (IST)", flt.DATE_PRESETS, key="adm_date_preset")
    today = datetime.now(IST).date()
    date_from, date_to = flt.preset_range(preset, today)
    if preset == "Custom range":
        picked = c5.date_input("From – to", value=(today.replace(day=1), today), max_value=today,
                               format="DD/MM/YYYY", key="adm_custom_range")
        if isinstance(picked, (tuple, list)):
            date_from = picked[0] if len(picked) > 0 else None
            date_to = picked[1] if len(picked) > 1 else date_from
    sort = c6.selectbox("Sort", flt.SORT_OPTIONS, key="adm_sort")
    st.button("Reset filters", on_click=_reset_filters, icon=":material/filter_alt_off:")

active = flt.Filters(search=search, status=status, category=category, priority=priority,
                     date_from=date_from, date_to=date_to)
results = flt.apply(complaints, active, sort)

# --- Table ------------------------------------------------------------------------------------------
st.markdown(f"**Showing {len(results)} of {len(complaints)} complaints**")
if not results:
    st.info("No complaints match these filters.", icon=":material/search_off:")
    st.button("Clear all filters", on_click=_reset_filters, key="reset_empty", icon=":material/filter_alt_off:")
    st.stop()


def _with_ai(approved: str | None, suggested: str | None, empty: str) -> str:
    if approved:
        return approved
    return f"— (AI: {suggested})" if suggested else empty


table = pd.DataFrame(
    [
        {
            "ID": format_complaint_id(c["complaint_number"]),
            "Room": c["room_number"],
            "Description": truncate(c["description"], 70),
            "Category": _with_ai(c["admin_approved_category"], c["ai_suggested_category"], "—"),
            "Priority": _with_ai(c["admin_approved_priority"], c["ai_suggested_priority"], flt.NOT_CLASSIFIED),
            "Status": c["status"],
            "Submitted": to_ist(c["created_at"]).strftime("%d/%m/%Y %I:%M %p"),
            "Safety": "⚠️ Safety" if c["safety_flag"] else "",
        }
        for c in results
    ]
)


def _colour(value: str, palette: dict) -> str:
    fg, bg = palette.get(value, ("#5F6B7A", "#FFFFFF"))
    return f"color: {fg}; background-color: {bg}; font-weight: 600"


styled = (
    table.style
    .map(lambda v: _colour(v, STATUS_COLOURS), subset=["Status"])
    .map(lambda v: _colour(v, PRIORITY_COLOURS), subset=["Priority"])
    .map(lambda v: "color: #A1262B; font-weight: 700" if v else "", subset=["Safety"])
)

st.caption("Select a row to open the complaint. Values marked “AI:” are suggestions awaiting your review.")
event = st.dataframe(
    styled,
    hide_index=True,
    width="stretch",
    on_select="rerun",
    selection_mode="single-row",
    key="admin_table",
    column_config={
        "ID": st.column_config.TextColumn(width="small"),
        "Room": st.column_config.TextColumn(width="small"),
        "Description": st.column_config.TextColumn(width="large"),
        "Safety": st.column_config.TextColumn(width="small"),
    },
)
if event.selection.rows:
    chosen = results[event.selection.rows[0]]
    st.switch_page(PAGES["admin_complaint_detail"].path, query_params={"id": str(chosen["complaint_number"])})
