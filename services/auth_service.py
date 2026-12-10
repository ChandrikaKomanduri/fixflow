"""Supabase Auth wrapper: register, login, logout, current user, page guards.

The user's role is read from the `profiles` table (protected by RLS, and the
role column cannot be changed by users). It is never taken from the sign-up
request or from anything the browser sends.
"""

from dataclasses import dataclass

import streamlit as st

from services.errors import FixFlowError, to_friendly
from services.supabase_client import get_client, reset_client

_PROFILE_KEY = "_ff_profile"


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    email: str
    role: str
    room_number: str | None

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_student(self) -> bool:
        return self.role == "student"


def current_profile() -> Profile | None:
    return st.session_state.get(_PROFILE_KEY)


def _load_profile(user_id: str) -> Profile:
    rows = (
        get_client()
        .table("profiles")
        .select("id, name, email, role, room_number")
        .eq("id", user_id)
        .limit(1)
        .execute()
        .data
    )
    if not rows:
        raise FixFlowError("Your account profile could not be found. Please contact the hostel office.")
    return Profile(**rows[0])


def login(email: str, password: str) -> Profile:
    client = get_client()
    try:
        result = client.auth.sign_in_with_password({"email": email, "password": password})
        profile = _load_profile(result.user.id)
    except Exception as exc:  # noqa: BLE001 - translated for the user
        _drop_auth()
        raise to_friendly(exc) from exc
    st.session_state[_PROFILE_KEY] = profile
    return profile


def register(name: str, email: str, password: str, room_number: str) -> Profile | None:
    """Create a student account. Returns the profile when signed in straight away
    (email confirmation off), or None if Supabase requires email confirmation."""
    client = get_client()
    try:
        result = client.auth.sign_up(
            {
                "email": email,
                "password": password,
                # Only name and room are sent. The role is always set to 'student' by the database.
                "options": {"data": {"name": name, "room_number": room_number}},
            }
        )
        if result.session is None or result.user is None:
            return None
        profile = _load_profile(result.user.id)
    except Exception as exc:  # noqa: BLE001
        _drop_auth()
        raise to_friendly(exc) from exc
    st.session_state[_PROFILE_KEY] = profile
    return profile


def logout() -> None:
    try:
        get_client().auth.sign_out()
    except Exception:  # noqa: BLE001 - logging out locally is what matters
        pass
    _clear_session()


def _drop_auth() -> None:
    """Forget the login (failed attempt) but keep what the user typed."""
    st.session_state.pop(_PROFILE_KEY, None)
    reset_client()


def _clear_session() -> None:
    """Full logout: forget everything held for this browser session."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    reset_client()
