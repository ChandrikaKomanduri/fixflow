"""Admin complaint management: AI review, classification, technician, status.

Every action calls a database function that re-checks the admin role and the
allowed status transition; the controls below only offer what is valid now.
There is intentionally no way to set "Resolved": only the student can.
"""

import html

import streamlit as st

from components.navigation import PAGES, flash, guard, handle_backend_error, show_flash
from components.status_badge import priority_chip_html, status_chip_html
from components.status_history import status_history
from config.constants import (
    ADMIN_NEXT_STATUS, ASSIGNABLE_TECHNICIAN_TYPES, CATEGORIES, NAME_MAX, NAME_MIN, PRIORITIES,
    REMARKS_MAX, STATUS_ASSIGNED, STATUS_AWAITING, STATUS_IN_PROGRESS, STATUS_REOPENED, STATUS_RESOLVED,
    STATUS_SUBMITTED, TECHNICIAN_TYPES,
)
from services import complaint_service
from services.ai_service import detect_safety_keywords
from services.errors import FixFlowError
from utils.formatters import format_complaint_id, format_datetime, parse_complaint_id
from utils.validators import validate_remarks

profile = guard("admin")
show_flash()

BACK = PAGES["admin_dashboard"].path
NEXT_STEP_LABEL = {
    STATUS_IN_PROGRESS: "Mark work as started (In Progress)",
    STATUS_AWAITING: "Mark as repaired (ask student to confirm)",
}


def _stop_not_found(message: str) -> None:
    st.page_link(BACK, label="Back to all complaints", icon=":material/arrow_back:")
    st.subheader("Complaint not found")
    st.info(message, icon=":material/search_off:")
    st.stop()


number = parse_complaint_id(st.query_params.get("id", "") or "")
if number is None:
    _stop_not_found("Open a complaint from the dashboard to manage it.")

try:
    with st.spinner("Loading complaint…"):
        c = complaint_service.get_complaint_admin(number)
        history = complaint_service.get_history(c["id"]) if c else []
        people = complaint_service.get_profiles(
            list({c["student_id"], *(h["changed_by"] for h in history)}) if c else []
        )
except FixFlowError as exc:
    handle_backend_error(exc, "Couldn't load this complaint. ")
    st.stop()

if c is None:
    _stop_not_found(f"{format_complaint_id(number)} doesn't exist.")

cid, status, fid = c["id"], c["status"], format_complaint_id(number)
student = people.get(c["student_id"], {})


def _done(message: str) -> None:
    flash(message)
    st.rerun()


# --- Confirmation dialogs (status-changing actions) -----------------------------------------
@st.dialog("Assign technician")
def assign_dialog(name: str, tech_type: str, remarks: str):
    st.write(f"Assign **{name}** ({tech_type}) to **{fid}**?")
    st.caption(f"The status changes from {status} to **Assigned**. Remember to phone the technician: "
               "FixFlow does not contact technicians.")
    col1, col2 = st.columns(2)
    if col1.button("Assign", type="primary", width="stretch"):
        try:
            complaint_service.admin_assign_technician(cid, name, tech_type, remarks)
        except FixFlowError as exc:
            handle_backend_error(exc)
        else:
            _done(f"{fid} assigned to {name}.")
    if col2.button("Cancel", width="stretch"):
        st.rerun()


@st.dialog("Update status")
def advance_dialog(new_status: str, remarks: str):
    st.write(f"Change **{fid}** from **{status}** to **{new_status}**?")
    if new_status == STATUS_AWAITING:
        st.caption("The student will be asked to confirm the repair. Only the student can mark it Resolved.")
    col1, col2 = st.columns(2)
    if col1.button("Confirm", type="primary", width="stretch"):
        try:
            complaint_service.admin_advance_status(cid, new_status, remarks)
        except FixFlowError as exc:
            handle_backend_error(exc)
        else:
            _done(f"{fid} is now {new_status}.")
    if col2.button("Cancel", width="stretch"):
        st.rerun()


# --- Header ------------------------------------------------------------------------------------------
st.page_link(BACK, label="Back to all complaints", icon=":material/arrow_back:")
st.html(
    f'<div style="display:flex;align-items:center;gap:.6rem;flex-wrap:wrap;margin-top:.25rem">'
    f'<h3 style="margin:0;color:#1E3A5F">{fid}</h3>{status_chip_html(status)}'
    f'{priority_chip_html(c["admin_approved_priority"])}</div>'
)

safety_words = detect_safety_keywords(c["description"])
if c["safety_flag"] or safety_words:
    st.error(
        f"Safety-related words in this complaint ({', '.join(safety_words) or 'flagged by the database'}). "
        "If there may be an active hazard, contact the student and hostel staff directly.",
        icon=":material/emergency:",
    )

left, right = st.columns([5, 6], gap="large")

# --- Left: the complaint --------------------------------------------------------------------------
with left:
    def _row(label: str, value: str) -> str:
        return (f'<tr><th scope="row" style="text-align:left;font-weight:600;color:#5F6B7A;'
                f'padding:.3rem 1rem .3rem 0;vertical-align:top;white-space:nowrap">{label}</th>'
                f'<td style="padding:.3rem 0">{value}</td></tr>')

    rows = [
        _row("Student", html.escape(student.get("name", "Unknown"))),
        _row("Email", html.escape(student.get("email", "—"))),
        _row("Room", html.escape(c["room_number"])),
        _row("Submitted", format_datetime(c["created_at"])),
        _row("Last updated", format_datetime(c["updated_at"])),
        _row("Technician", html.escape(
            f"{c['assigned_technician_name']} ({c['assigned_technician_type']})"
            if c["assigned_technician_name"] else "Not yet assigned")),
    ]
    if c["reopen_count"]:
        rows.append(_row("Reopened", f"{c['reopen_count']} time{'s' if c['reopen_count'] > 1 else ''}"))
    if c["resolved_at"]:
        rows.append(_row("Resolved", format_datetime(c["resolved_at"]) + " (confirmed by student)"))
    st.html(f'<table style="border-collapse:collapse;font-size:.95rem">{"".join(rows)}</table>')

    st.markdown("**Description**")
    with st.container(border=True):
        st.text(c["description"])

    def _who(changed_by: str) -> str:
        person = people.get(changed_by)
        if not person:
            return "Unknown user"
        return f"{person['name']} ({'admin' if person['role'] == 'admin' else 'student'})"

    status_history(history, _who)

# --- Right: management -----------------------------------------------------------------------------
with right:
    # 1. AI recommendation ----------------------------------------------------------------------------
    with st.container(border=True):
        st.markdown("**AI recommendation**")
        ai_ok = c["ai_status"] == "Completed" and c["ai_suggested_category"]
        if ai_ok:
            st.html(
                f'<table style="border-collapse:collapse;font-size:.95rem">'
                f'<tr><th style="text-align:left;padding:.2rem 1rem .2rem 0;color:#5F6B7A">Category</th>'
                f'<td>{html.escape(c["ai_suggested_category"])}</td></tr>'
                f'<tr><th style="text-align:left;padding:.2rem 1rem .2rem 0;color:#5F6B7A">Priority</th>'
                f'<td>{priority_chip_html(c["ai_suggested_priority"])}</td></tr>'
                f'<tr><th style="text-align:left;padding:.2rem 1rem .2rem 0;color:#5F6B7A">Technician</th>'
                f'<td>{html.escape(c["ai_suggested_technician"])}</td></tr></table>'
            )
            st.caption("Suggestions only: nothing changes until you accept or save a classification.")
        else:
            st.warning("AI classification unavailable. Please classify manually.", icon=":material/smart_toy:")
            st.caption(f"AI status: {c['ai_status']}")

        if (c["safety_flag"] or safety_words) and c["ai_suggested_priority"] != "Urgent":
            st.error("Safety-related keywords detected. Review priority carefully.", icon="⚠️")

        already = (
            c["admin_approved_category"] == c["ai_suggested_category"]
            and c["admin_approved_priority"] == c["ai_suggested_priority"]
            and c["assigned_technician_type"] == c["ai_suggested_technician"]
        )
        if ai_ok and status != STATUS_RESOLVED:
            if st.button("Accept AI recommendations", icon=":material/done_all:", disabled=bool(already),
                         help="Copies the AI's category, priority and technician type into the approved fields."):
                try:
                    complaint_service.admin_set_classification(
                        cid, c["ai_suggested_category"], c["ai_suggested_priority"], c["ai_suggested_technician"])
                except FixFlowError as exc:
                    handle_backend_error(exc)
                else:
                    _done(f"AI recommendations accepted for {fid}.")
            if already:
                st.caption("The AI recommendations are already the approved values.")

    # 2. Classification ------------------------------------------------------------------------------
    with st.container(border=True):
        st.markdown("**Classification**")
        if status == STATUS_RESOLVED:
            st.caption(f"Category: {c['admin_approved_category'] or '—'} · Priority: "
                       f"{c['admin_approved_priority'] or '—'} · Technician type: {c['assigned_technician_type'] or '—'}")
            st.caption("Resolved complaints can't be reclassified.")
        else:
            def _index(options: list[str], *preferred: str | None) -> int | None:
                for value in preferred:
                    if value in options:
                        return options.index(value)
                return None

            with st.form("classification_form", border=False):
                cat = st.selectbox("Category", CATEGORIES, placeholder="Choose a category",
                                   index=_index(CATEGORIES, c["admin_approved_category"], c["ai_suggested_category"]))
                pri = st.selectbox("Priority", list(reversed(PRIORITIES)), placeholder="Choose a priority",
                                   index=_index(list(reversed(PRIORITIES)), c["admin_approved_priority"],
                                                c["ai_suggested_priority"]))
                tech = st.selectbox("Technician type", TECHNICIAN_TYPES, placeholder="Choose a technician type",
                                    index=_index(TECHNICIAN_TYPES, c["assigned_technician_type"],
                                                 c["ai_suggested_technician"]))
                saved = st.form_submit_button("Save classification", icon=":material/save:")
            if c["admin_approved_category"]:
                st.caption(f"Currently approved: {c['admin_approved_category']} · {c['admin_approved_priority']} · "
                           f"{c['assigned_technician_type'] or '—'}")
            else:
                st.caption("Not yet classified. The fields above are pre-filled from the AI suggestion, if any.")
            if saved:
                if not (cat and pri and tech):
                    st.error("Choose a category, priority and technician type.")
                else:
                    try:
                        complaint_service.admin_set_classification(cid, cat, pri, tech)
                    except FixFlowError as exc:
                        handle_backend_error(exc)
                    else:
                        _done(f"Classification saved for {fid}.")

    # 3. Technician ---------------------------------------------------------------------------------
    with st.container(border=True):
        st.markdown("**Technician**")
        if status in (STATUS_SUBMITTED, STATUS_REOPENED, STATUS_ASSIGNED, STATUS_IN_PROGRESS):
            assigning = status in (STATUS_SUBMITTED, STATUS_REOPENED)
            needs_classification = assigning and not (c["admin_approved_category"] and c["admin_approved_priority"])
            if needs_classification:
                st.info("Save a classification first, then assign a technician.", icon=":material/info:")
            st.caption("Technicians don't use FixFlow. Contact them by phone, then record who was sent here.")
            with st.form("technician_form", border=False):
                tname = st.text_input("Technician name", value=c["assigned_technician_name"] or "",
                                      max_chars=NAME_MAX, placeholder="e.g. Ravi Kumar",
                                      disabled=needs_classification)
                ttype_default = (c["assigned_technician_type"]
                                 if c["assigned_technician_type"] in ASSIGNABLE_TECHNICIAN_TYPES else None)
                ttype = st.selectbox("Technician type", ASSIGNABLE_TECHNICIAN_TYPES, placeholder="Choose a type",
                                     index=ASSIGNABLE_TECHNICIAN_TYPES.index(ttype_default) if ttype_default else None,
                                     disabled=needs_classification)
                tremarks = st.text_input("Remarks (optional)", max_chars=REMARKS_MAX,
                                         placeholder="e.g. Visit scheduled for 11 am",
                                         disabled=needs_classification or not assigning)
                tsubmit = st.form_submit_button(
                    "Assign technician" if assigning else "Update technician details",
                    icon=":material/engineering:", disabled=needs_classification,
                )
            if tsubmit:
                name_clean = " ".join((tname or "").split())
                remarks_clean, rem_err = validate_remarks(tremarks)
                if not (NAME_MIN <= len(name_clean) <= NAME_MAX):
                    st.error(f"Technician name must be between {NAME_MIN} and {NAME_MAX} characters.")
                elif not ttype:
                    st.error("Choose the type of technician being sent.")
                elif rem_err:
                    st.error(rem_err)
                elif assigning:
                    assign_dialog(name_clean, ttype, remarks_clean)
                else:
                    try:
                        complaint_service.admin_assign_technician(cid, name_clean, ttype, None)
                    except FixFlowError as exc:
                        handle_backend_error(exc)
                    else:
                        _done(f"Technician details updated for {fid}.")
        elif c["assigned_technician_name"]:
            st.caption(f"{c['assigned_technician_name']} ({c['assigned_technician_type']}). "
                       "Details can't be changed at this stage.")
        else:
            st.caption("No technician recorded.")

    # 4. Status ------------------------------------------------------------------------------------
    with st.container(border=True):
        st.markdown("**Status**")
        next_status = ADMIN_NEXT_STATUS.get(status)
        if next_status:
            remarks = st.text_input("Remarks for the student (optional)", max_chars=REMARKS_MAX,
                                    key=f"status_remarks_{status}",
                                    placeholder="e.g. Fan motor replaced" if next_status == STATUS_AWAITING
                                    else "e.g. Technician on site")
            if st.button(NEXT_STEP_LABEL[next_status], type="primary", icon=":material/arrow_forward:"):
                remarks_clean, err = validate_remarks(remarks)
                if err:
                    st.error(err)
                else:
                    advance_dialog(next_status, remarks_clean)
        elif status in (STATUS_SUBMITTED, STATUS_REOPENED):
            st.caption("Assign a technician to move this complaint to Assigned.")
        elif status == STATUS_AWAITING:
            st.info("Waiting for the student to confirm the repair. Only the student can mark it Resolved "
                    "(or reopen it).", icon=":material/hourglass_top:")
        elif status == STATUS_RESOLVED:
            st.success(f"Resolved: confirmed by the student on {format_datetime(c['resolved_at'])}.",
                       icon=":material/task_alt:")
