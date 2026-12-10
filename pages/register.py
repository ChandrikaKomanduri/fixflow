"""Student self-registration. Every account created here is a student account."""

import streamlit as st

from components.navigation import PAGES, flash, go, guard, home_for
from config.constants import PASSWORD_MIN, ROOM_NUMBER_EXAMPLE
from services import auth_service
from services.errors import FixFlowError
from utils.validators import validate_email, validate_name, validate_password, validate_room_number

guard(None)

st.subheader("Create a student account")
st.caption("For hostel residents. You'll use this account to report and track maintenance issues.")

with st.form("register_form"):
    name = st.text_input("Full name", autocomplete="name", max_chars=100)
    email = st.text_input("Email address", autocomplete="email", placeholder="name@example.com")
    room = st.text_input(
        "Room number",
        placeholder=ROOM_NUMBER_EXAMPLE,
        max_chars=5,
        help="One letter, a hyphen and three digits, for example A-101 or B-205.",
    )
    password = st.text_input(
        "Password", type="password", autocomplete="new-password",
        help=f"At least {PASSWORD_MIN} characters.",
    )
    confirm = st.text_input("Confirm password", type="password", autocomplete="new-password")
    submitted = st.form_submit_button("Create account", type="primary", width="stretch")

if submitted:
    name, name_err = validate_name(name)
    email, email_err = validate_email(email)
    room, room_err = validate_room_number(room)
    password, pw_err = validate_password(password, confirm)
    errors = [
        ("Full name", name_err), ("Email address", email_err),
        ("Room number", room_err), ("Password", pw_err),
    ]
    errors = [(field, msg) for field, msg in errors if msg]

    if errors:
        st.error(
            "Please fix the following:\n\n" + "\n".join(f"- **{field}:** {msg}" for field, msg in errors),
            icon=":material/error:",
        )
    else:
        try:
            with st.spinner("Creating your account…"):
                profile = auth_service.register(name, email, password, room)
        except FixFlowError as exc:
            st.error(str(exc), icon=":material/error:")
        else:
            if profile is None:
                st.success(
                    "Account created. Check your email to confirm your address, then log in.",
                    icon=":material/mark_email_read:",
                )
            else:
                flash("Welcome to FixFlow! Your account is ready.")
                go(home_for(profile))

st.write("")
st.page_link(PAGES["login"].path, label="Already have an account? Log in", icon=":material/login:")
