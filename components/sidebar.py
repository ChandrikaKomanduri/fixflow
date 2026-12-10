"""Role-aware sidebar: who is logged in, their menu, and log out.

On phones Streamlit collapses the sidebar behind the menu button automatically.
"""

import streamlit as st

from components.navigation import MENU, PAGES, go
from services import auth_service
from utils.formatters import escape_md


def render_sidebar() -> None:
    profile = auth_service.current_profile()
    if profile is None:
        return

    with st.sidebar:
        st.markdown(f"**{escape_md(profile.name)}**")
        role_label = "Hostel administrator" if profile.is_admin else f"Student · Room {profile.room_number or '—'}"
        st.caption(role_label)
        st.divider()

        for key in MENU.get(profile.role, []):
            page = PAGES[key]
            st.page_link(page.path, label=page.title, icon=page.icon)

        st.divider()
        if st.button("Log out", icon=":material/logout:", width="stretch"):
            auth_service.logout()
            go("login")
