"""Complaint submission form and confirmation screen (students only)."""

import streamlit as st

from components.navigation import PAGES, flash, go, guard
from config.constants import DESCRIPTION_MAX, DESCRIPTION_MIN, ROOM_NUMBER_EXAMPLE, SAFETY_NOTICE, SAFETY_PATTERN
from services import auth_service, complaint_service
from services.errors import FixFlowError, SessionExpiredError
from utils.formatters import format_complaint_id
from utils.validators import validate_description, validate_room_number

profile = guard("student")

_RESULT_KEY = "_ff_last_submission"

URGENT_GUIDANCE = (
    "**Your description mentions a possible safety hazard ({words}).**\n\n"
    "If there is fire, smoke, sparks, flooding, a gas smell or anyone is at risk: **leave the area if unsafe and "
    "contact the hostel warden or security desk now, in person or by phone.** In a life-threatening emergency, "
    "call **112** (national emergency number).\n\n"
    "Do not rely on FixFlow alone: it records the issue but does not alert anyone immediately."
)


def _safety_words(text: str) -> str:
    found = sorted({m.group(0).lower() for m in SAFETY_PATTERN.finditer(text or "")})
    return ", ".join(found)


def _show_confirmation(result: dict) -> None:
    st.subheader("Complaint submitted")
    st.success(
        f"Your complaint ID is **{format_complaint_id(result['number'])}**. "
        "Keep it for reference: you can track progress from your dashboard.",
        icon=":material/task_alt:",
    )

    words = _safety_words(result["description"])
    if result["safety_flag"] or words:
        st.error(URGENT_GUIDANCE.format(words=words or "safety-related words"), icon=":material/emergency:")
    else:
        st.warning(SAFETY_NOTICE, icon=":material/warning:")

    st.markdown(
        "**What happens next**\n"
        "1. The hostel office reviews your complaint and sets its priority.\n"
        "2. A technician is assigned and contacted by the office.\n"
        "3. When the repair is done, you'll be asked to confirm it's fixed."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.page_link(PAGES["student_dashboard"].path, label="Go to my complaints", icon=":material/list:")
    with col2:
        st.page_link(PAGES["submit_complaint"].path, label="Report another issue", icon=":material/add:")


# --- Confirmation view (after a successful submit) ---------------------------------
# Shown once: leaving and returning to this page gives a fresh, empty form.
if _RESULT_KEY in st.session_state:
    _show_confirmation(st.session_state.pop(_RESULT_KEY))
    st.stop()

# A new key after each successful submit resets the inputs.
form_id = st.session_state.setdefault("_ff_form_nonce", 0)

# --- Form view ----------------------------------------------------------------------------
st.subheader("Report a maintenance issue")
st.warning(SAFETY_NOTICE, icon=":material/warning:")

room = st.text_input(
    "Room number",
    value=profile.room_number or "",
    max_chars=5,
    placeholder=ROOM_NUMBER_EXAMPLE,
    key=f"ff_room_{form_id}",
    help="Pre-filled from your profile. Change it if the problem is in a different room, e.g. B-205.",
)
description = st.text_area(
    "Describe the problem",
    max_chars=DESCRIPTION_MAX,
    height=160,
    key=f"ff_desc_{form_id}",
    placeholder="What is wrong, where exactly, and since when? "
    "e.g. 'The ceiling fan in my room stopped working yesterday evening; the regulator light is on.'",
    help=f"Between {DESCRIPTION_MIN} and {DESCRIPTION_MAX} characters. "
    "Please don't include phone numbers or other personal details.",
)

live_words = _safety_words(description)
if live_words:
    st.error(URGENT_GUIDANCE.format(words=live_words), icon=":material/emergency:")

if st.button("Submit complaint", type="primary", width="stretch", icon=":material/send:"):
    room_clean, room_err = validate_room_number(room)
    desc_clean, desc_err = validate_description(description)
    if room_err or desc_err:
        for err in (room_err, desc_err):
            if err:
                st.error(err, icon=":material/error:")
    else:
        try:
            with st.spinner("Submitting your complaint…"):
                result = complaint_service.submit_complaint(room_clean, desc_clean)
        except SessionExpiredError as exc:
            auth_service.logout()
            flash(str(exc), icon=":material/lock:")
            go("login")
        except FixFlowError as exc:
            st.error(f"Your complaint was not submitted. {exc}", icon=":material/error:")
        else:
            # The complaint is saved. AI classification is a bonus step: it can
            # fail without affecting the complaint (admin then classifies manually).
            with st.spinner("Complaint saved. Analysing it to help the hostel office prioritise…"):
                complaint_service.classify_and_record(result.id, desc_clean)
            st.session_state[_RESULT_KEY] = {
                "id": result.id,
                "number": result.complaint_number,
                "safety_flag": result.safety_flag,
                "description": desc_clean,
            }
            st.session_state["_ff_form_nonce"] = form_id + 1
            st.rerun()

st.page_link(PAGES["student_dashboard"].path, label="Back to my complaints", icon=":material/arrow_back:")
