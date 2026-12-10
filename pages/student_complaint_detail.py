"""Student complaint detail: information, status history, confirm resolution, reopen.

The database decides what this student can see (RLS: own complaints only) and
which actions are allowed (student_confirm_resolution / student_reopen check
ownership and status). The buttons below are shown only when the action applies.
"""

import html

import streamlit as st

from components.navigation import PAGES, flash, guard, handle_backend_error, show_flash
from components.status_badge import priority_chip_html, status_chip_html
from config.constants import (
    REMARKS_MAX, STATUS_ASSIGNED, STATUS_AWAITING, STATUS_IN_PROGRESS, STATUS_REOPENED,
    STATUS_RESOLVED, STATUS_SUBMITTED,
)
from services import complaint_service
from services.errors import FixFlowError
from utils.formatters import format_complaint_id, format_datetime, parse_complaint_id
from utils.validators import validate_remarks

profile = guard("student")
show_flash()

BACK = PAGES["student_dashboard"].path


def _not_found(message: str) -> None:
    st.subheader("Complaint not found")
    st.info(message, icon=":material/search_off:")
    st.page_link(BACK, label="Back to my complaints", icon=":material/arrow_back:")
    st.stop()


raw_id = st.query_params.get("id", "")
number = parse_complaint_id(raw_id) if raw_id else None
if number is None:
    _not_found("Open a complaint from your dashboard to see its details.")

try:
    with st.spinner("Loading complaint…"):
        complaint = complaint_service.get_my_complaint(number)
        history = complaint_service.get_history(complaint["id"]) if complaint else []
except FixFlowError as exc:
    handle_backend_error(exc, "Couldn't load this complaint. ")
    st.stop()

if complaint is None:
    # Also what another student's complaint looks like: RLS returns no row.
    _not_found(f"{format_complaint_id(number)} doesn't exist or isn't one of your complaints.")

cid, status = complaint["id"], complaint["status"]

# --- Dialogs for the two sensitive actions --------------------------------------------------
@st.dialog("Confirm the repair")
def confirm_dialog():
    st.write(
        f"You're confirming that **{format_complaint_id(number)}** has been fixed. "
        "The complaint will be closed as **Resolved**."
    )
    st.caption("If the problem comes back later, you can reopen it.")
    col1, col2 = st.columns(2)
    if col1.button("Yes, confirm", type="primary", width="stretch"):
        try:
            complaint_service.confirm_resolution(cid)
        except FixFlowError as exc:
            handle_backend_error(exc)
        else:
            flash(f"Thanks! {format_complaint_id(number)} is now marked Resolved.")
            st.rerun()
    if col2.button("Cancel", width="stretch"):
        st.rerun()


@st.dialog("Reopen this complaint")
def reopen_dialog():
    st.write(
        f"**{format_complaint_id(number)}** will go back to the hostel office as **Reopened** "
        "so a technician can look at it again."
    )
    reason = st.text_area(
        "What's still wrong? (optional)", max_chars=REMARKS_MAX,
        placeholder="e.g. The fan works but makes a loud grinding noise.",
    )
    col1, col2 = st.columns(2)
    if col1.button("Reopen complaint", type="primary", width="stretch"):
        reason_clean, err = validate_remarks(reason)
        if err:
            st.error(err)
            return
        try:
            complaint_service.reopen(cid, reason_clean)
        except FixFlowError as exc:
            handle_backend_error(exc)
        else:
            flash(f"{format_complaint_id(number)} has been reopened and sent back to the hostel office.")
            st.rerun()
    if col2.button("Cancel", width="stretch"):
        st.rerun()


# --- Header -------------------------------------------------------------------------------------
st.page_link(BACK, label="Back to my complaints", icon=":material/arrow_back:")
st.html(
    f'<div style="display:flex;align-items:center;gap:.6rem;flex-wrap:wrap;margin-top:.25rem">'
    f'<h3 style="margin:0;color:#1E3A5F">{format_complaint_id(number)}</h3>{status_chip_html(status)}</div>'
)

# --- Action panel (depends on status) ---------------------------------------------------------
if status == STATUS_AWAITING:
    with st.container(border=True):
        st.markdown("**The admin has marked this issue as repaired. Has the problem been fixed?**")
        col1, col2 = st.columns(2)
        if col1.button("Yes, issue is resolved", type="primary", icon=":material/check_circle:", width="stretch"):
            confirm_dialog()
        if col2.button("No, issue persists", icon=":material/replay:", width="stretch"):
            reopen_dialog()
elif status == STATUS_RESOLVED:
    st.success(f"Resolved on {format_datetime(complaint['resolved_at'])}. Thanks for confirming.",
               icon=":material/task_alt:")
    if st.button("Problem has returned. Reopen", icon=":material/replay:"):
        reopen_dialog()
else:
    next_step = {
        STATUS_SUBMITTED: "The hostel office will review your complaint and assign a technician.",
        STATUS_REOPENED: "You reopened this complaint. The hostel office will assign a technician again.",
        STATUS_ASSIGNED: "A technician has been assigned. The hostel office will arrange the visit.",
        STATUS_IN_PROGRESS: "The repair is in progress. You'll be asked to confirm once it's done.",
    }.get(status, "")
    st.info(next_step, icon=":material/schedule:")

# --- Details ---------------------------------------------------------------------------------------
def _row(label: str, value_html: str) -> str:
    return (f'<tr><th scope="row" style="text-align:left;font-weight:600;color:#5F6B7A;padding:.3rem 1rem .3rem 0;'
            f'vertical-align:top;white-space:nowrap">{label}</th><td style="padding:.3rem 0">{value_html}</td></tr>')


technician = (
    f"{html.escape(complaint['assigned_technician_name'])} ({html.escape(complaint['assigned_technician_type'] or '')})"
    if complaint.get("assigned_technician_name") else "Not yet assigned"
)
rows = [
    _row("Room", html.escape(complaint["room_number"])),
    _row("Submitted", format_datetime(complaint["created_at"])),
    _row("Last updated", format_datetime(complaint["updated_at"])),
    _row("Category", html.escape(complaint["admin_approved_category"] or "Not yet reviewed")),
    _row("Priority", priority_chip_html(complaint["admin_approved_priority"])),
    _row("Technician", technician),
]
if complaint["reopen_count"]:
    rows.append(_row("Reopened", f"{complaint['reopen_count']} time{'s' if complaint['reopen_count'] > 1 else ''}"))

st.markdown("**Details**")
st.html(f'<table style="border-collapse:collapse;font-size:.95rem">{"".join(rows)}</table>')

st.markdown("**Description**")
with st.container(border=True):
    st.text(complaint["description"])  # plain text: no markdown/HTML interpretation

# --- Status history --------------------------------------------------------------------------------
st.markdown("**Status history**")
if not history:
    st.caption("No history recorded yet.")
else:
    items = []
    for h in history:
        who = "You" if h["changed_by"] == profile.id else "Hostel office"
        change = (f"{html.escape(h['old_status'])} → {html.escape(h['new_status'])}"
                  if h["old_status"] else html.escape(h["new_status"]))
        remarks = f'<div>{html.escape(h["remarks"])}</div>' if h.get("remarks") else ""
        items.append(
            f'<li><div><strong>{change}</strong> · {who}</div>{remarks}'
            f'<div class="ff-when">{format_datetime(h["created_at"])}</div></li>'
        )
    st.html(f'<ol class="ff-history">{"".join(reversed(items))}</ol>')
    st.caption("Newest first.")
