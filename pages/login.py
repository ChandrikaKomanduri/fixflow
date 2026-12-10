"""Common login page for students and admins."""

import streamlit as st

from components.navigation import PAGES, go, guard, home_for, show_flash
from services import auth_service
from services.errors import FixFlowError
from utils.validators import validate_email

guard(None)
show_flash()

st.subheader("Log in")
st.caption("Students and hostel administrators use the same login.")

with st.form("login_form"):
    email = st.text_input("Email address", autocomplete="email", placeholder="name@example.com")
    password = st.text_input("Password", type="password", autocomplete="current-password")
    submitted = st.form_submit_button("Log in", type="primary", width="stretch")

if submitted:
    email, email_error = validate_email(email)
    if email_error:
        st.error(email_error, icon=":material/error:")
    elif not password:
        st.error("Please enter your password.", icon=":material/error:")
    else:
        try:
            with st.spinner("Logging you in…"):
                profile = auth_service.login(email, password)
        except FixFlowError as exc:
            st.error(str(exc), icon=":material/error:")
        else:
            go(home_for(profile))

st.write("")
st.markdown("**New hostel resident?**")
st.page_link(PAGES["register"].path, label="Create a student account", icon=":material/person_add:")
st.caption("Administrator accounts are set up by the hostel office and can't be registered here.")
