"""Page registry, role guards and one-shot flash messages.

All pages are registered with st.navigation (hidden menu) so URLs never hit
Streamlit's "page not found" dialog when a user logs in or out. What a user can
*reach* is decided by guard() at the top of each page, and what they can *see
or change* is decided by the database (RLS + functions), not by this module.
"""

from dataclasses import dataclass

import streamlit as st

from services.auth_service import Profile, current_profile


@dataclass(frozen=True)
class PageDef:
    path: str
    title: str
    icon: str
    role: str | None  # None = public (logged-out) page


PAGES: dict[str, PageDef] = {
    "login": PageDef("pages/login.py", "Log in", ":material/login:", None),
    "register": PageDef("pages/register.py", "Create account", ":material/person_add:", None),
    "student_dashboard": PageDef("pages/student_dashboard.py", "My complaints", ":material/home:", "student"),
    "submit_complaint": PageDef(
        "pages/submit_complaint.py", "Report an issue", ":material/add_circle:", "student"
    ),
    "student_complaint_detail": PageDef(
        "pages/student_complaint_detail.py", "Complaint details", ":material/description:", "student"
    ),
    "admin_dashboard": PageDef("pages/admin_dashboard.py", "All complaints", ":material/dashboard:", "admin"),
    "admin_complaint_detail": PageDef(
        "pages/admin_complaint_detail.py", "Manage complaint", ":material/build:", "admin"
    ),
}

# Links shown in the sidebar for each role, in order.
MENU = {
    "student": ["student_dashboard", "submit_complaint"],
    "admin": ["admin_dashboard"],
}


def build_pages() -> list:
    return [
        st.Page(p.path, title=p.title, icon=p.icon, url_path=key, default=(key == "login"))
        for key, p in PAGES.items()
    ]


def home_for(profile: Profile) -> str:
    return "admin_dashboard" if profile.is_admin else "student_dashboard"


def go(key: str) -> None:
    st.switch_page(PAGES[key].path)


def guard(role: str | None) -> Profile | None:
    """Call first on every page. role=None marks a logged-out page."""
    profile = current_profile()
    if role is None:
        if profile is not None:
            go(home_for(profile))
        return None
    if profile is None:
        go("login")
    if profile.role != role:
        go(home_for(profile))
    return profile


_FLASH_KEY = "_ff_flash"


def flash(message: str, icon: str = ":material/check_circle:") -> None:
    """Show a toast on the next page that calls show_flash()."""
    st.session_state[_FLASH_KEY] = (message, icon)


def show_flash() -> None:
    item = st.session_state.pop(_FLASH_KEY, None)
    if item:
        st.toast(item[0], icon=item[1])


def handle_backend_error(exc: Exception, prefix: str = "") -> None:
    """Show a friendly error; on an expired session, log out and return to login."""
    from services import auth_service
    from services.errors import SessionExpiredError

    if isinstance(exc, SessionExpiredError):
        auth_service.logout()
        flash(str(exc), icon=":material/lock:")
        go("login")
    st.error(f"{prefix}{exc}", icon=":material/error:")
